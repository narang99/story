"""Render a paper video: scenes in parallel, then join and mux captions.

usage: python -m video_kit.build <video dir> [--draft] [--only S1Hook,S2...] [--jobs 4]
Assumes narration exists (python -m video_kit.tts <video dir>).
"""
import argparse, json, os, re, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


def dur(f):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                          "-of", "csv=p=0", str(f)]))


def stamp(t):
    ms = round(t * 1000)
    return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("vdir", type=Path)
    p.add_argument("--draft", action="store_true")
    p.add_argument("--only", default="")
    p.add_argument("--jobs", type=int, default=4)
    a = p.parse_args()
    v = a.vdir.resolve()
    man = json.loads((v / "build/audio/manifest.json").read_text())
    scenes = list(dict.fromkeys(b["scene"] for b in man.values()))
    todo = [s for s in scenes if not a.only or s in a.only.split(",")]
    tag, res, fps = ("draft", "854,480", 15) if a.draft else ("final", "1920,1080", 60)
    media = v / "build" / tag
    env = {**os.environ, "DISTILL_VIDEO_DIR": str(v), "PYTHONPATH": str(Path(__file__).parents[1]),
           "PYTHONWARNINGS": "ignore"}

    def render(s):
        t = time.time()
        # one media dir per scene so parallel jobs never share partial files
        r = subprocess.run([sys.executable, "-m", "manim", "render", "-r", res, "--fps", str(fps),
                            "--disable_caching", "--progress_bar", "none", "-v", "WARNING",
                            "--media_dir", str(media / s), "-o", s, str(v / "scenes.py"), s],
                           env=env, capture_output=True, text=True, stdin=subprocess.DEVNULL)
        late = [l for l in r.stdout.splitlines() if l.startswith(("LATE", "OFFSCREEN"))]
        print(f"{s}: {'ok' if r.returncode == 0 else 'FAILED'} in {time.time() - t:.0f}s", *late, sep="\n  ", flush=True)
        if r.returncode:
            print((r.stdout + r.stderr)[-2500:])
        return r.returncode == 0

    with ThreadPoolExecutor(a.jobs) as ex:
        if not all(list(ex.map(render, todo))):
            sys.exit(1)

    clips = []
    for s in scenes:
        # manim nests by quality; ignore partial files
        c = [f for f in (media / s).glob(f"videos/**/{s}.mp4") if "partial" not in str(f)]
        if not c:
            sys.exit(f"{s} not rendered yet; skipping join")
        clips.append(max(c, key=lambda f: f.stat().st_mtime))

    # Per-video caption fixes: captions.json in the video folder maps spoken respelling -> written form.
    fixes = json.loads((v / "captions.json").read_text()) if (v / "captions.json").exists() else {}
    srt, off, n = [], 0.0, 0
    for s, c in zip(scenes, clips):
        t = off
        for b in (b for b in man.values() if b["scene"] == s):
            ends = b["cues"][1:] + [b["dur"]]
            for text, x, y in zip(b["chunks"], b["cues"], ends):
                n += 1
                text = text.replace("Ellie-seg", "EliSeg")
                text = re.sub(r"\bseg\b", "<SEG>", re.sub(r"\bLeesa\b", "LISA", text))
                text = text.replace("Seg Zero", "Seg-Zero").replace("Deep Seek Math", "DeepSeekMath").replace("Deep Seek", "DeepSeek")
                text = re.sub(r"\bKwen\b", "Qwen", text).replace("ablitteration", "abliteration")
                for said, written in fixes.items():
                    text = re.sub(rf"\b{re.escape(said)}\b", written, text)
                srt.append(f"{n}\n{stamp(t + x)} --> {stamp(t + y - 0.05)}\n{text}\n")
            t += b["dur"]
        off += dur(c)
    out = v / ("draft.mp4" if a.draft else "video.mp4")
    sub = out.with_suffix(".srt")
    sub.write_text("\n".join(srt))
    ins = sum([["-i", str(c)] for c in clips], [])
    k = len(clips)
    graph = "".join(f"[{i}:v][{i}:a]" for i in range(k)) + f"concat=n={k}:v=1:a=1[v][a0];[a0]loudnorm=I=-16:TP=-1.5[a]"
    subprocess.run(["ffmpeg", "-y", "-v", "error", *ins, "-i", str(sub), "-filter_complex", graph,
                    "-map", "[v]", "-map", "[a]", "-map", f"{k}:s", "-c:v", "libx264", "-crf", "17",
                    "-preset", "fast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                    "-c:s", "mov_text", "-movflags", "+faststart", str(out)], check=True, stdin=subprocess.DEVNULL)
    print(f"{out}  {dur(out):.1f}s")


main()
