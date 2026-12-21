"""Mikrofon-Aufnahme."""
from __future__ import annotations

import logging
import threading

import numpy as np
import sounddevice as sd

from .i18n import t

log = logging.getLogger("diktat")
TARGET_RATE = 16000


class MicError(Exception):
    pass


def input_devices() -> list[str]:
    """Namen der Eingabegeräte (nur MME, damit jedes Gerät einmal erscheint)."""
    try:
        names = []
        for d in sd.query_devices():
            if d["max_input_channels"] > 0 and d["hostapi"] == 0 and d["name"] not in names:
                names.append(d["name"])
        return [n for n in names if "Microsoft Soundmapper" not in n]
    except Exception:
        return []


def _find_device(name: str):
    if not name:
        return None
    for i, d in enumerate(sd.query_devices()):
        if d["max_input_channels"] > 0 and d["hostapi"] == 0 and d["name"] == name:
            return i
    log.warning("Mikrofon %r nicht gefunden, nutze Standardmikrofon.", name)
    return None


class Recorder:
    def __init__(self):
        self._chunks: list[np.ndarray] = []
        self._stream = None
        self._rate = TARGET_RATE
        self._lock = threading.Lock()

    @property
    def active(self) -> bool:
        return self._stream is not None

    def start(self, device_name: str = "") -> None:
        if self._stream is not None:
            return
        try:
            sd._terminate(); sd._initialize()  # Geräteliste auffrischen (z. B. neu eingestecktes Headset)
        except Exception:
            pass
        try:
            default_in = sd.default.device[0]
            has_input = any(d["max_input_channels"] > 0 for d in sd.query_devices())
        except Exception:
            has_input, default_in = False, -1
        if not has_input:
            raise MicError(t("mic_none"))
        device = _find_device(device_name)
        if device is None and (default_in is None or default_in < 0):
            raise MicError(t("mic_no_default"))
        self._chunks = []
        last_exc = None
        for rate in (TARGET_RATE, None):
            try:
                if rate is None:
                    info = sd.query_devices(device if device is not None else default_in)
                    rate = int(info["default_samplerate"])
                self._rate = rate
                stream = sd.InputStream(samplerate=rate, channels=1, dtype="float32",
                                        device=device, callback=self._callback, blocksize=0)
                stream.start()
                self._stream = stream
                return
            except Exception as exc:
                last_exc = exc
        raise MicError(t("mic_open", err=last_exc))

    def _callback(self, indata, frames, time_info, status):
        with self._lock:
            self._chunks.append(indata[:, 0].copy())

    def stop(self) -> np.ndarray:
        stream, self._stream = self._stream, None
        if stream is not None:
            try:
                stream.stop(); stream.close()
            except Exception:
                pass
        with self._lock:
            audio = np.concatenate(self._chunks) if self._chunks else np.zeros(0, np.float32)
            self._chunks = []
        if self._rate != TARGET_RATE and len(audio):
            n = int(len(audio) * TARGET_RATE / self._rate)
            audio = np.interp(np.linspace(0, len(audio) - 1, n), np.arange(len(audio)), audio).astype(np.float32)
        return audio
