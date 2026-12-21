"""End-to-End-Test des LAUFENDEN Tools mit eingespielter Testdatei statt Mikrofon.

Für jeden Modus: Modus umstellen, F9 drücken/loslassen, Ergebnis aus der Zwischenablage lesen.
Aufruf: .venv\\Scripts\\python.exe tests\\e2e_test.py [datei_16khz.wav]
"""
import os
import shutil
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from pynput.keyboard import Controller, Key  # noqa: E402

from diktat import clipboard, config  # noqa: E402

wav = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "tests", "live_de16.wav")
kb = Controller()
original = config.load_settings()


def dictate(timeout=40):
    shutil.copy(wav, config.CACHE_DIR / "testaudio.wav")
    clipboard.set_text("ALTER INHALT")
    kb.press(Key.f9); time.sleep(0.6); kb.release(Key.f9)
    t = time.time()
    while time.time() - t < timeout:
        time.sleep(0.2)
        txt = clipboard.get_text()
        if txt != "ALTER INHALT":
            return txt, time.time() - t
    return None, timeout


try:
    for key, mode in config.load_modes().items():
        s = config.load_settings(); s["modus"] = key; s["auto_einfuegen"] = False
        config.save_settings(s); time.sleep(1.6)  # Tool lädt Einstellungen neu
        txt, dt = dictate()
        print(f"=== {mode['name']} ({dt:.1f} s nach Loslassen) ===\n{txt}\n")
finally:
    config.save_settings(original)
