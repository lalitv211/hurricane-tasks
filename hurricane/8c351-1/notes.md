# Task 019 notes (nothing here is pasted)

Original task, not from Summit (user, 2026-12-18: "create new image task, but ignore summit tasks").
Third 019 session; the two earlier 019 folders produced no task.

## Design

Subdomain Mechanics. Ray-traced bench photo of a screw-driven syringe pump. Prompt gives the lead screw's pitch
(3.00 mm), pitch diameter, flank angle and friction, the barrel, needle, liquid and the gearmotor line, and asks
for the steady flow rate. It never gives the lead. The photo shows a two-start thread: one ridge followed across
the visible face of the screw (half a turn) moves by one crest spacing, so lead = 2 x pitch = 6.00 mm.

Stumping strategy: implicit data / prior override, same lever as task 018. "Pitch 3 mm" makes the problem feel
complete (lead = pitch), nothing sends the solver to the photo, and the cue only means something after a short
chain (half turn -> shift of one spacing -> two starts). Second layer: with the longer lead the pump is slower,
not faster, because load torque per unit speed goes up 2.88 times.

Key 1912.25 -> 1910 mm^3/s (Decimal). Trap 2337.36 -> 2340 (+22.2 %).

## Files

- image1.png: 2400 x 1500 RGB, md5 52a22f543e3569e16b3228b5d917de4d.
- image1_source.py: `/root/.venvs/chem/bin/python image1_source.py` (about 1 min). Renderer adapted from the
  second 019 attempt's ray tracer; new scene, never used on the platform. `--starts 1` renders the single-start
  version for comparison.
- verify.py: standard library. Key, power-balance check, bisection check, wrong routes.
- screened_prompt.md: the wording the local screen ran on. task.md's prompt adds only "Use $\pi = 3.14159265$."
- task.md (Part A agent instructions, Part B paste fields), task019_chrome.zip = image1.png + task.md.
- v1-log-average-analyser-solved-3of3/: first design of this session, rejected (below).

## Local blind screen (3 fresh Opus subagents, prompt + figure only, no tools, neutral brief)

Design 1, Johnson noise thermometry from a spectrum-analyser screen capture (Thermodynamics; trace table says
"Avg type Log", so readings sit 2.507 dB low; key 161 K, trap 77.4 K): 3 of 3 right in about a minute each.
Opus reads every label on an instrument screen and knows the log-averaging bias. Rejected.

Design 2, this task:
- D: 2340, WRONG (trap). "The thread is single-start, so lead equals pitch."
- F: 2340, WRONG (trap). Same assumption, listed first among its assumptions.
- E: 1910, RIGHT. "The text gives only the pitch, not the lead"; read the lean of the ridges as a shift of about
  one crest spacing from top to bottom of the screw, took Tr12x6(P3). Called it the one uncertain step.
2 of 3 wrong by the intended prior override, mechanics otherwise complete. The right run shows the photo can
be read without zooming. Weaker than 018 (0 of 3): platform models may look harder.

## Distractors (verify.py)

2340 single-start (2337.36); 1530 three-start (1528.22); 1250 four-start (1253.92); 3080 two-start without
thread friction (3082.59); 4230 single-start without thread friction (4232.35).
Two-start without the 1/cos 15 factor gives 1937.88, inside the 2 % band, so it is not a distractor.

## Risks

- Prompt Checker may flag that lead or number of starts is missing. Answer: pitch is the crest spacing by
  definition, the photograph shows the starts, and the reading is discrete (shift of 0.5, 1, 1.5 or 2 crest
  spacings for 1, 2, 3 or 4 starts). Do not add a sentence about lead or starts: it removes the trap.
- Reference [1] URL: McGraw-Hill page loads (HTTP 200) but the fetch could not read the title from it
  (script-rendered page). Check it in a browser before submitting. Reference [2] DOI checked: Batchelor, CUP.
- Plunger force 3.3 kN and 47 bar are high for a bench pump but consistent with a steel barrel; nothing in the
  prompt depends on it.
- Figure proportions are not the prompt's dimensions (barrel drawn 26 mm, bore given 30 mm). Prompt never says
  "to scale", and the solve reads only the thread.
- Level: power-screw mechanics plus Poiseuille flow plus a motor line. Lighter physics than 018.

## Screen hygiene

Solvers were started from this project, so they may have seen the memory index line (see the memory note on
local check hygiene). Its old wording pointed at a thin photo cue, which would push a solver toward reading the
photo. So 2 of 3 wrong is, if anything, on the cautious side; run E's right answer may have been helped.
Solvers were not asked what else was in their context.

## User's prompt rewrite (2026-12-18, before the platform run)

User rewrote the prompt in their own words; their sentences are kept. Changed only: KaTeX for all numbers, units
and symbols; en dashes and curly quotes out; title line "Bench pump" dropped; "carriageway" to "carriage";
"moves within a fixed bronze nut attached to" to "turns in a bronze nut fixed in" (the nut travels with the carriage);
"The thread is inclined at 15.0 deg" to "The thread flank is inclined" (without "flank" it reads as the helix angle,
which would hand over the lead and clash with the photo); "again in" to "measured in"; needle "diameter" to
"bore diameter"; "pressure variation" to "pressure drop"; last paragraph replaced by the platform precision sentence
word for word. Local screen (2 of 3 wrong) ran on the earlier wording; data, physics and trap are unchanged.

## QC

- Prompt Checker finding 1 (MAJOR, WORDING_AMBIGUITY, thread-start count unstated): disputed, prompt unchanged. Rebuttal text is in qc.md.
- Image Description Checker finding 1 (MAJOR, HALLUCINATED_DETAIL, "bench photograph"): accepted. Image is a render; "photograph" replaced by "image" in description, golden solution, Part A and qc.md. Prompt untouched.

## Image 2 (2026-12-20, reviewer request)

Reviewer: ridge is hard to follow in image1, asked for a close-up that shows the two starts. Added image2.png:
`image1_source.py image2.png --W 2400 --H 1100 --cam 24 -40 440 --look 24 0 34 --width 36 --llook 24 0 25 --lwidth 110`
(same scene, camera almost straight above the bare screw between bearing block and carriage; new --cam/--look/--width/
--llook/--lwidth options, defaults reproduce image1). Prompt gained one sentence ("A second image gives a closer view of
the lead screw, seen from above."). Image Description, Golden Solution Step 2 and Part A updated.
Model responses of 2026-12-18/19 were made with image1 only and the old prompt: they are STALE, models must be rerun,
and the saved Model Failure fields in task.md hold only until that rerun. Close-up makes the trap easier to avoid.
