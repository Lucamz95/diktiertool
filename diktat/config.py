"""Einstellungen und Modi laden/speichern."""
from __future__ import annotations

import copy
import logging
import os
from pathlib import Path

import yaml

from .osdep import IS_MAC

ROOT = Path(__file__).resolve().parent.parent
SETTINGS_FILE = ROOT / "einstellungen.yaml"
MODES_FILE = ROOT / "modi.yaml"
MODELS_DIR = ROOT / "models"
CACHE_DIR = ROOT / "cache"
LOG_DIR = ROOT / "logs"
ASSETS_DIR = ROOT / "assets"

log = logging.getLogger("diktat")

DEFAULTS = {
    "oberflaeche": "de",
    "taste": "Option rechts" if IS_MAC else "F9",
    "modus": "geglaettet",
    "sprache": "auto",
    "zielsprache": "en",
    "whisper_modell": "whisper-large-v3-turbo-mlx" if IS_MAC else "whisper-large-v3-turbo-int8-ov",
    "geraet": "auto",
    "sprachmodell": "gemma4",
    "ollama_url": "http://127.0.0.1:11434",
    "ollama_gpu": not IS_MAC,  # macOS: Ollama nutzt die Grafikeinheit (Metal) ohnehin
    "auto_einfuegen": False,
    "toene": True,
    "mikrofon": "",
    "autostart": False,
}

# Tasten, die als Push-to-Talk-Taste erlaubt sind (kollidieren nicht mit
# gängigen Tastenkürzeln wie Strg+Alt+Leertaste).
if IS_MAC:
    ALLOWED_KEYS = ["Option rechts", "Cmd rechts", "Strg rechts", "Fn"] + [f"F{i}" for i in range(1, 21)]
else:
    ALLOWED_KEYS = [f"F{i}" for i in range(1, 25)] + [
        "Pause", "Rollen", "Einfg", "Menü", "Strg rechts", "Alt Gr",
    ]

# Sprachen (Whisper-Kürzel -> deutscher Name)
LANG_NAMES = {
    "de": "Deutsch", "en": "Englisch", "fr": "Französisch", "es": "Spanisch", "it": "Italienisch",
    "pt": "Portugiesisch", "nl": "Niederländisch", "pl": "Polnisch", "tr": "Türkisch", "fa": "Persisch",
    "ar": "Arabisch", "ru": "Russisch", "uk": "Ukrainisch", "cs": "Tschechisch", "sk": "Slowakisch",
    "hr": "Kroatisch", "sr": "Serbisch", "ro": "Rumänisch", "hu": "Ungarisch", "el": "Griechisch",
    "sv": "Schwedisch", "da": "Dänisch", "no": "Norwegisch", "fi": "Finnisch", "he": "Hebräisch",
    "hi": "Hindi", "zh": "Chinesisch", "ja": "Japanisch", "ko": "Koreanisch", "vi": "Vietnamesisch",
}

LANGUAGES = {"auto": "Automatisch (Deutsch bevorzugt)", **LANG_NAMES}

DEVICES = {"auto": "Automatisch (Grafikkarte, sonst CPU)", "GPU": "Grafikkarte", "CPU": "Prozessor (CPU)"}

