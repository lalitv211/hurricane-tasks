# Task 019 notes (nothing here is pasted)

## What the task is

Mechanics. Ray-traced photo of a hand screw press whose spindle has two trapezoidal threads: lead 4.00 mm (pitch
diameter 14.0 mm) in the fixed block, lead 3.00 mm (10.5 mm) in the slide. The text never gives the hand of the threads.
The photo shows both threads leaning the same way (both right-hand), so the spindle is a differential screw: slide
advances 1.00 mm per turn, large thread works against the 5.00 kN load, small thread slides with the load helping
(self-locking). Key T = 7.61733 + 0.864029 = 8.48136 N m, answer 8.48 (Decimal, correct band 8.32 to 8.64).

Stumping strategy: implicit data from the image (thread hand from the lean of the crests) plus spatial reasoning.
The trap is the solver's own test-taking logic: "the text leaves the hand out, so the photo must show something
unusual", which gives opposite hands, 7 mm per turn and 13.3 N m.

## Files

- image1.png (2000 x 1500 RGB, about 4 MB) and image1.py: `/root/.venvs/chem/bin/python image1.py` rebuilds it in
  about 50 s (numpy ray tracer; threads by ray marching; --hand2 -1 gives the opposite-hand variant).
- verify.py (standard library): key by the tan(phi' +- lambda) formulas, by a wedge force balance and by work per
  turn (53.29 J in = 5.00 J on specimen + 48.29 J friction), the six-figure chain, and the wrong routes.
- task.md: Part A for the Claude in Chrome agent, Part B paste fields. task019_chrome.zip = image1.png + task.md.
- v1-sectioned-coil-solved, v2-coarse-threads-solved, v3-fine-threads-solved: the three designs rejected earlier
  this evening, each with figure, script and screened prompt.

## Local screens (fresh Opus subagents, prompt + figure only, no tools, neutral brief)

| Figure | Truth | Answers | Right |
|---|---|---|---|
| v1 three-section coil | 1.96 s | 1.96, 1.96, 1.96 | 3 of 3 |
| v2 press, coarse threads, opposite hands | 13.3 | 13.3 x 3, rerun 13.3 x 3 | 6 of 6 |
| v3 press, fine threads 4000 px, opposite hands | 10.4 | 10.4 x 3 | 3 of 3 |
| v3 figure with same-hand threads (control) | 7.95 | 10.4 x 3 | 0 of 3 |
| **task figure: coarse threads, same hand** | **8.48** | **13.3 x 3** | **0 of 3** |

The controls show the solvers never read the lean. Every run wrote "the text does not say which hand", then reported
opposite slants whatever the figure showed. One said openly it could not see the slant and picked opposite hands
because the omission "presumably has to change the answer". On the task figure the lean is about 7 degrees, the same
way on both threads, clear at 100 % zoom.

Caveat, important: every subagent of this session had the MEMORY.md index line in its context ("Opus screen trap
lessons ... thin photo cue + practice prior"); two of them reported it, one said it may have pushed it toward opposite
hands. Blanking MEMORY.md mid-session did not remove it (the index is loaded at session start), and a headless
`claude -p` run from a clean folder was blocked by the permission classifier. So the 0 of 3 is not a clean screen.
A platform model with no such hint may simply assume a normal differential screw and get 8.48. The same leak may have
helped the solvers in the morning session's five rejections. For a clean screen: run it from a session started in a
folder with no memory index, or remove the index line before the session starts.

## Distractors (verify.py section 5)

| Value | Route |
|---|---|
| 13.3 | opposite hands, both threads against the load (13.3303): the trap |
| 1.90 | same hand, raising torque of the small thread subtracted (1.90433) |
| 6.75 | same hand, lowering torque subtracted (6.75330) |
| 0.796 | no friction, F (L1 - L2) / (2 pi) (0.795775) |
| 8.22 | mu without 1/cos 15 (8.21901, 3.1 % off the key) |

## Risks

- Prompt Checker may flag the missing thread hand (SPECIFICITY_MISSING). Answer: the hand is the reading the image
  is there for; adding it to the text makes the image unnecessary. Do not add it.
- Both reference URLs were written from memory and not opened (no web access used). Check them before pasting;
  the book, chapter and section are right.
- "Use pi = 3.14159265" was added after the screen (lint, reviewer request from task 008). It does not touch the trap.
- The two lead angles are equal (4/14 = 3/10.5). Real Tr 16 x 4 and Tr 12 x 3 values, not a hint.
- Science Judge may call "Final Answer: $8.48$" a label: keep it and Disagree (instruction.md's example).

## User's prompt rewrite (2026-12-18)

The user rewrote the prompt in their own words; task.md now holds it. Changed only: KaTeX for every number, unit and symbol; a first line naming the photograph and "The spindle is" (their text never mentioned the image or the spindle); the en dash and "again" in the flank sentence replaced by "measured in axial cross-section"; "compress, the end block against a test specimen" turned round (the specimen is compressed against the end block); their title line dropped; their last paragraph replaced by the platform precision sentence word for word (it also names N m). Physics, data and the missing thread hand are unchanged. The local screen ran on the earlier wording, kept here:

Photograph shows small hand screw press on the bench. Spindle is one piece of steel, cut with two single-start trapezoidal threads. Larger thread runs in tapped fixed block. Its lead is $4.00 \, \text{mm}$ and its pitch diameter $14.0 \, \text{mm}$. Smaller thread runs in tapped slide, with lead $3.00 \, \text{mm}$ and pitch diameter $10.5 \, \text{mm}$. Slide rides on two guide bars that keep it from turning, and its pad presses specimen against end block.

On both threads the flank makes $15.0^{\circ}$ with plane normal to spindle axis, measured in axial section, and coefficient of friction on the flanks is $\mu = 0.120$. Thread friction is treated in the usual power-screw way, with load carried at pitch diameter and effective friction coefficient $\frac{\mu}{\cos 15.0^{\circ}}$. Friction at guide bars, at the pad and everywhere else is left out, and so is weight of the parts. Use $\pi = 3.14159265$.

Operator turns the handle slowly, so that slide moves steadily toward end block and squeezes the specimen. What torque is needed on the handle at the moment when specimen pushes back on the pad with $5.00 \, \text{kN}$?

The answer should be expressed in $\text{N} \, \text{m}$. Report your final answer as a $3$ significant figure number without units. Any intermediate calculations should be carried out to $6$ significant figures. All unstated fundamental physical constants should be used to $4$ significant figures.


