"""Background music generated from scratch (no copyright).

style="calm"   : soft piano pad (tributes, serious topics)
style="upbeat" : light 100 BPM beat with chords (default for most videos)
"""
import numpy as np, soundfile as sf, sys


def make_bed(dur, out, sr=44100, style="calm"):
    if style == "upbeat":
        return make_upbeat(dur, out, sr)
    t = np.arange(int(sr*dur))/sr
    def note(f): return 440*2**((f-69)/12)
    chords = [[57,60,64],[53,57,60],[48,52,55],[55,59,62]]  # Am F C G
    step = 4.0
    mix = np.zeros_like(t)
    for k in range(int(dur/step)+1):
        ch = chords[k % 4]; t0 = k*step
        seg = (t >= t0) & (t < t0+step+2.5)
        tt = t[seg]-t0
        env = np.minimum(tt/1.2, 1) * np.exp(-tt/3.5)
        for n in ch + [ch[0]-12]:
            f = note(n)
            mix[seg] += env*(np.sin(2*np.pi*f*tt) + 0.3*np.sin(2*np.pi*2*f*tt) + 0.1*np.sin(2*np.pi*3*f*tt))
        # gentle piano-like pluck on the top note
        f = note(ch[-1]+12); pl = np.exp(-tt/1.0)*np.minimum(tt/0.01,1)
        mix[seg] += 0.6*pl*np.sin(2*np.pi*f*tt)
    # simple echo for space
    d = int(0.32*sr); wet = mix.copy()
    for g in (0.35, 0.18, 0.08):
        wet[d:] += g*mix[:-d]; d += int(0.32*sr)
    wet /= np.max(np.abs(wet))*1.05
    fade = int(2*sr); wet[:fade] *= np.linspace(0,1,fade); wet[-fade:] *= np.linspace(1,0,fade)
    sf.write(out, np.stack([wet, wet], 1).astype(np.float32), sr)


def make_upbeat(dur, out, sr=44100, bpm=100):
    n = int(sr * dur)
    t = np.arange(n) / sr
    beat = 60 / bpm
    mix = np.zeros(n)
    rng = np.random.default_rng(11)

    def add(sig, at, gain=1.0):
        i = int(at * sr)
        j = min(n, i + len(sig))
        if i < n:
            mix[i:j] += gain * sig[: j - i]

    kl = int(0.35 * sr); kt = np.arange(kl) / sr
    kick = np.sin(2 * np.pi * (50 * kt + 60 * (1 - np.exp(-kt * 30)) / 30)) * np.exp(-kt * 9)
    hl = int(0.05 * sr)
    hat = rng.standard_normal(hl) * np.exp(-np.arange(hl) / sr * 90)
    hat = np.diff(hat, prepend=0)
    cl = int(0.12 * sr); ct = np.arange(cl) / sr
    clap = rng.standard_normal(cl) * np.exp(-ct * 30)
    def note(m): return 440 * 2 ** ((m - 69) / 12)
    chords = [[57, 60, 64], [53, 57, 60], [48, 52, 55], [55, 59, 62]]
    k = 0
    while k * beat < dur:
        at = k * beat
        add(kick, at, 0.9)
        add(hat, at + beat / 2, 0.25)
        if k % 2 == 1:
            add(clap, at, 0.25)
        if k % 4 == 0:  # one chord per bar, short stabs on beats
            ch = chords[(k // 4) % 4]
            for b in range(4):
                sl = int(beat * 0.9 * sr); st = np.arange(sl) / sr
                env = np.minimum(st / 0.01, 1) * np.exp(-st * 4)
                stab = sum(np.sin(2 * np.pi * note(m) * st) + 0.25 * np.sin(4 * np.pi * note(m) * st) for m in ch)
                add(stab * env, at + b * beat, 0.18)
            bl = int(beat * 4 * sr); bt = np.arange(bl) / sr
            add(np.sin(2 * np.pi * note(ch[0] - 24) * bt) * np.exp(-bt * 0.6), at, 0.5)
        k += 1
    mix /= np.max(np.abs(mix)) * 1.05
    fade = int(1.5 * sr)
    mix[:fade] *= np.linspace(0, 1, fade)
    mix[-fade:] *= np.linspace(1, 0, fade)
    sf.write(out, np.stack([mix, mix], 1).astype(np.float32), sr)


if __name__ == "__main__":
    make_bed(float(sys.argv[1]), sys.argv[2])