SETTINGS_TEMPLATE = """\
# Einstellungen des Diktier-Tools
# --------------------------------
# Am bequemsten änderst du sie über das Mikrofon-Symbol (Taskleiste bzw. Menüleiste) > "Einstellungen".
# Du kannst die Datei aber auch direkt bearbeiten; das Tool lädt sie automatisch neu.

# Sprache der Oberfläche (Menü, Einstellungen, Hinweise): de, en oder fa (Persisch)
oberflaeche: {oberflaeche}

# Push-to-Talk-Taste (gedrückt halten = Aufnahme).
# Windows: F1-F24, Pause, Rollen, Einfg, Menü, Strg rechts, Alt Gr
# macOS: Option rechts, Cmd rechts, Strg rechts, Fn, F1-F20
# (Modifikatortasten: Aufnahme startet nach kurzem Halten; mit anderer Taste zusammen bleibt es ein normales Kürzel)
taste: {taste}

# Aktiver Modus (Schlüssel aus modi.yaml), z. B. wortgetreu, geglaettet, foermlich, stichpunkte
modus: {modus}

# Sprache der Spracherkennung: auto (erkennt die Sprache selbst, Deutsch ist Standard) oder ein Kürzel wie de, en, fr
sprache: {sprache}

# Zielsprache für den Modus "Übersetzen" (Kürzel, z. B. en, pt, fa, fr, es)
zielsprache: {zielsprache}

# Whisper-Modell (Ordnername im Unterordner "models")
whisper_modell: {whisper_modell}

# Rechengerät für Whisper: auto, GPU oder CPU (unter macOS ohne Bedeutung)
geraet: {geraet}

# Lokales Sprachmodell in Ollama für alle Modi außer Wortgetreu
sprachmodell: {sprachmodell}
ollama_url: {ollama_url}

# true = das Tool startet einen eigenen Ollama-Dienst mit Grafikkarten-Beschleunigung (schneller).
# false = es nutzt die normale Ollama-Installation unter ollama_url (Standard unter macOS).
ollama_gpu: {ollama_gpu}

# true = Text direkt an der Cursorposition einfügen und danach die alte Zwischenablage wiederherstellen
auto_einfuegen: {auto_einfuegen}

# Kurzer Ton bei Start und Ende der Aufnahme
toene: {toene}

# Mikrofon (leer = Standardmikrofon des Systems)
mikrofon: {mikrofon}

# Beim Anmelden automatisch starten
autostart: {autostart}
"""


def _yaml_scalar(value) -> str:
    return yaml.safe_dump(value, allow_unicode=True, default_flow_style=True).strip().removesuffix("...").strip()


def load_settings() -> dict:
    settings = copy.deepcopy(DEFAULTS)
    if SETTINGS_FILE.exists():
        try:
            data = yaml.safe_load(SETTINGS_FILE.read_text(encoding="utf-8")) or {}
            for k in DEFAULTS:
                if k in data and data[k] is not None:
                    settings[k] = data[k]
        except Exception as exc:  # kaputte Datei: Standardwerte nutzen
            log.error("einstellungen.yaml konnte nicht gelesen werden: %s", exc)
    else:
        save_settings(settings)
    settings["taste"] = str(settings["taste"])
    from . import i18n
    i18n.set_lang(str(settings.get("oberflaeche", "de")))
    return settings


def save_settings(settings: dict) -> None:
    values = {k: _yaml_scalar(settings.get(k, DEFAULTS[k])) for k in DEFAULTS}
    tmp = SETTINGS_FILE.with_suffix(".tmp")
    tmp.write_text(SETTINGS_TEMPLATE.format(**values), encoding="utf-8")
    os.replace(tmp, SETTINGS_FILE)


def load_modes() -> dict:
    """Gibt ein dict {schluessel: {name, beschreibung, prompt|None}} zurück."""
    modes = {"wortgetreu": {"name": "Wortgetreu", "beschreibung": "Reine Transkription", "prompt": None}}
    try:
        data = yaml.safe_load(MODES_FILE.read_text(encoding="utf-8")) or {}
        loaded = {}
        for key, m in (data.get("modi") or {}).items():
            if not isinstance(m, dict):
                continue
            loaded[str(key)] = {
                "name": str(m.get("name", key)),
                "name_en": str(m["name_en"]) if m.get("name_en") else None,
                "name_fa": str(m["name_fa"]) if m.get("name_fa") else None,
                "beschreibung": str(m.get("beschreibung", "")),
                "prompt": (str(m["anweisung"]).strip() if m.get("anweisung") else None),
            }
        if loaded:
            modes = loaded
    except Exception as exc:
        log.error("modi.yaml konnte nicht gelesen werden: %s", exc)
    return modes


MODEL_MARKERS = ("openvino_encoder_model.xml", "model.bin", "weights.safetensors", "weights.npz")


def list_whisper_models() -> list[str]:
    if not MODELS_DIR.exists():
        return []
    return sorted(p.name for p in MODELS_DIR.iterdir()
                  if p.is_dir() and any((p / f).exists() for f in MODEL_MARKERS))
