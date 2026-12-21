"""Robustheitstests: langes Diktat, Fragen/Anweisungen im Diktat, sehr kurze Diktate."""
import os
import sys
import time

import numpy as np

os.environ["HF_HUB_OFFLINE"] = "1"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))

from diktat import config  # noqa: E402
from diktat.app import Processor  # noqa: E402
from test_modi import load_wav  # noqa: E402

p = Processor(config.load_settings())
p.setup_llm()
p.load_asr()
modes = config.load_modes()
T = os.path.join(ROOT, "tests")

long_audio = np.concatenate([load_wav(os.path.join(T, "test_de.wav"))] * 4)  # ca. 85 s
t = time.time()
raw, lang = p.transcriber.transcribe(long_audio)
print(f"Langes Diktat ({len(long_audio) / 16000:.0f} s): {time.time() - t:.1f} s, {len(raw)} Zeichen, "
      f"'Freitag' {raw.count('Freitag')}x (erwartet 4)")

for name in sys.argv[1:] or ["frage_de", "kurz_de", "anweisung_de"]:
    audio = load_wav(os.path.join(T, f"{name}.wav"))
    for key in ("geglaettet", "foermlich", "stichpunkte", "email"):
        text, hint = p.process(audio, modes[key])
        print(f"[{name} / {key}] {text!r}")
p.shutdown()
