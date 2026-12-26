"""Check a rendered video without being able to watch or hear it.

usage: python -m video_kit.check <video dir> [--draft] [--step 2.5] [--no-voice]
Writes contact sheets to <video dir>/build/check/ and prints:
  - voice vs caption offset at the start of each scene
  - sentences a speech recogniser hears differently from the script
"""
import argparse, difflib, json, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np

SR = 16000


def sheets(video, out, dur, step):
    for f in out.glob("sheet*.png"):
        f.unlink()
    per = 20  # 4 x 5 frames a sheet: large enough to read labels

    def one(i):
        f = out / f"sheet{i:02}.png"
        t = i * per * step
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", str(t), "-t", str(per * step), "-i", str(video),
                        "-vf", f"fps=1/{step},scale=480:-1,tile=4x5:padding=4:color=gray", "-frames:v", "1", str(f)],
                       check=True, stdin=subprocess.DEVNULL)
        return f"  {f}  from {int(t // 60)}:{t % 60:04.1f}"
    n = int(np.ceil(dur / (per * step)))
    with ThreadPoolExecutor(4) as ex:
        print(f"contact sheets, one frame every {step}s, left to right:", *ex.map(one, range(n)), sep="\n")


def sync(video, man):
    x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", str(video), "-map", "0:a", "-ac", "1", "-ar",
                      str(SR), "-f", "f32le", "-"], capture_output=True, stdin=subprocess.DEVNULL).stdout, np.float32)
    stamps = re.findall(r"(\S+) -->", video.with_suffix(".srt").read_text())
    starts = [sum(float(a) * b for a, b in zip(re.split("[:,]", m), (3600, 60, 1, .001))) for m in stamps]
    n, seen, bad = 0, set(), 0
    for b in man.values():
        if b["scene"] not in seen:
            seen.add(b["scene"])
            t = starts[n]
            on = np.flatnonzero(abs(x[int(max(0, t - .4) * SR):int((t + 1) * SR)]) > .02)
            off = on[0] / SR - min(.4, t) if len(on) else None
            if off is None or abs(off) > .25:
                bad += 1
                print(f"SYNC {b['scene']}: caption at {t:.2f}s, voice {'missing' if off is None else f'{off:+.2f}s'}")
        n += len(b["cues"])
    print(f"sync: {len(seen) - bad}/{len(seen)} scenes within 0.25s")


ASR = r"""
import json, sys, soundfile as sf
from concurrent.futures import ThreadPoolExecutor
from scipy.signal import resample_poly
from faster_whisper import WhisperModel
a = sys.argv[1]; ids = json.load(open(a + "/manifest.json"))
w = WhisperModel("base.en", compute_type="int8", num_workers=3, cpu_threads=3)
def f(b):
    x, _ = sf.read(f"{a}/{b}.wav", dtype="float32")
    return b, " ".join(s.text.strip() for s in w.transcribe(resample_poly(x, 1, 3).astype("float32"), beam_size=1)[0])
print("JSON" + json.dumps(dict(ThreadPoolExecutor(3).map(f, ids))))
"""


def voice(audio, man):
    # separate environment: the recogniser's wheels lag behind the project's Python
    r = subprocess.run(["uv", "run", "--no-project", "--python", "3.12", "--with", "faster-whisper,soundfile,scipy",
                        "python", "-W", "ignore", "-c", ASR, str(audio)], capture_output=True, text=True,
                       stdin=subprocess.DEVNULL)
    hit = [l for l in r.stdout.splitlines() if l.startswith("JSON")]
    if not hit:
        sys.exit("VOICE CHECK FAILED\n" + r.stderr[-1500:])
    heard = json.loads(hit[0][4:])
    words = lambda s: re.findall(r"[a-z0-9']+", s.lower())
    print("heard differently (script -> heard); spelling variants and digits are fine, changed meaning is not:")
    for b, v in man.items():
        p, q = words(" ".join(v["chunks"])), words(heard[b])
        for op, i, j, k, l in difflib.SequenceMatcher(None, p, q, autojunk=False).get_opcodes():
            if op != "equal":
                print(f"  {b}: '{' '.join(p[i:j])}' -> '{' '.join(q[k:l])}'")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("vdir", type=Path)
    p.add_argument("--draft", action="store_true")
    p.add_argument("--step", type=float, default=2.5)
    p.add_argument("--no-voice", action="store_true")
    a = p.parse_args()
    v = a.vdir.resolve()
    video = v / ("draft.mp4" if a.draft else "video.mp4")
    out = v / "build/check"
    out.mkdir(parents=True, exist_ok=True)
    man = json.loads((v / "build/audio/manifest.json").read_text())
    dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
                                         "csv=p=0", str(video)]))
    sheets(video, out, dur, a.step)
    sync(video, man)
    if not a.no_voice:
        voice(v / "build/audio", man)


main()
