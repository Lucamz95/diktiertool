"""Testet den Tastatur-Hook isoliert (ohne Tool): Halten, Kürzel-Erkennung, keine Verzögerung."""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pynput.keyboard import Controller, Key  # noqa: E402

from diktat.hotkey import PushToTalk  # noqa: E402

kb = Controller()
for key_name, key in (("F9", Key.f9), ("Alt Gr", Key.alt_gr), ("Strg rechts", Key.ctrl_r)):
    ev = []
    ptt = PushToTalk(key_name, lambda: ev.append("press"), lambda: ev.append("release"), lambda: ev.append("cancel"))
    ptt.start(); time.sleep(0.3)
    kb.press(key); time.sleep(0.8); kb.release(key); time.sleep(0.3)
    held = list(ev); ev.clear()
    kb.press(key); time.sleep(0.05); kb.press(Key.shift); kb.release(Key.shift); kb.release(key); time.sleep(0.4)
    quick_combo = list(ev); ev.clear()
    kb.press(key); time.sleep(0.5); kb.press(Key.shift); kb.release(Key.shift); time.sleep(0.1); kb.release(key); time.sleep(0.3)
    slow_combo = list(ev)
    ptt.stop(); time.sleep(0.2)
    print(f"{key_name:12} halten={held}  schnelles Kürzel={quick_combo}  langsames Kürzel={slow_combo}")

# Latenz: wie lange braucht ein normaler Tastendruck durch den Hook?
ptt = PushToTalk("F9", lambda: time.sleep(2), lambda: None)  # absichtlich langsamer Handler
ptt.start(); time.sleep(0.3)
t = time.perf_counter()
kb.press(Key.f9); kb.release(Key.f9)
print(f"Tastendruck trotz 2 s langsamem Handler sofort zurück: {1000 * (time.perf_counter() - t):.0f} ms")
ptt.stop()
