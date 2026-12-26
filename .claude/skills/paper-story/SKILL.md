---
name: paper-story
description: Analyse a research paper deeply and write its story (thesis, arc, narration, sources) using a dedicated storyteller subagent that stays available for questions. Use when asked to explain, distill or tell the story of a paper, or before making a video or interactive page about one. Also use when anything about an existing story in papers/*/story/ is unclear, to ask its storyteller.
---

# Paper story

A subagent, the **storyteller**, reads the whole paper and writes the story. You, the main session, launch it, keep hold of it, and go back to it with questions. It holds the deep reading, so you don't need to load the paper into your own context.

    papers/<paper>/source/   the PDF, and the LaTeX source in source/tex/ if there is one
    papers/<paper>/story/    analysis.md · story.md · storyteller.json · storyteller.jsonl

## 1. Get the paper

For arXiv, fetch both `https://arxiv.org/pdf/<id>` and `https://arxiv.org/e-print/<id>`; unpack the source into its own folder. Use a short lowercase name for `<paper>`. If the user gave a title only, confirm that the title on the PDF matches.

If `story/` already has a story, don't start again: go to "Asking the storyteller", unless the user wants a new one.

## 2. Launch the storyteller

Use the Agent tool with `subagent_type: general-purpose`. Don't use a skill with `context: fork`: continuing one afterwards isn't documented. Prompt:

> You are the storyteller for the paper "<title>". Read `<repo>/.claude/skills/paper-story/writing-guide.md` first and follow it.
> Paper: `<absolute paths to the PDF and tex folder>`. Output folder: `<absolute path>/papers/<paper>/story/`.
> Audience and length: <what the user said, or "the guide's default, 4 to 5 minutes">.
> What the user cares about: <their words, or "nothing specific">.
> What the reader already knows: <the relevant rows of `<repo>/memory/reader.md`, or "nothing recorded, use the guide's default audience">. <If a row links to a topic note, give its path too.>
> The story will become: <a narrated video / an interactive page / both>.
> Write only in the output folder. After you finish I will come back with questions, so expect to be resumed.

`memory/reader.md` is optional: it records what this reader knows, so that you can choose which references to explain. If it doesn't exist, carry on with the default audience. When the user tells you what they know or want explained, add a row there (their words and the date). Lessons that would help any reader go in `heuristics.md` instead.

Don't suggest a thesis or an arc: you want its own reading. Example of the expected quality of arc: `papers/lisa/video/NOTES.md`; mention it only if that isn't the paper being written.

## 3. Keep it alive

As soon as the Agent call returns, before doing anything else, write `papers/<paper>/story/storyteller.json`:

```json
{"agent_id": "<agentId from the result>", "paper": "<title>", "session_id": "<$CLAUDE_CODE_SESSION_ID>", "started": "<date>", "status": "running"}
```

The ID is what brings it back, and your own memory of it can be lost when the conversation is compacted. When it finishes, set `status` to `done` and save a copy of its transcript:

```bash
f=$(find ~/.claude/projects -path '*subagents*' -name "agent-<agent_id>.jsonl" | head -1)
cp "$f" papers/<paper>/story/storyteller.jsonl
```

The copy matters because Claude Code deletes old transcripts (after 30 days by default). Refresh it after each round of questions. Never read the whole file into your context; search it.

## 4. Review, then carry on

Read `story.md`. Check that:

- the thesis is one plain sentence about an idea, not a topic;
- a scene of its own follows one real input through the actual parts to the output;
- standard terms are named (SFT, not only "copying"), and methods the reader knows aren't walked through;
- the obvious approach fails before the paper's move appears;
- nothing is used before it's explained;
- every claim has a source, and compared numbers share a setting;
- it sounds right read aloud.

Spot-check two or three of the numbers against the paper yourself. Send problems back to the storyteller instead of rewriting them.

Then post the thesis, the scenes in order with one line each, and the storyteller's doubts, and **carry straight on** to the next step in the same turn. Don't wait for a go-ahead: the user has said they generally don't need to be asked to continue. If they reply with changes while you're building, take them in then.

Stop and ask only when the answer would change what you make and you can't settle it yourself, for example if the paper's main claim doesn't hold up, or if the user asked to review the story first. If they didn't name a format, make the narrated video and say so.

## Asking the storyteller

Ask whenever you're unsure what the paper means, why a scene is there, whether a simplification is fair, or whether a picture would mislead. Don't guess, and don't reread the whole paper yourself.

1. Take `agent_id` from `storyteller.json` and send it a message with `SendMessage` (`to: "<agent_id>"`). Use the ID, not a name: names don't survive compaction. It wakes up with everything it read still in context, answers in the background, and you're notified.
2. Batch related questions. Say what you're trying to do and quote the line you're stuck on: "Scene 5 says 'line up with the arrow'. I plan to show a dot product. Is that fair to the real decoder?"
3. Send any narration you write or reword after the story is approved, before animating it. Ask for overclaims, for what is background rather than in the paper, and for exact replacement lines.
4. If the answer changes the story, have the storyteller edit `story.md`, so the file stays the single source of truth.

It can't talk to the user. If it needs a decision from them, it will say so in its reply; you ask and pass the answer back.

**In a new session** the ID may not work, because a subagent belongs to the session that started it. Try the message once. If it fails:

- If the user resumes the original session (`claude --resume <session_id>`), that brings the storyteller back in full.
- Otherwise launch a replacement with the prompt above, plus: "A previous storyteller wrote `analysis.md` and `story.md`. Read them and the paper, and search its transcript `storyteller.jsonl` for the reasoning behind specific choices. Don't rewrite the story; you're here to answer questions about it." Then put the new ID in `storyteller.json`.

Tell the user when you're working with a replacement: it has read the same material but didn't make the original decisions.

## Next

Continue straight away, in the same session, so the storyteller stays within reach:

- a narrated HTML page: the paper-page skill. Much faster to make, and the default when there are several papers;
- a rendered video: the paper-video skill.

For an exercise where the reader guesses each next experiment, use paper-tutorial instead. It plans its own rounds and needs only the analysis.
