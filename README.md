# story

Making papers easier and more fun to read, with LLM agents. First test paper: LISA (arXiv 2308.00692).

    papers/<paper>/story/   analysis.md · story.md · the storyteller's ID and transcript
    papers/<paper>/page/    index.html · audio/ · NOTES.md
    papers/<paper>/video/   script.py (words) · scenes.py (animation) · NOTES.md (arc, sources) · video.mp4
    video_kit/              reusable: visual style, narration, sync, parallel rendering

    memory/reader.md        optional: what the current reader already knows, so references are explained at the right depth

Skills in `.claude/skills/`. Start with the story, then pick a format:

- `paper-story`: a storyteller subagent analyses the paper and writes the story, and stays available for questions.
- `paper-page`: a narrated step-through HTML page, with formula cards and self-check questions for papers with maths. The fast option.
- `paper-tutorial`: an exercise page where you guess the next question, experiment and metrics before seeing what the authors did.
- `paper-video`: a narrated, animated video.

Voice and check a page:

    python3 .claude/skills/paper-page/page.py script papers/<paper>/page
    python3 .claude/skills/paper-page/page.py voice  papers/<paper>/page
    python3 .claude/skills/paper-page/page.py check  papers/<paper>/page sheet.png

Build a video:

    uv run python -m video_kit.tts   papers/lisa/video            # narration, cached per sentence
    uv run python -m video_kit.build papers/lisa/video --draft    # quick 480p check
    uv run python -m video_kit.build papers/lisa/video            # 1080p60
    uv run python -m video_kit.check papers/lisa/video            # contact sheets, sync, what the voice sounds like to a recogniser

Needs `brew install ffmpeg cairo pango pkgconf`, and the Kokoro voice files (`kokoro-v1.0.onnx`,
`voices-v1.0.bin`, from the kokoro-onnx GitHub releases) in `~/.cache/distill-tts/`.
The animation cues on sentences: `beat.at(i)` waits for sentence i, and the build prints `LATE` if
an animation falls behind the voice.
