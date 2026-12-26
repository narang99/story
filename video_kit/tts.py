"""Local narration with Kokoro. Synthesises sentence by sentence so we know cue times.

usage: python -m video_kit.tts <video dir>   -> <video dir>/build/audio/{*.wav,manifest.json}
"""
import hashlib, importlib.util, json, re, sys
from pathlib import Path
import numpy as np
import soundfile as sf

MODEL = Path.home() / ".cache/distill-tts"
VOICE, SPEED, GAP, TAIL, SR = "af_heart", 0.97, 0.28, 0.45, 48000


def load_script(vdir):
    spec = importlib.util.spec_from_file_location("script", Path(vdir) / "script.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m.SCENES


def trim(x, sr, thr=0.004):
    idx = np.flatnonzero(np.abs(x) > thr)
    if not len(idx):
        return x
    pad = int(0.03 * sr)
    return x[max(0, idx[0] - pad): idx[-1] + pad]


def main(vdir):
    from kokoro_onnx import Kokoro
    from scipy.signal import resample_poly
    out = Path(vdir) / "build/audio"
    (out / "cache").mkdir(parents=True, exist_ok=True)
    k, manifest = None, {}
    for scene, beats in load_script(vdir).items():
        for bid, text in beats.items():
            parts, cues, chunks, t = [], [], [s.strip() for s in text.split("|")], 0.0
            # "Point to them. [1.5]" adds 1.5 s of silence after the sentence
            holds = [float(m[1]) if (m := re.search(r"\[([\d.]+)\]$", s)) else 0 for s in chunks]
            chunks = [re.sub(r"\s*\[[\d.]+\]$", "", s) for s in chunks]
            for s, hold in zip(chunks, holds):
                key = hashlib.sha1(f"{VOICE}{SPEED}{s}".encode()).hexdigest()[:16]
                f = out / f"cache/{key}.wav"
                if not f.exists():
                    k = k or Kokoro(str(MODEL / "kokoro-v1.0.onnx"), str(MODEL / "voices-v1.0.bin"))
                    x, sr = k.create(s, voice=VOICE, speed=SPEED, lang="en-us")
                    sf.write(f, resample_poly(trim(x, sr), SR // sr, 1), SR)
                x, _ = sf.read(f)
                cues.append(round(t, 3))
                parts += [x, np.zeros(int((GAP + hold) * SR))]
                t += len(x) / SR + GAP + hold
            parts.append(np.zeros(int((TAIL - GAP) * SR)))
            y = np.concatenate(parts)
            sf.write(out / f"{bid}.wav", y, SR)
            manifest[bid] = dict(scene=scene, dur=len(y) / SR, cues=cues, chunks=chunks)
    (out / "manifest.json").write_text(json.dumps(manifest, indent=1))
    print(f"narration: {sum(b['dur'] for b in manifest.values()):.1f}s, {len(manifest)} beats")
    for b, v in manifest.items():
        print(f"  {b:8s} {v['dur']:5.1f}s  cues {v['cues']}")


if __name__ == "__main__":
    main(sys.argv[1])
