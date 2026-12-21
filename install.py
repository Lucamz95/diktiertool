"""Einrichtung des Diktiertools (Windows und macOS).

Wird von Setup-Windows.bat bzw. Setup-Mac.command aufgerufen, nachdem die Python-Umgebung (.venv)
angelegt ist. Lädt die Modelle (einmalig, danach läuft alles ohne Internet), legt die Einstellungen
und Verknüpfungen an und prüft am Ende, ob Spracherkennung und Sprachmodell funktionieren.

Aufruf:  python install.py [--kein-test] [--sprachmodell NAME]
"""
from __future__ import annotations

import argparse
import os
import platform
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from diktat import config  # noqa: E402
from diktat.osdep import IS_MAC, IS_WIN  # noqa: E402

APPLE_SILICON = IS_MAC and platform.machine() == "arm64"

# Whisper-Modell je System: (Ordner in models/, Hugging-Face-Quelle)
if APPLE_SILICON:
    WHISPER = ("whisper-large-v3-turbo-mlx", "mlx-community/whisper-large-v3-turbo")
elif IS_MAC:  # Intel-Mac: faster-whisper auf der CPU
    WHISPER = ("whisper-large-v3-turbo-ct2", "deepdml/faster-whisper-large-v3-turbo-ct2")
else:
    WHISPER = ("whisper-large-v3-turbo-int8-ov", "OpenVINO/whisper-large-v3-turbo-int8-ov")


def say(de: str, en: str = "") -> None:
    print(f"\n==> {de}" + (f"\n    {en}" if en else ""), flush=True)


def ram_gb() -> float:
    try:
        if IS_WIN:
            import ctypes

            class MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                            ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                            ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                            ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                            ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
            m = MEMORYSTATUSEX()
            m.dwLength = ctypes.sizeof(m)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
            return m.ullTotalPhys / 2**30
        if IS_MAC:
            return int(subprocess.check_output(["sysctl", "-n", "hw.memsize"])) / 2**30
    except Exception:
        pass
    return 16.0


def pick_llm() -> str:
    """gemma4 (E4B, ~10 GB) bei genug Arbeitsspeicher, sonst die kleinere Variante gemma4:e2b (~7 GB)."""
    ram = ram_gb()
    # Auf dem Mac teilen sich Programme, Grafik und Modelle denselben Speicher
    need = 24 if IS_MAC else 16
    return "gemma4" if ram >= need - 0.5 else "gemma4:e2b"


# ------------------------------------------------------------------ Schritte
def step_settings(llm: str | None) -> dict:
    new = not config.SETTINGS_FILE.exists()
    settings = config.load_settings()  # legt die Datei bei Bedarf mit Standardwerten an
    changed = False
    if new or not (config.MODELS_DIR / settings["whisper_modell"]).exists():
        if settings["whisper_modell"] != WHISPER[0]:
            settings["whisper_modell"] = WHISPER[0]
            changed = True
    if llm and settings["sprachmodell"] != llm:
        settings["sprachmodell"] = llm
        changed = True
    elif new:
        auto = pick_llm()
        if settings["sprachmodell"] != auto:
            settings["sprachmodell"] = auto
            changed = True
    if changed:
        config.save_settings(settings)
    return settings


def step_whisper(settings: dict) -> None:
    target = config.MODELS_DIR / settings["whisper_modell"]
    if target.exists() and any((target / f).exists() for f in config.MODEL_MARKERS):
        say(f"Whisper-Modell ist schon da ({target.name}).", "Whisper model already present.")
        return
    if settings["whisper_modell"] != WHISPER[0]:
        sys.exit(f"Das Whisper-Modell '{settings['whisper_modell']}' fehlt im Ordner models/.")
    say(f"Lade Whisper-Modell {WHISPER[1]} (einmalig, ca. 1-2 GB) ...",
        "Downloading the Whisper model (one time, about 1-2 GB) ...")
    from huggingface_hub import snapshot_download
    config.MODELS_DIR.mkdir(exist_ok=True)
    snapshot_download(WHISPER[1], local_dir=str(target))


def ollama_cmd() -> str | None:
    from diktat.llm import find_ollama_exe
    return find_ollama_exe()


