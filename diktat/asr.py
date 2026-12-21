"""Lokale Spracherkennung mit Whisper.

Windows: OpenVINO (Intel-Grafik oder CPU), faster-whisper (NVIDIA/CPU).
macOS (Apple Silicon): MLX auf der Grafikeinheit des Mac.
"""
from __future__ import annotations

import logging
import re
import time

import numpy as np

from .config import CACHE_DIR, MODELS_DIR

from .i18n import t

log = logging.getLogger("diktat")

SAMPLE_RATE = 16000

# Typische Whisper-"Halluzinationen" bei Stille (stammen aus Untertitel-Trainingsdaten).
_HALLUCINATIONS = re.compile(
    r"^\W*(untertitel(ung)? (im auftrag des|der|von|durch).*|vielen dank( fürs| für's)? zu(schauen|sehen|hören).*|"
    r"copyright.*|.*amara\.org.*|thank you for watching.*|thanks for watching.*|\.+|)\W*$",
    re.IGNORECASE,
)


class AsrError(Exception):
    pass


def _nvidia_available() -> bool:
    try:
        import ctranslate2
        return ctranslate2.get_cuda_device_count() > 0
    except Exception:
        return False


class Transcriber:
    def __init__(self, model_name: str, device: str = "auto"):
        self.model_name = model_name
        self.requested_device = device
        self.backend = None
        self.device = None
        self._pipe = None
        path = MODELS_DIR / model_name
        if not path.exists():
            raise AsrError(t("asr_missing", name=model_name))
        t0 = time.time()
        if (path / "openvino_encoder_model.xml").exists():
            self._load_openvino(path, device)
        elif (path / "model.bin").exists():
            self._load_faster_whisper(path, device)
        elif (path / "weights.safetensors").exists() or (path / "weights.npz").exists():
            self._load_mlx(path)
        else:
            raise AsrError(t("asr_invalid", name=model_name))
        log.info("Whisper geladen: %s auf %s (%s) in %.1f s", model_name, self.device, self.backend, time.time() - t0)

    # ------------------------------------------------------------------ laden
    def _load_openvino(self, path, device):
        import openvino as ov
        import openvino_genai as og

        available = ov.Core().available_devices
        if device == "auto":
            candidates = ["GPU", "CPU"] if "GPU" in available else ["CPU"]
        else:
            candidates = [device, "CPU"] if device != "CPU" else ["CPU"]
        CACHE_DIR.mkdir(exist_ok=True)
        last_exc = None
        for dev in candidates:
            if dev not in available:
                continue
            try:
                self._pipe = og.WhisperPipeline(str(path), dev, CACHE_DIR=str(CACHE_DIR / "openvino"))
                self.backend, self.device = "openvino", dev
                return
            except Exception as exc:  # z. B. Grafiktreiber-Problem: auf CPU ausweichen
                log.warning("Whisper auf %s nicht ladbar: %s", dev, exc)
                last_exc = exc
        raise AsrError(t("asr_failed", err=last_exc))

    def _load_faster_whisper(self, path, device):
        from faster_whisper import WhisperModel

        use_cuda = device in ("auto", "GPU") and _nvidia_available()
        dev, ctype = ("cuda", "float16") if use_cuda else ("cpu", "int8")
        self._pipe = WhisperModel(str(path), device=dev, compute_type=ctype)
        self.backend, self.device = "faster-whisper", "GPU" if use_cuda else "CPU"

    def _load_mlx(self, path):
        from concurrent.futures import ThreadPoolExecutor

        import mlx_whisper

        self._mlx = mlx_whisper
        self._pipe = str(path)
        # MLX-Daten gehören zu dem Thread, der sie erzeugt hat: alles in einem festen Thread rechnen
        self._mlx_thread = ThreadPoolExecutor(max_workers=1, thread_name_prefix="mlx")
        # einmal kurz rechnen, damit das Modell im Speicher liegt und das erste Diktat schnell geht
        self._mlx_thread.submit(mlx_whisper.transcribe, np.zeros(SAMPLE_RATE, np.float32),
                                path_or_hf_repo=self._pipe, language="de").result()
        self.backend, self.device = "mlx", "GPU"

    # ------------------------------------------------------------ erkennen
    def transcribe(self, audio: np.ndarray, language: str = "auto", prefer: str = "de") -> tuple[str, str]:
        """Gibt (text, sprache) zurück. audio: float32 mono 16 kHz."""
        duration = len(audio) / SAMPLE_RATE
        lang = None if language == "auto" else language
        text, detected = self._run(audio, lang)
        # Bei sehr kurzen Aufnahmen verschätzt sich die Spracherkennung leicht: dann die bevorzugte Sprache
        # (Sprache der Oberfläche) nehmen.
        if language == "auto" and prefer and detected and detected != prefer and duration < 2.0:
            text, detected = self._run(audio, prefer)
        text = " ".join(text.split())
        if _HALLUCINATIONS.match(text):
            log.info("Verworfen (wahrscheinlich Stille/Halluzination): %r", text)
            text = ""
        return text, detected or (lang or "")

    def _run(self, audio, lang):
        if self.backend == "openvino":
            kw = {"task": "transcribe", "return_timestamps": False}
            if lang:
                kw["language"] = f"<|{lang}|>"
            res = self._pipe.generate(audio.tolist(), **kw)
            detected = (getattr(res, "language", "") or "").strip("<|>")
            return res.texts[0].strip(), detected
        if self.backend == "mlx":
            res = self._mlx_thread.submit(self._mlx.transcribe, audio.astype(np.float32), path_or_hf_repo=self._pipe,
                                          language=lang, condition_on_previous_text=False, verbose=None).result()
            return str(res.get("text", "")).strip(), str(res.get("language") or "")
        segments, info = self._pipe.transcribe(audio, language=lang, beam_size=5, vad_filter=True)
        return " ".join(s.text.strip() for s in segments), info.language
