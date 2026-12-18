---
name: universal-content-studio
description: Edit, review, and improve local footage, reels, ads, and motion graphics. Diagnose reach and retention from authorized analytics, and keep a brand experiment journal.
---
# Universal Content Studio

Identify the audience, deliverable, footage, constraints, and evidence you need. Run `python studio.py doctor` from the skill directory or invoke its script by absolute path. Select one primary editing engine. Verify source ranges and keep original media unchanged. Create new output paths for renders and review evidence.

## Select a workflow

| Task | Read and run |
| --- | --- |
| Select, frame or render shots | Start with the brief and inspect source windows. Use `edit_assist.py` to shortlist by observed brief tags or compile portrait framing. Read [editing decisions](references/editing-decisions.md) when using either helper. Use `studio.py render` for the resulting cut plan and `studio.py hyperframes` for audited motion graphics. Read [production and design](references/production.md) when designing titles, graphics or transitions. |
| Shape a story, sync music, or finish picture and sound | Read [creative finishing](references/creative-finishing.md). Use `creative_plan.py` for approved beat choices, `creative_titles.py` for editorial motion graphics, and `audio_finish.py` for stems, ducking, and mastering. Use the existing overlap renderer when the plan calls for a motivated dissolve. |
| Review or match a reference | Read [creative workflows](references/creative.md) for the axes the brief requests. Use `intelligence.py inspect INPUT --cache CACHE.db` for repeatable measurements and `review_render.py INPUT NEW_DIRECTORY --cache CACHE.db` for time-linked frames and WAV. For colour proposals, use the protected-region checks in [editing decisions](references/editing-decisions.md). |
| Diagnose performance or plan a test | [Growth workflow](references/growth.md). Use authorized exports or read-only reports, and log trial plans and results with `learning.py`. Read [the brand profile](references/brand.md) only for Prasanth Jewellers or SPLCART. |
| Qualify another tool | [Tool registry](references/tools.md), [security and licensing](SECURITY-LICENSING.md), and [handoff](HANDOFF.md). |
| Deliver an editable timeline, mask, tracking pass, advanced transition, or Telugu voice | [Finishing workflows](references/finishing.md). Check the [source audit](SOURCES.md) for the upstream commands exercised on this host. |

## Evidence and operating limits

- Identify the purpose of each beat before picking clips. Tag what the footage visibly shows. Use sharpness and camera movement to flag a selected shot for review. Preserve intentional movement, character reactions, and evidence the viewer needs to follow the story. Reuse cached measurements and inspect a small set of time-linked frames before loading more.
- After rendering, inspect the picture and audio in a separate review pass. Tie each correction to a timestamp and verify it in the next render. Report limits in motion, listening, visual inspection or available footage.
- Keep observations, explanations, and experiment results distinct. Preserve unavailable metrics and use comparable windows before interpreting differences.
- Keep media and credentials local by default. Use trusted input files and trusted composition code. Obtain authorization for private account access, uploads, publishing or purchases. Keep external models and unusual dependencies optional.
