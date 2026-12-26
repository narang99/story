# Heuristics from feedback

What we learned from specific videos, one entry per situation. These are judgement calls, not laws: match the situation first, and say so if an entry doesn't fit the paper. The storyteller reads this before writing; the builder reads it before animating.

To add one: keep the user's words, name the situation, say what to do, and point at the example. If a new case contradicts an old entry, narrow the old one instead of deleting it.

## Intuition is clear, but the machine stays a black box
- **Situation:** the story explains *why* the idea works, and names its parts, but outputs (the thinking, the dots) appear from a labelled box with nothing inside.
- **Feedback:** "went too much into showing the intuition fully, but didn't make it concrete"; "never really showed the architecture of where the thinking comes from".
- **Do:** after the intuition, follow one real input all the way through: what goes in, what form it takes inside, what comes out, and what the next part does with it. Show the literal thing at least once: the real prompt, the real output text, the real numbers and thresholds, the real model names. Say which part is trained and what training changes.
- **Test:** for everything that appears on screen as an output, can the viewer say which part produced it, and from what?
- **Don't overcorrect:** one concrete pass is enough, and the intuition still comes first.
- **Seen in:** Seg-Zero, version 1 (missing) and version 2 (scene "Inside the model"). LISA scenes 4 to 6 did this well: patches and words become vectors, go through layers, and give the next word.

## The paper leans on a method from another paper
- **Situation:** the story needs something the paper borrowed (GRPO, SAM 2), and it's either skipped without a name or explained at full length.
- **Feedback:** "it should simply say that we do RL with GRPO, with a short explainer ... but should basically ask the reader to check out GRPO."
- **Do:** name it, explain only what this story needs in two or three sentences, and link to its paper on screen and in the notes. Spend the time on what this paper adds.
- **Seen in:** Seg-Zero version 2, scene "Five simple checks".

## Two steps are named, but not the link between them
- **Situation:** A happens, then B happens, and the viewer can't say how A causes B.
- **Feedback:** "talks about putting 2 dots, then segmentation, but never says how."
- **Do:** for each arrow in the pipeline, say what crosses it and what the receiver does with it. If training targets are involved, say where they come from.
- **Seen in:** Seg-Zero version 1, dots to mask.

## A plain word stands in for a standard term
- **Situation:** the narration swaps a term of art for a friendly word (SFT became "copying", RL became "grading"), so someone who knows the field can't map the story to the paper.
- **Feedback:** "is copying SFT?" ... "aaah that is why."
- **Do:** say the real term once, where the idea first appears, and use it on charts and labels. The plain word can explain the term; it can't replace it.
- **Seen in:** Seg-Zero versions 1 and 2; fixed in version 3.

## The reader already knows a method the paper uses
- **Situation:** the paper uses a well-known method, and the explainer walks through how it works.
- **Feedback:** "in a standard GRPO case, I would just like to see what the input and what the output is for the model"; tell me "unless something non-trivial is done here".
- **Do:** name it and show the data: what goes in, what comes out, and what it's trained or scored against. Then say what the authors changed, or that it's standard. Check the paper for changes before saying so.
- **If you don't know what the reader knows:** use the short stop described above for outside papers.
- **Seen in:** Seg-Zero version 2, about 25 seconds on standard GRPO. Version 3 showed input, output and reward instead, and the user said "this was good".

## Writing narration for the voice
- **Situation:** writing lines for TTS narration, aiming for curious, glad delivery like a good explainer channel.
- **Feedback:** keep "questions out loud, kept short", "a setup sentence before the payoff" and "punctuation as stage directions"; drop spoken reactions ("Huh.", "Okay, so…", "Wait —"): "dont copy grant too much… i dont want a copy of his habits too".
- **Do:** ask questions as short sentences of their own. Put one setup sentence and a pause before a result. Use ellipses, dashes and full stops to shape pitch. Don't add filler reactions or catchphrases borrowed from any presenter.
- **Seen in:** voice A/B test on the bad-data page, 2026-12-26.
