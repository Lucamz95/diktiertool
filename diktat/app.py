"""Hauptprogramm: Taskleisten-Symbol, Push-to-Talk, Verarbeitung."""
from __future__ import annotations

import logging
import queue
import subprocess
import sys
import threading
import time
from logging.handlers import RotatingFileHandler

import numpy as np

from . import clipboard, config, osdep, shortcuts
from .asr import SAMPLE_RATE, AsrError, Transcriber
from .audio import MicError, Recorder
from .hotkey import PushToTalk, accessibility_ok
from .i18n import t
from . import i18n
from .llm import LlmUnavailable, Ollama, PrivateOllamaServer
from .ui_assets import ensure_assets, make_icon, play

log = logging.getLogger("diktat")
MAX_RECORDING_S = 600  # 10 Minuten


def setup_logging():
    config.LOG_DIR.mkdir(exist_ok=True)
    h = RotatingFileHandler(config.LOG_DIR / "diktiertool.log", maxBytes=1_000_000, backupCount=2, encoding="utf-8")
    h.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    log.addHandler(h)
    log.setLevel(logging.INFO)
    if sys.stdout and sys.stdout.isatty():
        log.addHandler(logging.StreamHandler())


class Processor:
    """Audio -> Text -> (optional) Sprachmodell. Ohne Oberfläche nutzbar (auch für Tests)."""

    def __init__(self, settings: dict):
        self.settings = settings
        self.transcriber: Transcriber | None = None
        self.ollama = Ollama(settings["ollama_url"], settings["sprachmodell"])
        self.server: PrivateOllamaServer | None = None

    def setup_llm(self) -> None:
        """Verbindet mit Ollama: bevorzugt eigener GPU-Dienst, sonst normale Installation."""
        s = self.settings
        if s.get("ollama_gpu"):
            if self.server is None:
                self.server = PrivateOllamaServer()
            if self.server.start():
                self.ollama = Ollama(self.server.url, s["sprachmodell"])
                return
        elif self.server:
            self.server.stop()
            self.server = None
        self.ollama = Ollama(s["ollama_url"], s["sprachmodell"])
        if not self.ollama.is_running():
            self.ollama.try_start()
            for _ in range(20):
                time.sleep(1)
                if self.ollama.is_running():
                    break

    def shutdown(self):
        if self.server:
            self.server.stop()

    def load_asr(self):
        self.transcriber = None
        self.transcriber = Transcriber(self.settings["whisper_modell"], self.settings["geraet"])

    def process(self, audio: np.ndarray, mode: dict) -> tuple[str, str | None]:
        """Gibt (text, hinweis) zurück. hinweis ist eine Meldung für den Nutzer oder None."""
        if self.transcriber is None:
            raise AsrError(t("asr_not_loaded"))
        t0 = time.time()
        prefer = {"de": "de", "en": "en", "fa": "fa"}.get(self.settings.get("oberflaeche", "de"), "de")
        try:
            raw, lang = self.transcriber.transcribe(audio, self.settings["sprache"], prefer)
        except Exception:
            # z. B. Grafiktreiber nach Standby/Ruhezustand: Modell einmal neu laden und erneut versuchen
            log.exception("Spracherkennung fehlgeschlagen, lade Modell neu")
            self.load_asr()
            raw, lang = self.transcriber.transcribe(audio, self.settings["sprache"], prefer)
        t1 = time.time()
        log.info("Erkannt (%s, %.1f s Audio) in %.2f s, %d Zeichen", lang, len(audio) / SAMPLE_RATE, t1 - t0, len(raw))
        if not raw or not mode.get("prompt"):
            return raw, None
        try:
            prompt = mode["prompt"]
            if "{zielsprache}" in prompt:  # Übersetzungs-Modus: Zielsprache einsetzen, Sprache nicht festhalten
                target = config.LANG_NAMES.get(self.settings.get("zielsprache", "en"), "Englisch")
                out = self.ollama.rewrite(prompt.replace("{zielsprache}", target), raw)
            else:
                out = self.ollama.rewrite(prompt, raw, lang)
            log.info("Sprachmodell (%s) in %.2f s, %d Zeichen", self.ollama.model, time.time() - t1, len(out))
            return out, None
        except LlmUnavailable as exc:
            log.warning("Sprachmodell nicht verfügbar: %s", exc)
            self._revive_llm()
            return raw, t("n_llm_fallback", reason=str(exc))

    def _revive_llm(self):
        """Startet den eigenen Ollama-Dienst neu, falls er abgestürzt ist (höchstens einmal pro Minute)."""
        if time.time() - getattr(self, "_last_revive", 0) < 60:
            return
        self._last_revive = time.time()
        threading.Thread(target=self.setup_llm, daemon=True).start()


