"""Make one finance Short on this machine, with no server and no accounts.

Usage:
  python make_video.py spec.json out.mp4

Uses the free Kokoro voice (downloaded once to ~/.kokoro) and footage URLs given in the
spec ("footage_url" per scene). Prints the footage credits to paste into the description.
"""
import json, os, subprocess, sys, tempfile

os.environ.setdefault("TTS_ENGINE", "kokoro")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ.setdefault("FONT_DIR", os.path.join(HERE, "fonts"))

import render, services  # noqa: E402

MODEL_URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"


def ensure_voice_model():
    mdir = os.environ.setdefault("KOKORO_DIR", os.path.expanduser("~/.kokoro"))
    os.makedirs(mdir, exist_ok=True)
    for name in ("kokoro-v1.0.onnx", "voices-v1.0.bin"):
        path = os.path.join(mdir, name)
        if not os.path.exists(path):
            print("downloading", name)
            services.download(MODEL_URL + name, path)


def main(spec_path, out):
    spec = json.load(open(spec_path))
    workdir = tempfile.mkdtemp()
    for i, sc in enumerate(spec["scenes"]):
        if sc.get("footage_url"):
            sc["footage_path"] = services.download(sc["footage_url"], os.path.join(workdir, f"clip_{i:02d}.mp4"))
    if spec.get("voice_files"):  # ready-made voice lines (e.g. a studio voice), one per scene
        lines = [services.download(u, os.path.join(workdir, f"vo_{i:02d}.mp3"))
                 for i, u in enumerate(spec["voice_files"])]
        audio, durs = services.join_lines(lines, workdir)
    else:
        ensure_voice_model()
        audio, durs = services.synthesize([sc["say"] for sc in spec["scenes"]], workdir,
                                          spec.get("voice"), spec.get("speed", 1.05))
    render.render(spec, durs, audio, out, workdir)
    if spec.get("music", True):  # soft, copyright-free background music under the voice
        import music_bed
        bed = os.path.join(workdir, "bed.wav")
        music_bed.make_bed(sum(durs) + 0.5, bed)
        tmp = out[:-4] + ".music.mp4"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", out, "-i", bed, "-filter_complex",
                        f"[1:a]volume={spec.get('music_volume', 0.13)}[m];[0:a][m]amix=inputs=2:duration=first:normalize=0[a]",
                        "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", tmp], check=True)
        os.replace(tmp, out)
    print(json.dumps({"video": out, "seconds": round(sum(durs), 1),
                      "credits": spec.get("credits", [])}, indent=2))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
