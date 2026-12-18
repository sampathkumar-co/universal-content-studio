---
name: universal-content-studio
description: Edit, review, and improve local footage, reels, ads, and motion graphics. Diagnose reach and retention from authorized analytics, and keep a brand experiment journal.
---
# Universal Content Studio

Identify the audience, deliverable, footage, constraints, and evidence you need. Run `python studio.py doctor` from the skill directory or invoke its script by absolute path. Select one primary editing engine. Verify source ranges and keep original media unchanged. Create new output paths for renders and review evidence.

## Select a workflow

| Task | Read and run |
| --- | --- |
| Edit or render | [Production and design](references/production.md) and the editing section in [README.md](README.md). Use `studio.py render` for cut plans, constant retiming, simple colour and audio controls, and selectable SRT. Use `studio.py hyperframes` for an audited local motion project. |
| Review or match a reference | [Creative workflows](references/creative.md). Use `intelligence.py inspect INPUT --cache CACHE.db` for repeatable measurements and `review_render.py INPUT NEW_DIRECTORY --cache CACHE.db` for time-linked frames and WAV. |
| Diagnose performance or plan a test | [Growth workflow](references/growth.md). Use authorized exports or read-only reports, and log trial plans and results with `learning.py`. Read [the brand profile](references/brand.md) only for Prasanth Jewellers or SPLCART. |
| Qualify another tool | [Tool registry](references/tools.md), [security and licensing](SECURITY-LICENSING.md), and [handoff](HANDOFF.md). |
| Deliver an editable timeline, mask, tracking pass, advanced transition, or Telugu voice | [Finishing workflows](references/finishing.md). Check the [source audit](SOURCES.md) for the upstream commands exercised on this host. |

## Evidence and operating limits

- Choose clips and creative changes using the actual media. Use cached measurements for the same bytes and software. Load a targeted set of review frames before requesting additional images or repeated model analysis.
- After rendering, inspect the picture and audio in a separate review pass. Tie each correction to a timestamp and verify it in the next render. Report limits in motion, listening, visual inspection or available footage.
- Keep observations, explanations, and experiment results distinct. Preserve unavailable metrics and use comparable windows before interpreting differences.
- Keep media and credentials local by default. Use trusted input files and trusted composition code. Obtain authorization for private account access, uploads, publishing or purchases. Keep external models and unusual dependencies optional.
