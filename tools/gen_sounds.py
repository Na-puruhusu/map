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
PROFILES = {
    "rifle": dict(crack_hz=2600, boom_f=38, boom_sweep=90, boom_tau=0.11, body_lo=250, body_hi=2200),
    "garand": dict(crack_hz=2150, boom_f=34, boom_sweep=80, boom_tau=0.13, body_lo=220, body_hi=2000),
}


def gunshot(rng, profile, band):
    """Muzzle report. band: close / mid (30-120 m) / far (>120 m: darker, softer attack, long echoes)."""
    q = PROFILES[profile]
    dur = {"close": 1.9, "mid": 2.5, "far": 3.4}[band]
    t = tvec(dur)
    n = len(t)
    crack = fft_filter(noise(rng, n), lo=1800) * env_exp(t, 0.010, 0.0002)
    snap = np.sin(2 * np.pi * q["crack_hz"] * t) * env_exp(t, 0.004, 0.0001) * 0.7
    boom_noise = fft_filter(noise(rng, n), hi=500) * env_exp(t, q["boom_tau"], 0.0015)
    sweep = np.sin(2 * np.pi * np.cumsum(q["boom_f"] + q["boom_sweep"] * np.exp(-t / 0.05)) / SR) \
        * env_exp(t, 0.16, 0.002)
    body = fft_filter(noise(rng, n), lo=q["body_lo"], hi=q["body_hi"]) * env_exp(t, 0.06, 0.001)
    if band == "close":
        dry = 1.0 * crack + 0.8 * snap + 1.1 * boom_noise + 0.9 * sweep + 0.45 * body
        tail_tau, tail_gain, hi_cut, peak = 0.42, 0.22, None, 0.95
        taps = [(0.043, 0.30), (0.097, 0.2), (0.19, 0.12), (0.33, 0.07)]
    elif band == "mid":
        dry = 0.45 * crack + 0.3 * snap + 1.1 * boom_noise + 0.9 * sweep + 0.5 * body
        tail_tau, tail_gain, hi_cut, peak = 0.7, 0.35, 3800, 0.85
        taps = [(0.08, 0.35), (0.19, 0.25), (0.36, 0.17), (0.6, 0.1)]
    else:
        dry = 0.08 * crack + 1.0 * boom_noise + 0.8 * sweep + 0.5 * body
        dry = dry * (1 - np.exp(-t / 0.014))  # the sharp attack is gone at that distance
        tail_tau, tail_gain, hi_cut, peak = 1.2, 0.5, 1500, 0.7
        taps = [(0.12, 0.4), (0.25, 0.3), (0.45, 0.22), (0.8, 0.15), (1.3, 0.08)]
    if hi_cut:
        dry = fft_filter(dry, hi=hi_cut)
    tail = fft_filter(noise(rng, n), lo=150, hi=hi_cut or 1400) * env_exp(t, tail_tau, 0.02) * tail_gain
    out = echo(dry + tail, taps)
    return finish(np.tanh(out * 1.4), peak)


def s_shot_rifle(rng):
    return gunshot(rng, "rifle", "close")


def s_shot_rifle_mid(rng):
    return gunshot(rng, "rifle", "mid")


def s_shot_rifle_far(rng):
    return gunshot(rng, "rifle", "far")


def s_shot_garand(rng):
    return gunshot(rng, "garand", "close")


def s_shot_garand_mid(rng):
    return gunshot(rng, "garand", "mid")


def s_shot_garand_far(rng):
    return gunshot(rng, "garand", "far")


def s_bullet_crack(rng):
    t = tvec(0.18)
    out = fft_filter(noise(rng, len(t)), lo=2500) * env_exp(t, 0.0025, 0.00005)
    out += 0.8 * np.sin(2 * np.pi * 3300 * t) * env_exp(t, 0.0015, 0.00005)
    place(out, -0.4 * out[:int(0.01 * SR)].copy(), 0.0009)  # N-wave: the pressure dips back
    out += fft_filter(noise(rng, len(t)), lo=600, hi=2200) * env_exp(t, 0.02, 0.001) * 0.25
    return finish(out, 0.9)


