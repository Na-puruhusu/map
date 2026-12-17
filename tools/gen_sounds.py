#!/usr/bin/env python3
"""Synthesise the original gun sound effects (no samples are used) and write
assets/ww2arms/sounds/<name>.ogg plus assets/ww2arms/sounds.json.

Names must match ModSounds.java and the animation cues in tools/kar98k_def.py; the script
stops if they disagree. Requires numpy and ffmpeg (libvorbis).

Usage (repo root): python3 tools/gen_sounds.py
"""
import json
import re
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "src/main/resources/assets/ww2arms"
MODSOUNDS = ROOT / "src/main/java/com/napuruhusu/ww2arms/registry/ModSounds.java"
sys.path.insert(0, str(Path(__file__).resolve().parent))

SR = 44100


# ------------------------------------------------------------------ building blocks
def rng_for(name):
    return np.random.default_rng(sum(ord(c) * (i + 1) for i, c in enumerate(name)))


def tvec(seconds):
    return np.arange(int(seconds * SR)) / SR


def noise(rng, n):
    return rng.standard_normal(n)


def fft_filter(x, lo=None, hi=None):
    """Brick-wall band filter with smoothed edges (good enough for sound effects)."""
    spec = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    mask = np.ones_like(f)
    if lo:
        mask *= 1 / (1 + (lo / np.maximum(f, 1e-3)) ** 6)
    if hi:
        mask *= 1 / (1 + (f / hi) ** 6)
    return np.fft.irfft(spec * mask, len(x))


def env_exp(t, tau, attack=0.0008):
    e = np.exp(-t / tau)
    if attack > 0:
        e = e * np.minimum(1.0, t / attack)
    return e


def ring(t, freqs, taus, amps=None):
    """Sum of damped sinusoids: struck metal."""
    amps = amps or [1.0] * len(freqs)
    out = np.zeros_like(t)
    for f, tau, a in zip(freqs, taus, amps):
        out += a * np.sin(2 * np.pi * f * t) * np.exp(-t / tau)
    return out


def place(buf, sound, at):
    i = int(at * SR)
    if i >= len(buf):
        return
    n = min(len(sound), len(buf) - i)
    buf[i:i + n] += sound[:n]


def echo(x, taps):
    out = x.copy()
    for delay, gain in taps:
        d = int(delay * SR)
        if d < len(x):
            out[d:] += x[:len(x) - d] * gain
    return out


def finish(x, peak=0.9, fade=0.01):
    x = x - np.mean(x)
    x = x / max(np.max(np.abs(x)), 1e-9) * peak
    n = int(fade * SR)
    x[-n:] *= np.linspace(1, 0, n)
    return x


# ------------------------------------------------------------------------- sounds
def s_shot(rng):
    t = tvec(1.8)
    crack = fft_filter(noise(rng, len(t)), lo=1800) * env_exp(t, 0.010, 0.0002)
    snap = np.sin(2 * np.pi * 2600 * t) * env_exp(t, 0.004, 0.0001) * 0.7
    boom_noise = fft_filter(noise(rng, len(t)), hi=500) * env_exp(t, 0.11, 0.0015)
    sweep = np.sin(2 * np.pi * np.cumsum(38 + 90 * np.exp(-t / 0.05)) / SR) * env_exp(t, 0.16, 0.002)
    body = fft_filter(noise(rng, len(t)), lo=250, hi=2200) * env_exp(t, 0.06, 0.001)
    dry = 1.0 * crack + 0.8 * snap + 1.1 * boom_noise + 0.9 * sweep + 0.45 * body
    tail = fft_filter(noise(rng, len(t)), lo=150, hi=1400) * env_exp(t, 0.42, 0.02) * 0.22
    out = echo(dry + tail, [(0.043, 0.30), (0.097, 0.2), (0.19, 0.12), (0.33, 0.07)])
    return finish(np.tanh(out * 1.4), 0.95)


def s_bolt_open(rng):
    t = tvec(0.62)
    out = np.zeros_like(t)
    place(out, ring(tvec(0.18), [2300, 3700, 5600], [0.025, 0.018, 0.010]) * 0.8, 0.0)   # unlock
    slide = fft_filter(noise(rng, int(0.22 * SR)), lo=1200, hi=5200)
    slide *= np.hanning(len(slide)) * 0.55 * (1 + 0.5 * np.sin(2 * np.pi * 70 * tvec(0.22)))
    place(out, slide, 0.07)
    place(out, ring(tvec(0.3), [1500, 2650, 4300], [0.05, 0.03, 0.02]) * 0.9, 0.30)     # stop
    place(out, np.sin(2 * np.pi * 120 * tvec(0.12)) * env_exp(tvec(0.12), 0.03) * 0.6, 0.30)
    return finish(out, 0.8)


def s_bolt_close(rng):
    t = tvec(0.6)
    out = np.zeros_like(t)
    slide = fft_filter(noise(rng, int(0.2 * SR)), lo=1000, hi=4600)
    slide *= np.hanning(len(slide)) * 0.5
    place(out, slide, 0.0)
    place(out, ring(tvec(0.35), [900, 1700, 3100], [0.07, 0.04, 0.02]) * 1.0, 0.19)   # lock up
    place(out, np.sin(2 * np.pi * 95 * tvec(0.16)) * env_exp(tvec(0.16), 0.04) * 0.9, 0.19)
    place(out, fft_filter(noise(rng, int(0.05 * SR)), lo=2500) * env_exp(tvec(0.05), 0.01) * 0.5, 0.19)
    return finish(out, 0.85)


