# Creative finishing

## Shape the edit

Write the viewer’s promise and the ending before selecting an opening. For each beat, record its purpose, what the footage proves and the intended emotional shift. Vary shot scale when a new perspective helps the viewer. Hold an action through its result or leave a pause intact when it carries meaning. Use ordinary cuts by default. Use a short dissolve or fade for a clear time, place or mood change. Change the strongest choice after playback when a cut removes a meaningful gesture or interrupts a phrase.

Run `python creative_plan.py compile story.json decision.json`. Each `beats` entry takes `purpose`, `emotion`, observed `weights` and `candidates` as in [editing decisions](editing-decisions.md). Candidate `start` and `end` define an approved range. Set `seconds` for its preferred length or let the reference `beat_weights` set relative lengths. Supply `role: "speech"` to keep that source range intact. Supply trusted music cue seconds in `music_accents`, and `slack` in seconds for a beat you are willing to move. A requested overlap uses `join` with `type` and integer `frames` on the incoming beat. Export the `plan` object to the standard renderer or `transitions.py` when it contains overlaps.

## Adapt a reference

Sample the reference at its first meaningful frame, its first edit, its payoff and its final hold. Record who or what occupies each frame, available negative space, text role and readable hold, the cut or overlap at that beat, and where sound creates an accent. Enter comparable `reference.beat_weights`, `title_style` (`editorial`, `documentary`, or `product`), and `title_position` (`top` or `bottom`). Use a `crop_anchor` only when that location protects the subject on the replacement shots. Use explicit `join` choices and music markers for actual transition and rhythm decisions. Keep original subject identity, script text and audience intent. Verify differences by playback when the reference and replacement material do different jobs.

## Design titles and finish audio

Use `python creative_titles.py picture.mp4 titles.json project-dir titled.mp4 --runtime AUDITED_NODE_PROJECT --gsap LOCAL_GSAP`. Supply a list of titles with `title`, optional `kicker` or `subtitle`, `start`, `length`, `position` and `style`. Confirm fonts on the target host, one strong title hierarchy, a steady readable hold and a clear edge around the subject. The project directory stays editable. Keep using general HyperFrames compositions for graphics outside the three provided title families. Only use trusted local renderer dependencies.

Use `python audio_finish.py titled.mp4 sound.json new-delivery`. Settings use timeline seconds and paths relative to the JSON or absolute local paths. `dialogue` and `effects` are arrays of clip objects with `file`, `at`, optionally `trim`, `duration`, `gain_db`, and `fade_in`. Dialogue accepts `normalize: false` to preserve performance or foreground location dynamics. `music` takes a local `file`, `gain_db`, `trim`, `fade_in`, `fade_out` in seconds, or explicit `[time, linear gain]` pairs in `gain_points`. Set `duck: false` only when the foreground remains clear. A dictionary under `duck` can set compressor `threshold`, `ratio`, `attack` and `release`. `master` accepts `lufs` and `true_peak_db`. The command delivers float WAV stems, a premix, an AAC MP4 and `mix-report.json`. Recheck the encoded result and listen at joins, over soft speech and on small speakers.

## Independently review and revise

Give a separate reviewer the original brief and anonymized edits when possible. Have them score story, rhythm, typography, framing, colour and audio from 1 to 5, with timestamped examples and an explicit delivery check. Separate unavailable axes from actual listening or visual evidence. `creative_plan.py review` compares two reviewed versions and retains the earlier edit when a rubric axis regresses or delivery fails.

For a supported issue, `creative_plan.py correct` accepts `delivery` with `seconds`, `titles` and `sound`, one time-coded `finding` and the `attempt` number. The tool can move an overlapping title into a reviewer-confirmed open position or lower masking music 3 dB. Render the candidate separately and review again. Use at most two attempts. Keep the original if the proposed change fails or introduces a new problem. Read the comparison tool output rather than loading full filtergraphs, frame traces or stems into the agent context.
