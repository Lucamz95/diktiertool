"""Testet alle Modi mit einer WAV-Datei (ohne Taskleiste, ohne Mikrofon).

Aufruf:  .venv\\Scripts\\python.exe tests\\test_modi.py [datei.wav] [--ohne-ollama]
"""
import os
import sys
import time
import wave

os.environ["HF_HUB_OFFLINE"] = "1"
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np  # noqa: E402

from diktat import config  # noqa: E402
from diktat.app import Processor  # noqa: E402


def load_wav(path):
    with wave.open(path) as w:
        assert w.getframerate() == 16000 and w.getnchannels() == 1, "Bitte 16 kHz mono WAV"
        return np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    wav = args[0] if args else os.path.join(os.path.dirname(__file__), "test_de.wav")
    settings = config.load_settings()
    if "--ohne-ollama" in sys.argv:
        settings["ollama_url"] = "http://127.0.0.1:1"  # simuliert: Ollama nicht erreichbar
    if "--ohne-ollama" in sys.argv:
        settings["ollama_gpu"] = False
    p = Processor(settings)
    if "--ohne-ollama" not in sys.argv:
        p.setup_llm()
        print(f"Sprachmodell: {p.ollama.model} über {p.ollama.url}")
    t = time.time()
    p.load_asr()
    print(f"Whisper geladen auf {p.transcriber.device} in {time.time() - t:.1f} s\n")
    audio = load_wav(wav)
    for key, mode in config.load_modes().items():
        t = time.time()
        text, hint = p.process(audio, mode)
        print(f"=== {mode['name']} ({time.time() - t:.1f} s) ===")
        print(text)
        if hint:
            print(f"[Hinweis] {hint}")
        print()
    p.shutdown()


if __name__ == "__main__":
    main()
