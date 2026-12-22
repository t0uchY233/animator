# Design the lesson before drawing

Write `pedagogy_plan.md` in the project folder. Use a teaching skill in video mode if the host offers one, otherwise use this brief directly. Do not create a course.

- **Audience and decision.** What will this viewer do differently tomorrow? Give a measurable check. Start with a concrete tension. In the example, making the first machine twice as fast sounds good until you see the capacity of the next one.
- **Evidence.** Read the complete article or document. For a site inventory the navigation, sitemap if available, lists, paginated results and project pages. Deduplicate language variants. Map each distinct primary URL or page number to a supported claim, caveat and scene. Name gaps. Protect names, dates, units and exclusions. Do not pool unrelated customers' results. For an original topic verify factual claims and label hypothetical cases.
- **Through line.** Use one situation to carry the explanation. Define unfamiliar terms once in a small working glossary. Show a cause, a consequence and a decision. Ask one or two genuine prediction questions before revealing the answer; allow a drawing action for thought. End with a concrete check and source credit.

## Script and edit

Write `draft_storyboard.json` following the [sample](../assets/bottleneck/storyboard.json). Default to one titled board per idea and four beats in reading order. Give each beat a short uppercase `label`, a specific drawable `visual` and a speakable `narration`. Specify positions and any arrows in `layout`. The picture carries the comparison. The voice explains why it matters. Do not read labels like a list. A shorter requested video needs fewer ideas, not rushed speech.

Give a fresh editor the source, plan and draft. Ask them to identify unsupported implications, check the question precedes its answer, preserve every qualifier and read each line aloud in the intended language. If no independent editor is available, ask the user to review before paying for media. Preserve an author's existing recording verbatim; flag discrepancies rather than rewriting the transcript.

For Russian, use `humanizer-ru` and its narration linter if installed. Run the linter on `narration_final.txt` and resolve errors before synthesis. In all environments use short and medium sentences, concrete verbs, natural spoken numbers, abbreviations and names. Remove formulaic contrasts, long dashes, bureaucratic filler, promotional claims, profanity and substitutes. Prefer «Перед инженером скопились заявки. На них нужно двести часов, а у него есть шестьдесят» over «Осуществляется значительная нагрузка на технического специалиста». Keep the original quantities and context.

Save the edited `storyboard.json`. Run `animator prompts DIR` to parse the board and extract one line per beat into `narration_final.txt`. Compare the result to the evidence before requesting images or speech. If a line changes, repeat the relevant edit and regenerations. For synthesis defects listen for missing consonants, wrong stress, unnatural pauses, stutters and abbreviations. Rewrite ambiguous phrases rather than adding unspoken markup to captions. Do not infer pronunciation from the spelling.