def step_ollama(settings: dict) -> bool:
    from diktat.llm import Ollama

    exe = ollama_cmd()
    if not exe:
        say("Ollama ist nicht installiert. Die Modi mit Sprachmodell (Geglättet, E-Mail, ...) liefern dann "
            "nur den wortgetreuen Text. Installiere Ollama von https://ollama.com und starte die Einrichtung erneut.",
            "Ollama is not installed; install it from https://ollama.com and run the setup again.")
        return False
    o = Ollama(settings["ollama_url"], settings["sprachmodell"])
    if not o.is_running():
        say("Starte Ollama ...", "Starting Ollama ...")
        o.try_start()
        for _ in range(30):
            time.sleep(1)
            if o.is_running():
                break
    if not o.is_running():
        say("Ollama startet nicht. Bitte Ollama einmal von Hand öffnen und die Einrichtung erneut starten.",
            "Ollama does not start. Open Ollama once by hand and run the setup again.")
        return False
    if o.has_model():
        say(f"Sprachmodell {o.model} ist schon da.", f"Language model {o.model} already present.")
        return True
    say(f"Lade Sprachmodell {o.model} (einmalig, ca. 7-10 GB, das dauert etwas) ...",
        f"Downloading language model {o.model} (one time, about 7-10 GB) ...")
    env = dict(os.environ, OLLAMA_HOST=settings["ollama_url"].split("//")[-1])
    r = subprocess.run([exe, "pull", o.model], env=env)
    return r.returncode == 0 and o.has_model()


def step_shortcuts() -> None:
    from diktat import shortcuts
    from diktat.ui_assets import ensure_assets

    ensure_assets()
    if IS_WIN:
        shortcuts.create_shortcut(ROOT / "Diktiertool.lnk")
        desktop = Path(os.environ.get("USERPROFILE", str(Path.home()))) / "Desktop"
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                                r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders") as k:
                desktop = Path(os.path.expandvars(winreg.QueryValueEx(k, "Desktop")[0]))
        except Exception:
            pass
        if desktop.exists() and not os.environ.get("DIKTIERTOOL_KEIN_DESKTOP"):  # für Testinstallationen
            shortcuts.create_shortcut(desktop / "Diktiertool.lnk")
        say("Verknüpfungen angelegt (Desktop und Projektordner).", "Shortcuts created (desktop and project folder).")
    elif IS_MAC:
        app = shortcuts.create_mac_app()
        say(f"App angelegt: {app}", f"App created: {app}")


def step_selftest(settings: dict, llm_ok: bool) -> bool:
    import numpy as np
    from diktat.asr import Transcriber
    from diktat.llm import Ollama, PrivateOllamaServer

    say("Teste die Spracherkennung ...", "Testing speech recognition ...")
    tr = Transcriber(settings["whisper_modell"], settings["geraet"])
    tr.transcribe(np.zeros(16000, np.float32))
    print(f"    OK: Whisper läuft auf {tr.device} ({tr.backend}).")
    if not llm_ok:
        return False
    say("Teste das Sprachmodell ...", "Testing the language model ...")
    server = None
    url = settings["ollama_url"]
    if settings.get("ollama_gpu"):
        server = PrivateOllamaServer()
        if server.start():
            url = server.url
    try:
        t0 = time.time()
        out = Ollama(url, settings["sprachmodell"]).rewrite(
            "Entferne Füllwörter und korrigiere Zeichensetzung. Gib nur den Text zurück.",
            "äh also ich schicke dir die Unterlagen ähm morgen")
        print(f"    OK ({time.time() - t0:.1f} s): {out}")
        return True
    except Exception as exc:
        print(f"    Fehler: {exc}")
        return False
    finally:
        if server:
            server.stop()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kein-test", action="store_true", help="Selbsttest überspringen")
    ap.add_argument("--sprachmodell", help="Ollama-Modell festlegen, z. B. gemma4 oder gemma4:e2b")
    args = ap.parse_args()

    settings = step_settings(args.sprachmodell)
    step_whisper(settings)
    llm_ok = step_ollama(settings)
    step_shortcuts()
    ok = True if args.kein_test else step_selftest(settings, llm_ok)

    say("Einrichtung fertig." if ok else "Einrichtung fertig, aber mit Hinweisen (siehe oben).",
        "Setup finished." if ok else "Setup finished with warnings (see above).")
    key = settings["taste"]
    if IS_MAC:
        print(f"""
    Start: ~/Applications/Diktiertool.app (oder: open ~/Applications/Diktiertool.app)
    Beim ersten Start fragt macOS nach dem Mikrofon -> erlauben.
    Danach: Systemeinstellungen > Datenschutz & Sicherheit > Bedienungshilfen > Diktiertool einschalten.
    Taste: {key} gedrückt halten, sprechen, loslassen -> Text liegt in der Zwischenablage (Cmd+V).

    Start: ~/Applications/Diktiertool.app. On first start allow the microphone, then enable
    Diktiertool under System Settings > Privacy & Security > Accessibility. Hold {key}, speak, release.""")
    else:
        print(f"""
    Start: Doppelklick auf "Diktiertool" auf dem Desktop.
    Taste: {key} gedrückt halten, sprechen, loslassen -> Text liegt in der Zwischenablage (Strg+V).

    Start: double-click "Diktiertool" on the desktop. Hold {key}, speak, release, paste with Ctrl+V.""")


if __name__ == "__main__":
    main()
