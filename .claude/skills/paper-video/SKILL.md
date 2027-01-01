---
name: paper-video
description: Turn a paper and its finished story into a narrated, 3Blue1Brown-style animated video using Manim and this repo's video_kit. Use when asked to make, revise or re-render a paper's video. Needs papers/<paper>/story/story.md; if it's missing, run the paper-story skill first.
---

# Paper video

Input: `papers/<paper>/story/story.md` (the words and the arc), `analysis.md` beside it, and the paper in `papers/<paper>/source/`.
Output: `papers/<paper>/video/`, holding `script.py`, `scenes.py`, `assets/`, `NOTES.md`, `video.mp4` and `video.srt`.

The story decides **what** is said. You decide **how it looks**. If the story is unclear, contradicts the paper or can't be shown, ask the storyteller (see the paper-story skill, "Asking the storyteller") instead of guessing or quietly rewriting it. Respelling or trimming a line so it speaks better is yours to do. New or rewritten lines go to the storyteller first, before you animate them.

Work through to the finished 1080p video without stopping for approval between steps; the user has said they generally don't need to be asked to continue. Report problems and assumptions at the end.

Worked example: `papers/lisa/video/`. Read its `scenes.py` before writing your own, and `.claude/skills/paper-story/heuristics.md` for lessons from earlier videos. Copy its techniques, not its layouts.

## 1. Collect real material

Use the paper's own results wherever it has them; a real output beats a mock-up.

- Get images from the figures in the LaTeX source: `pdfimages -list` to see them, `pdfimages -png` to extract. Look at a contact sheet of everything before choosing.
- Before/after pairs hold more than they show. Subtracting a clean photo from its overlay recovers the actual mask (`papers/lisa/video/make_assets.py`). Copies are sometimes cropped differently, so align them first.
- Credit each image to the right method. If two panels look alike, match them against the rendered figure rather than guess.
- Read numbers from the tables, never off a chart.
- Keep the extraction script in the video folder, so assets can be rebuilt.
- Avoid pictures of identifiable people when another example does the job.

If the paper has nothing usable, draw it and mark it "schematic" on screen.

## 2. Write `script.py` first

Copy the narration into `SCENES = {SceneClass: {beat_id: text}}`, with ` | ` between sentences. Beat ids are unique across the film. Respell for the voice only here ("Leesa", "seg"), and undo the respelling for captions: `build.py` does this for LISA's two words, so extend that spot for new ones.

    uv run python -m video_kit.tts papers/<paper>/video

Keep the voice in `video_kit/tts.py` as it is (Kokoro `af_heart`, speed 0.97). The user has settled on it for now; don't change it or offer alternatives.

This gives the length of every beat and the start of every sentence. Animate to those times; never stretch the voice to fit a picture.

**Write for the voice.** The user's notes from listening to the refusal-neurons video:
- **Full sentences only.** Kokoro sounds natural on whole sentences and wrong on one- or two-word lines: "Where?", "Subtract it.", "Repeat.", "Test it." A question needs to be a full sentence to sound like a question: "Where does the no come from?", not "Where?".
- **Don't end on a clipped fragment** like "…, rank 2." Finish the thought in a normal sentence.
- **Don't read numbers the picture shows.** If vectors add on screen, the voice says what is happening ("each neuron adds its column, and together they make the output"), not the coordinates. Say a number only when it is the result.
- **Let the animation explain the mechanics.** Say "we project out the direction of this arrow" and show it, rather than describing shadows and components in words.
- **No silent thinking pauses.** Dead air with a still picture feels broken. If the viewer needs a moment, keep something calm moving (a short "thinking" animation, or the next picture slowly assembling).

## 3. Animate

Build on `video_kit/kit.py` (`from video_kit.kit import *`): `PaperScene`, `beat`, `T`, `para`, `tex`, `photo`, `mask_over`, `vec`, `chip`, `module`, `link`. If something new would help the next paper too, add it to the kit.

- **One color per idea, for the whole film.** Decide the mapping before the first scene and write it at the top of `scenes.py`. The paper's key idea gets `KEY`, and keeps it through every form it takes: in LISA the token, its vector and the mask are all yellow, so the color says they are the same thing. Never use `KEY` as decoration. `BAD` is only for failure.
- **Land on the word.** Use `beat.at(i, dt)` so a thing appears as it's named, not before.
- **Move, don't replace.** When A becomes B, transform A into B. When something is taken from a picture, it leaves from its place in the picture.
- **Keep things where they were.** The same object holds its position and look from scene to scene.
- **One focus at a time.** Dim what isn't being talked about.
- **Little text.** Labels, not sentences. The voice already says the sentence.
- **No dead air.** If the picture would sit still for more than about 5 seconds, something in the narration isn't being shown.
- **Compute what you can.** If a picture shows scoring or distance, calculate it from the points on screen, so it's consistent with itself.
- **Link outside papers.** When a borrowed method is named, show its paper on screen with `cite()`, and list the links in `NOTES.md`.
- **Say when it's simplified**, on screen and in the voice.
- Equations come after the picture that explains them.

## 4. Draft, check, fix

    uv run python -m video_kit.build papers/<paper>/video --draft     # about 30 s
    uv run python -m video_kit.check papers/<paper>/video --draft

You can't watch or hear the result, so these checks stand in for it. Fix what they find and repeat until clean:

1. **Build output:** `LATE` means an animation is behind the voice; `OFFSCREEN` means text is leaving the frame.
2. **Every contact sheet:** open all of them, not a sample. Look for overlaps, wrapped or clipped text, lines crossing labels, near-empty or frozen stretches, colors breaking the mapping, and anything shown before it's explained.
3. **What the recogniser heard:** ignore spelling and digits; fix anything that changes the meaning by rewording or respelling the line.
4. **Claims:** compare every number, label and on-screen sentence with the paper. Captions overclaim easily: check that each result is shown with the model and setting it came from.

After a change to one scene, `--only SceneName` renders just that scene. Rebuild the sheets after every round of fixes.

## 5. Finish

    uv run python -m video_kit.build papers/<paper>/video             # 1080p60; run in the background
    uv run python -m video_kit.check papers/<paper>/video

Check the final file too, not only the draft. Write `NOTES.md`: the thesis, a table of each claim and where it is in the paper, what was simplified or invented, and what is real.

Then tell the user where the video is, how long it is, what is real and what is illustrative, and that you couldn't judge the pacing yourself. Ask where they got bored or lost. If they tell you what they already know or want explained, add it to `memory/reader.md` (optional, personal to the reader). If they give feedback that could apply beyond this paper, add it to `.claude/skills/paper-story/heuristics.md` as a situation and what to do, in their words where possible.

## Setup, if something is missing

    brew install ffmpeg cairo pango pkgconf
    uv sync
    mkdir -p ~/.cache/distill-tts && cd ~/.cache/distill-tts
    curl -fLO https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx
    curl -fLO https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin

LaTeX isn't needed: `tex()` draws math with matplotlib's Computer Modern, which covers common math but not every package.
