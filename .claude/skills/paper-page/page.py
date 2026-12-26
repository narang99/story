"""Tools for narrated pages (paper-page and paper-tutorial). Standard library only; run with python3 from anywhere.

  page.py check  <page dir> [sheet.png]         walk every step in headless Chrome; report problems; save a contact sheet
  page.py shot   <page dir> '#step=N' <out.png> [height]   one step as the reader sees it ('#step=N&open' in a tutorial page)
  page.py script <page dir>                     write script.py from the page's own lines, so voice and screen can't drift apart
  page.py voice  <page dir>                     script.py -> audio/<key>.mp3 (needs uv, ffmpeg and the Kokoro voice files)

respell.json in the page folder, e.g. {"SFT": "S F T", "42%": "forty two percent"}, changes what the voice says, not the screen.
"""
import functools, http.server, json, os, re, shutil, subprocess, sys, tempfile, threading, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
CHROMES = [os.environ.get("CHROME"), "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
           "google-chrome", "chromium", "chromium-browser"]


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def chrome(page, frag, *args, size=(1280, 1000), png=None):
    exe = next((shutil.which(c) for c in CHROMES if c and shutil.which(c)), None)
    if not exe:
        sys.exit("Chrome not found: set CHROME to its path")
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(page)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    prof = tempfile.mkdtemp()
    cmd = [exe, "--headless=new", "--disable-gpu", "--no-first-run", f"--user-data-dir={prof}", "--hide-scrollbars",
           "--virtual-time-budget=20000", f"--window-size={size[0]},{size[1]}", *args,
           *([f"--screenshot={png}"] if png else []),
           f"http://127.0.0.1:{srv.server_port}/index.html{frag}"]
    if png:
        png.unlink(missing_ok=True)
    with tempfile.TemporaryFile() as out:
        p = subprocess.Popen(cmd, stdout=out, stderr=subprocess.DEVNULL)
        last, text = None, ""
        for _ in range(180):  # Chrome often finishes its work but doesn't exit, so stop once the output is complete
            time.sleep(0.5)
            out.seek(0)
            text = out.read().decode("utf-8", "replace")
            size_now = png.stat().st_size if png and png.exists() else 0
            if p.poll() is not None or (size_now and size_now == last) or text.rstrip().endswith("</html>"):
                break
            last = size_now
        if p.poll() is None:
            p.terminate()
            try:
                p.wait(5)
            except subprocess.TimeoutExpired:
                p.kill()
                p.wait()
    srv.shutdown()
    shutil.rmtree(prof, ignore_errors=True)
    return text


def report(page):
    m = re.search(r'id="report">(.*?)</script>', chrome(page, "#check", "--dump-dom"), re.S)
    if not m:
        sys.exit("The check did not finish: the page's script has an error. Open the page and read the browser console.")
    return json.loads(m[1])


def check(page, png=None):
    r = report(page)
    silent = [l["key"] for l in r["lines"] if l.get("silent")]
    keys = [l["key"] for l in r["lines"]]
    twice = sorted({k for k in keys if keys.count(k) > 1})
    words = sum(len(re.sub(r"\[[\d.]+\]", "", l["line"]).split()) for l in r["lines"])
    print(f"{r['steps']} steps, {len(keys)} narrated, {words} words (about {words / 145:.1f} min)")
    if silent:
        print("no mp3 yet:", " ".join(silent))
    for b in r["bad"] + [f"audio key used twice: {k}" for k in twice]:
        print("PROBLEM", b)
    if png:
        png = Path(png).resolve()
        rows = -(-r["steps"] // 4)
        chrome(page, "#check", size=(1600, rows * 288 + 20), png=png)
        print("contact sheet:", png if png.exists() else "FAILED")
    print("problems:", len(r["bad"]) + len(twice))
    return 1 if r["bad"] or twice or silent else 0


def script(page):
    f = page / "respell.json"
    say = json.loads(f.read_text()) if f.exists() else {}
    pat = re.compile("|".join(rf"(?<![\w.,]){re.escape(k)}(?![\w%]|[.,]\d)" for k in sorted(say, key=len, reverse=True))) if say else None
    scenes, digits = {}, []
    for l in report(page)["lines"]:
        text = re.sub(r"\s*(\[[\d.]+\])\s+", r" \1 | ", l["line"])  # a pause ends its sentence
        chunks = []
        for c in text.split(" | "):
            chunks += re.split(r"(?<=[.?!]) (?=[A-Z0-9\"'])", c)
        spoken = []
        for c in chunks:
            body, hold = re.fullmatch(r"(.*?)(\s*\[[\d.]+\])?", c, re.S).groups()
            if pat:
                body = pat.sub(lambda m: say[m[0]], body)
            if re.search(r"\d", body):
                digits.append(f"{l['key']}: {body}")
            spoken.append(body[:1].upper() + body[1:] + (hold or ""))
        scenes.setdefault(l["scene"], {})[l["key"]] = " | ".join(spoken)
    out = '"""Narration. Generated by page.py from index.html and respell.json: edit those, not this file."""\n\nSCENES = {\n'
    for s, beats in scenes.items():
        out += f"    {s!r}: {{\n" + "".join(f"        {k!r}: {t!r},\n" for k, t in beats.items()) + "    },\n"
    (page / "script.py").write_text(out + "}\n")
    print("wrote", page / "script.py")
    for d in digits:
        print("digits left for the voice to guess at:", d)


def voice(page):
    deps = [x for d in ("kokoro-onnx", "soundfile", "scipy", "numpy") for x in ("--with", d)]
    subprocess.run(["uv", "run", *deps, "python", "-m", "video_kit.tts", str(page)], cwd=ROOT, check=True)
    (page / "audio").mkdir(exist_ok=True)
    keys = json.loads((page / "build/audio/manifest.json").read_text())
    for k in keys:
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(page / f"build/audio/{k}.wav"),
                        "-ac", "1", "-b:a", "64k", str(page / f"audio/{k}.mp3")], check=True)
    print(len(keys), "mp3 files in", page / "audio")


if __name__ == "__main__":
    if len(sys.argv) < 3 or sys.argv[1] not in ("check", "shot", "script", "voice"):
        sys.exit(__doc__)
    cmd, page, rest = sys.argv[1], Path(sys.argv[2]).resolve(), sys.argv[3:]
    if cmd == "shot":
        out = Path(rest[1]).resolve()
        chrome(page, rest[0], png=out, size=(1280, int(rest[2]) if len(rest) > 2 else 1000))
        print(out if out.exists() else "FAILED")
    elif cmd == "check":
        sys.exit(check(page, *rest[:1]))
    else:
        {"script": script, "voice": voice}[cmd](page)