def _whiz(rng, f0, tau, dur, air):
    t = tvec(dur)
    f = f0 * np.exp(-t / tau) + 1200
    tone = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.35
    airy = fft_filter(noise(rng, len(t)), lo=1800, hi=7500)
    env = np.minimum(1.0, t / 0.04) * np.exp(-np.maximum(t - 0.04, 0) / (tau * 0.75))
    trem = 1 + 0.15 * np.sin(2 * np.pi * 38 * t)
    return finish((tone + air * airy) * env * trem, 0.8)


def s_bullet_whiz(rng, variant=0):
    return _whiz(rng, (4600, 3800)[variant], (0.22, 0.3)[variant], 0.6, (0.9, 0.7)[variant])


def s_impact_ricochet(rng, variant=0):
    t = tvec(0.85)
    f = (3400, 2700)[variant] * np.exp(-t / 0.33) + (900, 700)[variant]
    zing = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.22)
    ping = ring(t, [2350, 3900, 5800], [0.12, 0.08, 0.05])
    burst = fft_filter(noise(rng, len(t)), lo=1500) * env_exp(t, 0.012, 0.0003)
    return finish(0.7 * zing + 0.3 * ping + 0.9 * burst, 0.75)


def s_tail_small(rng):
    t = tvec(1.0)
    x = fft_filter(noise(rng, len(t)), lo=500, hi=5500) * env_exp(t, 0.16, 0.012)
    x = echo(x, [(0.009, 0.7), (0.017, 0.55), (0.026, 0.4), (0.041, 0.3)])  # flutter in a tight space
    return finish(x, 0.7)


def s_tail_large(rng):
    t = tvec(3.0)
    x = fft_filter(noise(rng, len(t)), lo=120, hi=2400) * env_exp(t, 0.8, 0.03)
    x = echo(x, [(0.07, 0.4), (0.15, 0.3), (0.29, 0.22)])
    return finish(x, 0.7)


def s_tinnitus(rng):
    t = tvec(4.0)
    x = np.sin(2 * np.pi * 6300 * t) * 0.6 + np.sin(2 * np.pi * 6340 * t) * 0.3 + np.sin(2 * np.pi * 8100 * t) * 0.2
    x *= np.minimum(1.0, t / 0.05) * np.exp(-t / 1.5)
    return finish(x, 0.5, fade=0.3)


def s_garand_ping(rng):
    t = tvec(1.3)
    out = ring(t, [2760, 4630, 6900, 3900], [0.35, 0.22, 0.12, 0.30], [1.0, 0.7, 0.4, 0.5])
    spring = fft_filter(noise(rng, int(0.05 * SR)), lo=1500) * env_exp(tvec(0.05), 0.012, 0.0004)
    place(out, spring * 1.2, 0.0)
    place(out, ring(tvec(0.4), [5200, 7300], [0.08, 0.05]) * 0.3, 0.12)   # the clip rattling to a stop
    return finish(out, 0.85)


def s_garand_bolt(rng):
    t = tvec(0.5)
    out = ring(t, [700, 1350, 2500], [0.06, 0.04, 0.025], [1.0, 0.8, 0.5])
    out += np.sin(2 * np.pi * 90 * t) * env_exp(t, 0.05, 0.001) * 0.9
    out += fft_filter(noise(rng, len(t)), lo=1500) * env_exp(t, 0.01, 0.0003) * 0.5
    return finish(out, 0.85)


def s_garand_clip_in(rng):
    t = tvec(0.7)
    out = np.zeros_like(t)
    scrape = fft_filter(noise(rng, int(0.25 * SR)), lo=1800, hi=6500)
    scrape *= np.hanning(len(scrape)) * 0.5
    place(out, scrape, 0.0)
    place(out, ring(tvec(0.4), [1100, 2050, 3600], [0.06, 0.04, 0.02]) * 0.9, 0.24)
    place(out, np.sin(2 * np.pi * 140 * tvec(0.15)) * env_exp(tvec(0.15), 0.03) * 0.6, 0.24)
    return finish(out, 0.8)


