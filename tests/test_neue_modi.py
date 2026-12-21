"""Testet die Modi Übersetzen (mehrere Zielsprachen) und E-Mail sowie das Erzwingen weiterer Sprachen."""
import os
import sys
import time

os.environ["HF_HUB_OFFLINE"] = "1"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))

from diktat import config  # noqa: E402
from diktat.app import Processor  # noqa: E402
from test_modi import load_wav  # noqa: E402

settings = config.load_settings()
p = Processor(settings)
p.setup_llm()
p.load_asr()
modes = config.load_modes()

audio = load_wav(os.path.join(ROOT, "tests", "test_de.wav"))
for target in ("en", "pt", "fa"):
    settings["zielsprache"] = target
    t = time.time()
    text, hint = p.process(audio, modes["uebersetzen"])
    print(f"=== Übersetzen -> {config.LANG_NAMES[target]} ({time.time() - t:.1f} s) ===\n{text}\n{hint or ''}")

mail = load_wav(os.path.join(ROOT, "tests", "mail_de.wav"))
t = time.time()
text, hint = p.process(mail, modes["email"])
print(f"=== E-Mail ({time.time() - t:.1f} s) ===\n{text}\n{hint or ''}")

for lang in ("pt", "fa"):
    raw, detected = p.transcriber.transcribe(audio, lang)
    print(f"Spracherkennung mit erzwungener Sprache {lang}: ok ({len(raw)} Zeichen)")
p.shutdown()