class DictationApp:
    def __init__(self):
        self.settings = config.load_settings()
        self.modes = config.load_modes()
        self.proc = Processor(self.settings)
        self.recorder = Recorder()
        self.jobs: queue.Queue = queue.Queue()
        self.state = "laden"
        self.last_text = ""
        self.hotkey: PushToTalk | None = None
        self.icon = None
        self._mtimes = self._file_mtimes()
        self._busy = 0
        self._rec_started = 0.0

    # ------------------------------------------------------------ Status
    def set_state(self, state: str):
        self.state = state
        if not self.icon:
            return
        image = make_icon(state)
        title = f"{t('app')}: {self.status_text()}\n{t('tip_mode', mode=i18n.mode_name(self.current_mode()))}"[:127]

        def update():
            self.icon.icon = image
            self.icon.title = title
        osdep.on_main_thread(update)

    def status_text(self) -> str:
        return t(f"st_{self.state}", key=i18n.key_name(self.settings["taste"]))

    def notify(self, message: str, title: str | None = None):
        title = title or t("app")
        log.info("Hinweis: %s", message)
        if osdep.IS_MAC:
            osdep.notify(message, title)
        elif self.icon:
            try:
                self.icon.remove_notification()
                self.icon.notify(message, title)
            except Exception:
                pass

    def current_mode(self) -> dict:
        key = self.settings["modus"]
        if key not in self.modes:
            key = "geglaettet" if "geglaettet" in self.modes else next(iter(self.modes))
        return self.modes[key]

    # ------------------------------------------------------------ Taste
    def on_press(self):
        if self.recorder.active:
            return
        if self.proc.transcriber is None:
            play("fehler")
            self.notify(t("n_loading_wait"))
            return
        try:
            self.recorder.start(self.settings.get("mikrofon", ""))
        except MicError as exc:
            play("fehler")
            self.notify(str(exc), t("mic_title"))
            return
        self._rec_started = time.time()
        if self.settings["toene"]:
            play("start")
        self.set_state("aufnahme")
        if self.current_mode().get("prompt"):
            self.proc.ollama.warm_up()

    def on_release(self):
        if not self.recorder.active:
            return
        audio = self.recorder.stop()
        audio = self._test_audio_override(audio)
        if self.settings["toene"]:
            play("stopp")
        self._busy += 1
        self.set_state("verarbeitung")
        self.jobs.put((audio, self.current_mode(), bool(self.settings["auto_einfuegen"])))

    @staticmethod
    def _test_audio_override(audio):
        """Nur für automatische Tests: liegt cache/testaudio.wav vor, wird sie statt der Aufnahme
        verwendet (einmalig) und danach gelöscht."""
        p = config.CACHE_DIR / "testaudio.wav"
        if not p.exists():
            return audio
        try:
            import wave
            with wave.open(str(p)) as w:
                data = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
            p.unlink()
            log.info("Testaudio verwendet")
            return data
        except Exception:
            log.exception("Testaudio unlesbar")
            return audio

    def on_cancel(self):
        """Taste war Teil eines Tastenkürzels (z. B. Alt Gr+Q): Aufnahme verwerfen."""
        if self.recorder.active:
            self.recorder.stop()
            log.info("Aufnahme verworfen (Tastenkürzel)")
            self.set_state("bereit")

    # ------------------------------------------------------------ Verarbeitung
    def worker(self):
        while True:
            audio, mode, autopaste = self.jobs.get()
            try:
                self._handle(audio, mode, autopaste)
            except Exception as exc:
                log.exception("Verarbeitung fehlgeschlagen")
                play("fehler")
                self.notify(t("n_process_error", err=exc))
            finally:
                self._busy -= 1
                if not self.recorder.active:
                    self.set_state("bereit" if self.proc.transcriber else "fehler")

    def _handle(self, audio, mode, autopaste):
        duration = len(audio) / SAMPLE_RATE
        if duration < 0.4:
            self.notify(t("n_short_press", key=i18n.key_name(self.settings["taste"])))
            return
        peak = float(np.max(np.abs(audio))) if len(audio) else 0.0
        if peak == 0.0:
            play("fehler")
            self.notify(t("n_no_signal"), t("mic_title"))
            return
        log.info("Aufnahme: %.1f s, Pegel %.4f", duration, peak)
        if peak < 0.008:
            self.notify(t("n_too_quiet"))
            return
        if peak < 0.5:  # leise Mikrofone anheben
            audio = audio * (0.9 / peak)
        text, hint = self.proc.process(audio, mode)
        if not text:
            self.notify(t("n_nothing"))
            return
        self.last_text = text
        if autopaste:
            clipboard.paste_text(text, restore_after=True)
        else:
            clipboard.set_text(text)
        if hint:
            self.notify(hint, t("llm_title"))

    # ------------------------------------------------------------ Laden / Neu laden
    def load_backend(self):
        self.set_state("laden")
        try:
            self.proc.load_asr()
            self.set_state("bereit")
        except Exception as exc:
            log.exception("Whisper konnte nicht geladen werden")
            self.set_state("fehler")
            self.notify(t("n_asr_load_error", err=exc))
        threading.Thread(target=self._check_ollama, daemon=True).start()

    def _check_ollama(self):
        if not any(m.get("prompt") for m in self.modes.values()):
            return
        self.proc.setup_llm()
        o = self.proc.ollama
        if o.is_running() and o.has_model():
            o.warm_up()  # Sprachmodell vorladen, damit das erste Diktat schnell geht
        if not o.is_running():
            self.notify(t("n_ollama_down"))
        elif not o.has_model():
            self.notify(t("n_model_missing", model=o.model))

    def start_hotkey(self):
        if self.hotkey:
            self.hotkey.stop()
        try:
            self.hotkey = PushToTalk(self.settings["taste"], self.on_press, self.on_release, self.on_cancel)
        except ValueError:
            fallback = config.DEFAULTS["taste"]
            self.notify(t("n_key_unsupported", key=self.settings["taste"], fallback=i18n.key_name(fallback)))
            self.settings["taste"] = fallback
            self.hotkey = PushToTalk(fallback, self.on_press, self.on_release, self.on_cancel)
        self.hotkey.start()
        if osdep.IS_MAC:
            threading.Thread(target=self._check_mac_permissions, daemon=True).start()

    def _check_mac_permissions(self):
        """macOS: ohne "Bedienungshilfen" sieht das Tool die Taste nicht und kann nicht einfügen."""
        time.sleep(1.5)
        if not accessibility_ok(prompt=True) or getattr(self.hotkey, "failed", False):
            self.notify(t("n_mac_accessibility"))
            # warten, bis die Berechtigung erteilt ist, dann die Taste neu starten
            for _ in range(600):
                time.sleep(2)
                if getattr(self, "_quitting", False):
                    return
                if accessibility_ok():
                    log.info("Bedienungshilfen erlaubt, starte Tasten-Überwachung neu")
                    self.hotkey.stop()
                    self.hotkey = PushToTalk(self.settings["taste"], self.on_press, self.on_release, self.on_cancel)
                    self.hotkey.start()
                    self.notify(t("n_mac_accessibility_ok", key=i18n.key_name(self.settings["taste"])))
                    return

    def _file_mtimes(self):
        return tuple(p.stat().st_mtime if p.exists() else 0 for p in (config.SETTINGS_FILE, config.MODES_FILE))

    def watcher(self):
        """Lädt Einstellungen/Modi neu, wenn die Dateien geändert wurden; überwacht die Taste."""
        while True:
            time.sleep(1)
            try:
                if getattr(self, "_quitting", False):
                    return
                if self.recorder.active and time.time() - self._rec_started > MAX_RECORDING_S:
                    self.on_release()  # Sicherheitsnetz gegen endlose Aufnahmen
                    self.notify(t("n_max_length", min=MAX_RECORDING_S // 60))
                if self.hotkey and not self.hotkey.alive():
                    log.warning("Tasten-Überwachung neu gestartet")
                    self.start_hotkey()
                m = self._file_mtimes()
                if m == self._mtimes:
                    continue
                self._mtimes = m
                self.apply_settings(config.load_settings(), config.load_modes())
            except Exception:
                log.exception("Fehler beim Neuladen der Einstellungen")

    def apply_settings(self, new: dict, modes: dict):
        old = self.settings
        self.settings = new
        self.proc.settings = new
        self.modes = modes
        if new["taste"] != old["taste"]:
            self.start_hotkey()
        if any(new[k] != old[k] for k in ("sprachmodell", "ollama_url", "ollama_gpu")):
            threading.Thread(target=self._check_ollama, daemon=True).start()
        if new["autostart"] != shortcuts.autostart_enabled():
            try:
                shortcuts.set_autostart(new["autostart"])
            except Exception as exc:
                self.notify(t("n_autostart_error", err=exc))
        if new["whisper_modell"] != old["whisper_modell"] or new["geraet"] != old["geraet"]:
            threading.Thread(target=self.load_backend, daemon=True).start()
        elif self.icon:
            self.set_state(self.state)
            osdep.on_main_thread(self.icon.update_menu)
        log.info("Einstellungen neu geladen")

    # ------------------------------------------------------------ Menü
    def _set_mode(self, key):
        def action(icon, item):
            self.settings["modus"] = key
            config.save_settings(self.settings)
        return action

    def _set_target(self, code):
        def action(icon, item):
            self.settings["zielsprache"] = code
            config.save_settings(self.settings)
        return action

    def _target_checked(self, code):
        return lambda item: self.settings.get("zielsprache") == code

    def _mode_checked(self, key):
        return lambda item: self.settings["modus"] == key

    def toggle_autopaste(self, icon, item):
        self.settings["auto_einfuegen"] = not self.settings["auto_einfuegen"]
        config.save_settings(self.settings)

    def open_settings(self, icon=None, item=None):
        subprocess.Popen([osdep.gui_python(), str(config.ROOT / "Diktiertool.pyw"), "--einstellungen"],
                         cwd=str(config.ROOT))

    def open_modes(self, icon=None, item=None):
        osdep.open_text_editor(config.MODES_FILE)

    def open_manual(self, icon=None, item=None):
        name = {"en": "GUIDE_EN.md", "fa": "GUIDE_FA.md"}.get(i18n.get_lang(), "ANLEITUNG.md")
        path = config.ROOT / name
        osdep.open_text_editor(path if path.exists() else config.ROOT / "ANLEITUNG.md")

    def copy_last(self, icon=None, item=None):
        if self.last_text:
            clipboard.set_text(self.last_text)
            self.notify(t("n_copied_again"))
        else:
            self.notify(t("n_no_text_yet"))

    def quit(self, icon=None, item=None):
        log.info("Beendet")
        self._quitting = True
        if self.hotkey:
            self.hotkey.stop()
        if self.recorder.active:
            self.recorder.stop()
        self.proc.shutdown()
        self.icon.stop()

    def build_menu(self):
        import pystray
        from pystray import Menu, MenuItem as Item

        def mode_items():
            return [Item(i18n.mode_name(m), self._set_mode(k), checked=self._mode_checked(k), radio=True)
                    for k, m in self.modes.items()]

        def target_items():
            return [Item(i18n.lang_name(code), self._set_target(code), checked=self._target_checked(code), radio=True)
                    for code in config.LANG_NAMES]

        def ui_items():
            return [Item(name, self._set_ui_lang(code), checked=self._ui_checked(code), radio=True)
                    for code, name in i18n.UI_LANGUAGES.items()]

        return Menu(
            Item(lambda i: t("m_status", status=self.status_text()), None, enabled=False),
            Menu.SEPARATOR,
            Item(lambda i: t("m_mode"), Menu(lambda: mode_items())),
            Item(lambda i: t("m_target"), Menu(lambda: target_items())),
            Item(lambda i: t("m_autopaste"), self.toggle_autopaste,
                 checked=lambda i: bool(self.settings["auto_einfuegen"])),
            Item(lambda i: t("m_copy_last"), self.copy_last),
            Menu.SEPARATOR,
            Item(lambda i: t("m_settings"), self.open_settings, default=True),
            Item(lambda i: t("m_edit_modes"), self.open_modes),
            Item(lambda i: t("m_ui_lang"), Menu(lambda: ui_items())),
            Item(lambda i: t("m_manual"), self.open_manual),
            Menu.SEPARATOR,
            Item(lambda i: t("m_quit"), self.quit),
        )

    def _set_ui_lang(self, code):
        def action(icon, item):
            self.settings["oberflaeche"] = code
            config.save_settings(self.settings)
        return action

    def _ui_checked(self, code):
        return lambda item: self.settings.get("oberflaeche", "de") == code

    # ------------------------------------------------------------ Start
    def run(self):
        import pystray

        ensure_assets()
        self.icon = pystray.Icon("Diktiertool", make_icon("laden"), t("app"), menu=self.build_menu())

        def setup(icon):
            icon.visible = True
            self.set_state("laden")
            threading.Thread(target=self.worker, daemon=True).start()
            threading.Thread(target=self.load_backend, daemon=True).start()
            threading.Thread(target=self.watcher, daemon=True).start()
            self.start_hotkey()
            log.info("Gestartet (Taste %s, Modus %s)", self.settings["taste"], self.settings["modus"])

        self.icon.run(setup=setup)


def single_instance_or_exit():
    if not osdep.acquire_single_instance(config.CACHE_DIR):
        config.load_settings()  # setzt die Oberflächensprache
        osdep.alert(t("n_already_running"), t("app"), rtl=i18n.is_rtl())
        sys.exit(0)


def main():
    setup_logging()
    single_instance_or_exit()
    try:
        DictationApp().run()
    except Exception as exc:
        log.exception("Absturz")
        osdep.alert(t("n_crash", err=exc), t("app"), error=True, rtl=i18n.is_rtl())