def s_clip_load(rng):
    t = tvec(0.55)
    out = np.zeros_like(t)
    scrape = fft_filter(noise(rng, int(0.2 * SR)), lo=2500, hi=7000)
    scrape *= np.hanning(len(scrape)) * (0.5 + 0.5 * np.sin(2 * np.pi * 45 * tvec(0.2)) ** 2) * 0.5
    place(out, scrape, 0.0)
    place(out, ring(tvec(0.25), [1900, 3300, 5100], [0.03, 0.02, 0.012]) * 0.9, 0.21)
    place(out, np.sin(2 * np.pi * 160 * tvec(0.1)) * env_exp(tvec(0.1), 0.025) * 0.5, 0.21)
    return finish(out, 0.75)


def s_round_push(rng):
    t = tvec(0.5)
    out = np.zeros_like(t)
    for k in range(5):
        at = 0.02 + k * 0.047 + rng.random() * 0.004
        tick = ring(tvec(0.09), [3400 + 150 * k, 5300], [0.012, 0.007])
        place(out, tick * (0.65 + 0.07 * k), at)
        place(out, fft_filter(noise(rng, int(0.01 * SR)), lo=2000) * 0.2, at)
    place(out, ring(tvec(0.25), [1200, 2100], [0.05, 0.03]) * 0.55, 0.30)   # clip leaves
    return finish(out, 0.7)


def s_dry_click(rng):
    t = tvec(0.22)
    out = ring(t, [2800, 4700], [0.015, 0.008]) * 0.9
    out += np.sin(2 * np.pi * 210 * t) * env_exp(t, 0.02) * 0.5
    out += fft_filter(noise(rng, len(t)), lo=3000) * env_exp(t, 0.004) * 0.4
    return finish(out, 0.7)


def s_brass_drop(rng):
    t = tvec(0.55)
    out = np.zeros_like(t)
    for at, gain, f in ((0.0, 1.0, 4300), (0.115, 0.6, 4500), (0.19, 0.33, 4700), (0.24, 0.16, 4900)):
        place(out, ring(tvec(0.25), [f, f * 1.51, f * 2.3], [0.07, 0.04, 0.02]) * gain, at)
    return finish(out, 0.6)


def s_draw(rng):
    t = tvec(0.75)
    out = np.zeros_like(t)
    cloth = fft_filter(noise(rng, int(0.4 * SR)), lo=350, hi=2400)
    cloth *= np.hanning(len(cloth)) ** 1.5 * (0.6 + 0.4 * np.sin(2 * np.pi * 9 * tvec(0.4)) ** 2)
    place(out, cloth * 0.5, 0.0)
    place(out, np.sin(2 * np.pi * 170 * tvec(0.15)) * env_exp(tvec(0.15), 0.035) * 0.8, 0.36)    # wood
    place(out, fft_filter(noise(rng, int(0.06 * SR)), lo=500, hi=3000) * env_exp(tvec(0.06), 0.012) * 0.6, 0.36)
    place(out, ring(tvec(0.3), [2400, 3900], [0.06, 0.04]) * 0.25, 0.40)                          # sling
    return finish(out, 0.7)


SOUNDS = {
    "shot": s_shot, "bolt_open": s_bolt_open, "bolt_close": s_bolt_close, "clip_load": s_clip_load,
    "round_push": s_round_push, "dry_click": s_dry_click, "brass_drop": s_brass_drop, "draw": s_draw,
}


def check_names():
    src = MODSOUNDS.read_text(encoding="utf-8")
    m = re.search(r'new String\[\]\{(.*?)\}', src, re.S)
    java = re.findall(r'"([a-z_]+)"', m.group(1))
    errors = []
    if set(java) != set(SOUNDS):
        errors.append(f"ModSounds.java {sorted(java)} != generator {sorted(SOUNDS)}")
    import kar98k_def
    for clip, cues in kar98k_def.build_animations()["cues"].items():
        for cue in cues:
            if cue["sound"] not in SOUNDS:
                errors.append(f"cue {clip}:{cue['t']} uses unknown sound {cue['sound']}")
    if errors:
        print("Sound name check FAILED, nothing was written:", file=sys.stderr)
        for e in errors:
            print("  - " + e, file=sys.stderr)
        sys.exit(1)


def write_ogg(name, samples):
    out = ASSETS / "sounds" / f"{name}.ogg"
    out.parent.mkdir(parents=True, exist_ok=True)
    pcm = (np.clip(samples, -1, 1) * 32767).astype("<i2")
    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp) / f"{name}.wav"
        with wave.open(str(wav), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(SR)
            w.writeframes(pcm.tobytes())
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav), "-ac", "1",
                        "-c:a", "libvorbis", "-q:a", "5", str(out)], check=True)
    return out


def main():
    check_names()
    for name, fn in SOUNDS.items():
        samples = fn(rng_for(name))
        out = write_ogg(name, samples)
        print(f"{name}: {len(samples) / SR:.2f}s {out.stat().st_size // 1024} KiB")
    sounds_json = {name: {"sounds": [f"ww2arms:{name}"]} for name in SOUNDS}
    sounds_json["shot"]["subtitle"] = "subtitles.ww2arms.shot"
    (ASSETS / "sounds.json").write_text(json.dumps(sounds_json, indent=2) + "\n",
                                        encoding="utf-8", newline="\n")
    print("wrote sounds.json")


if __name__ == "__main__":
    main()
