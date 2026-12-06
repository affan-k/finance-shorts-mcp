"""Soft ambient piano-pad bed, generated from scratch (no copyright)."""
import numpy as np, soundfile as sf, sys


def make_bed(dur, out, sr=44100):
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


if __name__ == "__main__":
    make_bed(float(sys.argv[1]), sys.argv[2])
