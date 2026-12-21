"""Töne und Symbole für Taskleiste/Menüleiste (werden beim ersten Start erzeugt)."""
from __future__ import annotations

import wave

import numpy as np
from PIL import Image, ImageDraw

from .config import ASSETS_DIR
from .osdep import IS_MAC, play_sound

COLORS = {
    "laden": (140, 140, 140),
    "bereit": (46, 160, 67),
    "aufnahme": (218, 54, 51),
    "verarbeitung": (230, 150, 20),
    "fehler": (120, 120, 120),
}


def _tone(path, freqs, dur=0.07, rate=44100, vol=0.35):
    parts = []
    for f in freqs:
        t = np.arange(int(rate * dur)) / rate
        env = np.minimum(1, np.minimum(t / 0.008, (dur - t) / 0.02))
        parts.append(np.sin(2 * np.pi * f * t) * env * vol)
    data = (np.concatenate(parts) * 32767).astype(np.int16)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate); w.writeframes(data.tobytes())


def ensure_assets():
    ASSETS_DIR.mkdir(exist_ok=True)
    tones = {"start.wav": [660, 990], "stopp.wav": [990, 660], "fehler.wav": [330, 247]}
    for name, freqs in tones.items():
        p = ASSETS_DIR / name
        if not p.exists():
            _tone(p, freqs)
    ico = ASSETS_DIR / "diktiertool.ico"
    if not ico.exists():
        make_icon("bereit", 256).save(ico, sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (256, 256)])
    icns = ASSETS_DIR / "diktiertool.icns"
    if IS_MAC and not icns.exists():
        try:
            make_icon("bereit", 512).save(icns)
        except Exception:
            pass


def play(name: str):
    play_sound(ASSETS_DIR / f"{name}.wav")


def make_icon(state: str, size: int = 64) -> Image.Image:
    s = 4  # Supersampling für glatte Kanten
    S = size * s
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse((0, 0, S - 1, S - 1), fill=COLORS.get(state, COLORS["bereit"]) + (255,))
    w = (255, 255, 255, 255)
    # Mikrofon
    cx = S / 2
    mw, mh = S * 0.22, S * 0.36
    top = S * 0.17
    d.rounded_rectangle((cx - mw / 2, top, cx + mw / 2, top + mh), radius=mw / 2, fill=w)
    lw = max(1, int(S * 0.055))
    d.arc((cx - S * 0.2, top + mh * 0.35, cx + S * 0.2, top + mh + S * 0.12), 0, 180, fill=w, width=lw)
    d.line((cx, top + mh + S * 0.12, cx, S * 0.8), fill=w, width=lw)
    d.line((cx - S * 0.12, S * 0.8, cx + S * 0.12, S * 0.8), fill=w, width=lw)
    if state == "verarbeitung":  # drei Punkte statt Ständer wäre zu klein; kleiner Ring als Hinweis
        d.ellipse((S * 0.72, S * 0.72, S * 0.98, S * 0.98), fill=(255, 255, 255, 255))
        d.ellipse((S * 0.77, S * 0.77, S * 0.93, S * 0.93), fill=COLORS["verarbeitung"] + (255,))
    return img.resize((size, size), Image.LANCZOS)