def s_garand_release(rng):
    t = tvec(0.35)
    out = ring(t, [3000, 4600], [0.02, 0.012]) * 0.8
    place(out, ring(tvec(0.25), [900, 1600], [0.05, 0.03]) * 0.8, 0.06)
    place(out, np.sin(2 * np.pi * 110 * tvec(0.12)) * env_exp(tvec(0.12), 0.03) * 0.7, 0.06)
    return finish(out, 0.8)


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


# event name -> (generator, number of variants). Variant generators take (rng, index).
SOUNDS = {
    "shot_rifle": (s_shot_rifle, 1), "shot_rifle_mid": (s_shot_rifle_mid, 1),
    "shot_rifle_far": (s_shot_rifle_far, 1),
    "shot_garand": (s_shot_garand, 1), "shot_garand_mid": (s_shot_garand_mid, 1),
    "shot_garand_far": (s_shot_garand_far, 1),
    "bullet_crack": (s_bullet_crack, 1), "bullet_whiz": (s_bullet_whiz, 2),
    "impact_ricochet": (s_impact_ricochet, 2),
    "tail_small": (s_tail_small, 1), "tail_large": (s_tail_large, 1), "tinnitus": (s_tinnitus, 1),
    "bolt_open": (s_bolt_open, 1), "bolt_close": (s_bolt_close, 1), "clip_load": (s_clip_load, 1),
    "round_push": (s_round_push, 1), "dry_click": (s_dry_click, 1), "brass_drop": (s_brass_drop, 1),
    "draw": (s_draw, 1),
    "garand_ping": (s_garand_ping, 1), "garand_bolt": (s_garand_bolt, 1),
    "garand_clip_in": (s_garand_clip_in, 1), "garand_release": (s_garand_release, 1),
}


def check_names():
    src = MODSOUNDS.read_text(encoding="utf-8")
    m = re.search(r'new String\[\]\{(.*?)\}\)', src, re.S)
    java = re.findall(r'"([a-z_]+)"', m.group(1))
    errors = []
    if set(java) != set(SOUNDS):
        errors.append(f"ModSounds.java {sorted(java)} != generator {sorted(SOUNDS)}")
    import gen_gun_models
    for gun_id, mod in gen_gun_models.GUNS.items():
        for clip, cues in mod.build_animations()["cues"].items():
            for cue in cues:
                if cue["sound"] not in SOUNDS:
                    errors.append(f"{gun_id} cue {clip}:{cue['t']} uses unknown sound {cue['sound']}")
    if errors:
        print("Sound name check FAILED, nothing was written:", file=sys.stderr)
        for e in errors:
            print("  - " + e, file=sys.stderr)
        sys.exit(1)


def write_ogg(name, samples):
    out = ASSETS / "sounds" / f"{name}.ogg"
    out.parent.mkdir(parents=True, exist_ok=True)
    # Vorbis overshoots the source peak by up to ~20 %, so leave headroom to avoid clipping.
    pcm = (np.clip(samples * 0.8, -1, 1) * 32767).astype("<i2")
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
    sounds_json = {}
    for name, (fn, variants) in SOUNDS.items():
        files = []
        for v in range(variants):
            file_name = name if variants == 1 else f"{name}_{v + 1}"
            rng = rng_for(file_name)
            samples = fn(rng) if variants == 1 else fn(rng, v)
            out = write_ogg(file_name, samples)
            files.append(f"ww2arms:{file_name}")
            print(f"{file_name}: {len(samples) / SR:.2f}s {out.stat().st_size // 1024} KiB")
        sounds_json[name] = {"sounds": files}
    sounds_json["shot_rifle"]["subtitle"] = "subtitles.ww2arms.shot"
    sounds_json["shot_garand"]["subtitle"] = "subtitles.ww2arms.shot"
    sounds_json["bullet_whiz"]["subtitle"] = "subtitles.ww2arms.whiz"
    (ASSETS / "sounds.json").write_text(json.dumps(sounds_json, indent=2) + "\n",
                                        encoding="utf-8", newline="\n")
    print("wrote sounds.json")


if __name__ == "__main__":
    main()
