# Guess-the-next-experiment pages

An exercise, not an explainer. The reader stands where the authors stood, designs the next experiment, commits to it, and only then sees what the authors did. Purpose, in the reader's words: "a useful exercise for me to develop experiment ideas". So the skill being trained is designing experiments, not recalling a paper.

## One round (5 to 7 rounds per paper)
1. **Where we stand.** What has been shown so far, in 2 to 4 short steps: the setup, the results, and what was actually measured. Only what the authors knew at that point. Don't state the open question or say that something is in doubt: finding the question is the reader's first job.
2. **Your move, in three guesses.** Playback stops. The reader asked for exactly these three, in this order, each its own free text box and locked one at a time:
   - **The question.** What would you ask next?
   - **The experiment.** What would you run to answer it? What changes, what stays fixed, what is the control?
   - **The metrics.** What number or plot would you look at? What do you expect, and what value would prove you wrong?
   After the question is locked, show the question the paper asked beside theirs. They choose: design for the paper's question, or stay with their own. After the experiment is locked, show the paper's setup, but not its metric. After the metrics are locked, show the paper's metric, then the result (steps 3 and 4). So one missed question doesn't spoil the rest of the round.
   Free text comes first because inventing is the skill; no multiple choice. Optional hints open one at a time, for the current guess only, and never give the answer away. "Skip" is always allowed, without scolding.
3. **What they did.** The setup and the metric, revealed in stages as above, with the result still hidden. If a metric is unusual, explain what it measures and why a simpler one would fail. The reader may then revise their prediction (one short box, optional; keep the first guess visible).
4. **What came out.** The result, drawn from the paper's own numbers or a rerun, and what it did and did not settle.
5. **Compare.** The reader's own words beside the paper's experiment, then 3 or 4 self-check questions specific to this round, covering the question, the design and the metric: is your question sharper or broader than theirs? does your design separate the two explanations? what would a null result have told you? what is your control? could your metric look good while the claim is false? Then "Other good moves": 2 or 3 reasonable alternatives, each with what it would show that the authors' choice doesn't, and what it would cost. Say plainly that matching the authors is not the goal, and that a different design may be better. Never score the match.

Last scene: all rounds listed, guess beside experiment; a button that copies everything as Markdown, so the reader can paste it to Claude for critique; and the open questions the paper leaves, with one final "your move" that has no reveal.

## No spoilers
- Navigation, titles, page description, thesis and hint text must not give away later rounds. Upcoming chips read "Round 3", and get their real name only after the reveal.
- A step before the reveal must not mention the result, even in its source line. Next, the arrow keys and Play stop at a locked question until the reader locks in or skips.
- The order must be the paper's real logical order. If the paper's text presents a tidier order than the authors probably followed, say "in the paper's order"; never invent a history of what the authors thought.

## Choosing rounds
Pick points where a good researcher could truly go more than one way. Avoid rounds where the only sensible move is obvious, or where the experiment needs a trick nobody could guess; give the trick away in "where we stand" instead. At least one round should have a result that surprises most people, and at least one should ask for a control or an attempt to break the claim.

## Data and voice
Typed text stays in the browser (localStorage), and is only ever inserted with textContent. It must survive a reload. Provide "Clear my answers", with a confirmation.
Narration covers "where we stand", "what they did" and "what came out". The rest is silent reading and thinking.

## Lessons from the first page (toy-models-guess, 2026-12-26)
- A lab or live control can give away the metric, not just the result: unlock it only after the round's metrics are locked or skipped.
- The no-spoiler rule covers example pictures too: a tidy invented example can draw the answer (an even star gave away a packing shape). Make examples deliberately uneven.
- Working template: `papers/toy-models-guess/page/` (replace SETUP, ROUNDS, ENDING and the figures; reuse steps in its NOTES.md). `#step=N&open` ignores locks, for checking only.
