---
name: paper-tutorial
description: Turn a paper into an interactive exercise page where the reader stands where the authors stood and guesses the next question, the experiment and the metrics before each reveal. Use when asked for a tutorial, a guess-the-experiment page, an exercise, or a way to practise designing experiments from a paper. For a page that simply explains the paper, use paper-page.
---

# Guess the next experiment

An exercise, not an explainer. The reader designs the next experiment, commits to it, and only then sees what the authors did. It trains experiment design, not recall of a paper, so matching the authors is never the goal and is never scored.

It uses the same folders, voice and tools as the paper-page skill. Read that skill's `SKILL.md` first; this file covers what is different.

**Don't spoil it.** When you talk to the reader about the page, before or after building it, don't mention the paper's experiments, results or round names. That includes your final report.

## 1. Choose the rounds

Read the whole paper and write `story/analysis.md` as paper-story's `writing-guide.md` describes. Then pick 5 to 7 points where a good researcher could truly go more than one way.

- Skip points where the only sensible move is obvious, or where the experiment needs a trick nobody could guess. Give such a trick away in "where we stand" instead.
- At least one round should have a result that surprises most people, and at least one should call for a control or an attempt to break the claim.
- Keep the paper's logical order. If the authors probably worked in a different order, say "in the paper's order"; never invent what they were thinking.
- If the reader already knows the headline, start past it. Later papers that follow up on this one can supply rounds; name them when they're revealed.

## 2. One round

1. **Where we stand.** 2 to 4 short steps: the setup, the results so far, and what was actually measured. Only what the authors knew then. Don't state the open question, or hint that something is in doubt: finding it is the reader's first job.
2. **Three guesses,** each a text box, locked one at a time, in this order:
   - **The question.** What would you ask next? Then the paper's question appears beside theirs, and they choose which one to design for.
   - **The experiment.** What changes, what stays fixed, what is the control? Then the paper's setup appears, without its metric.
   - **The metrics.** What number or plot, what do you expect, and what would prove you wrong? Then the paper's metric appears, with the result still hidden.

   Free text, never multiple choice: inventing is the skill. Two hints per guess, opened one at a time; they never give the answer. Skipping is always allowed, without scolding.
3. **What came out.** If the metric is unusual, first explain what it measures and why a simpler one would fail. The reader may revise their prediction. Then show the result, from the paper's own numbers or a rerun, and what it did and didn't settle.
4. **Compare.** Their words beside the paper's, then 3 or 4 checks about their own design: does it separate the explanations? What would a null result have told you? Could the metric look good while the claim is false? Then 2 or 3 other good moves, with what each would show and what it would cost.
5. **Run it small** (`small`): a version the reader could run themselves, with the model, data, steps, metric, rough cost, and what would carry over to the real setting. Include it when the paper's own experiments need large models or pretraining. Mark costs as estimates.

The page ends with the questions the paper leaves open, one last move with no reveal, and all rounds side by side. A button copies everything as Markdown.

## 3. Build it

Copy `template.html` from this folder to `papers/<paper>-guess/page/index.html`. Replace the header text and everything between the `CONTENT` comment and `FROM CONTENT TO STEPS`: `PAPER`, the figure functions, `SETUP`, `ROUNDS` and `ENDING`. The demo is an invented plant study. The comments list every field. The engine handles the locks, storage, comparison and export.

Spoilers get in through small things:
- Titles, source lines, hints, the page description and figure labels are all visible before a reveal.
- An example picture can draw the answer. Make invented examples deliberately uneven, not tidy.
- A guess step reuses the figure of the step before it, so that figure must be safe too.
- A live control can give away the metric as well as the result.

**Optional lab:** a small experiment that trains in the browser. Use the `Lab` stub in the template, and unlock each control only after its round's experiment and metrics are settled. Say what the toy can't show.

Maths cards work as in paper-page. Narration covers where we stand, the reveals and the results, about 10 minutes in all. The guessing is silent.

## 4. Voice and checks

The same commands as paper-page, from the repo root:

    python3 .claude/skills/paper-page/page.py script papers/<paper>-guess/page
    python3 .claude/skills/paper-page/page.py voice  papers/<paper>-guess/page
    python3 .claude/skills/paper-page/page.py check  papers/<paper>-guess/page sheet.png
    python3 .claude/skills/paper-page/page.py shot   papers/<paper>-guess/page '#step=20&open' step.png 1900

On these pages, `check` also walks through as a reader who skips every guess: it reports a lock that doesn't hold, and any round name, question, experiment, metric or result whose exact text shows too early. It only finds exact text. Read every step before each lock yourself, asking "could this tip someone off?", and look at the figures the same way. `&open` ignores the locks, for checking only.

## 5. Finish

Write `page/NOTES.md` as in paper-page. Mark which figures are reruns, and where a rerun differs from the paper.

Give the reader the address, the number of rounds and the length, and nothing about the content. What they type stays in their browser until they copy it. When they paste their guesses back, critique the design: is the question sharp, does the experiment separate the explanations, what is the control, what would a null result mean, could the metric mislead? Don't grade how closely it matches the paper.
