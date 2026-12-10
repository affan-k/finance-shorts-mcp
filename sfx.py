"""Copyright-free sound effects, generated from scratch, placed on the video's timeline.

whoosh : on every cut between scenes
pop    : when a headline, list or button appears
ching  : when a money counter or growth chart finishes counting
"""
import numpy as np
import soundfile as sf

SR = 44100


def _env(n, attack, decay):
    t = np.arange(n) / SR
    return np.minimum(t / max(attack, 1e-4), 1) * np.exp(-t / decay)


def whoosh(dur=0.45):
    n = int(SR * dur)
    noise = np.random.default_rng(7).standard_normal(n)
    out, y = np.zeros(n), 0.0
    for i in range(n):  # sweeping low-pass: dark to bright to dark
        p = i / n
        a = 0.02 + 0.35 * np.sin(np.pi * p) ** 2
        y += a * (noise[i] - y)
        out[i] = y
    env = np.sin(np.pi * np.linspace(0, 1, n)) ** 1.5
    return 0.9 * out * env / (np.max(np.abs(out)) + 1e-9)


def pop(dur=0.09):
    n = int(SR * dur)
    t = np.arange(n) / SR
    f = 900 - 400 * t / dur
    return 0.8 * np.sin(2 * np.pi * np.cumsum(f) / SR) * _env(n, 0.002, 0.025)


def ching(dur=0.7):
    n = int(SR * dur)
    t = np.arange(n) / SR
    tone = (np.sin(2 * np.pi * 2093 * t) + 0.7 * np.sin(2 * np.pi * 2637 * t)
            + 0.4 * np.sin(2 * np.pi * 3136 * t)) * _env(n, 0.002, 0.22)
    click = np.random.default_rng(3).standard_normal(n) * _env(n, 0.0005, 0.006)
    return 0.5 * tone / 2.1 + 0.3 * click


def scribble(dur):
    """Soft marker-on-paper sound for the sketch style."""
    n = int(SR * dur)
    rng = np.random.default_rng(int(dur * 1000))
    noise = rng.standard_normal(n)
    hp = np.diff(noise, prepend=0)                      # brighter, papery
    t = np.arange(n) / SR
    mod = 0.55 + 0.45 * np.sin(2 * np.pi * (9 + 3 * np.sin(2 * np.pi * 0.7 * t)) * t) ** 2
    gaps = (np.sin(2 * np.pi * 1.3 * t + rng.uniform(0, 6)) > -0.6).astype(float)
    env = np.minimum(t / 0.05, 1) * np.minimum((dur - t) / 0.1, 1)
    return 0.5 * hp * mod * gaps * env / 3


def build_track(spec, durations, out):
    total = sum(durations) + 1.0
    track = np.zeros(int(SR * total))

    def place(sound, at, gain):
        i = int(SR * max(0.0, at))
        j = min(len(track), i + len(sound))
        track[i:j] += gain * sound[: j - i]

    w, p, c = whoosh(), pop(), ching()
    t = 0.0
    for k, (sc, dur) in enumerate(zip(spec["scenes"], durations)):
        kind = sc.get("type", "headline")
        if k > 0:
            place(w, t - 0.18, 0.22)
        if kind in ("headline", "list", "cta"):
            place(p, t + 0.05, 0.3)
        if kind == "list":
            for j in range(1, len(sc.get("items", []))):
                place(p, t + 0.4 + j * 0.5, 0.3)
        if spec.get("style") == "sketch" and spec.get("scribble", False):
            draw_t = max(1.0, min(dur * (0.78 if k == 0 else 0.88), 10.0))
            place(scribble(draw_t), t, 0.35)
        if kind in ("counter", "growth") and dur > 1.8:
            place(c, t + (1.6 if kind == "counter" else 3.0), 0.4)
        t += dur
    peak = np.max(np.abs(track)) or 1.0
    track = track / max(peak, 1.0)
    sf.write(out, np.stack([track, track], 1).astype(np.float32), SR)
    return out
