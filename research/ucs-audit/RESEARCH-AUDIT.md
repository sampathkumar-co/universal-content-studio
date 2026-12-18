# Universal Content Studio v0.4 research audit

## Decision

Prioritize a portable edit-plan compiler, a qualified audio mixer, subject-aware framing, and an independent render review loop. Keep HyperFrames for graphics and Resolve for optional conform and finishing. None of the inspected projects supplies proven, general-purpose autonomous editorial judgment.

The external 5/10 and 3/10 scores motivated the audit. Its underlying rubric, prompts and outputs were unavailable, so this report does not reproduce the scores.

## Evidence and reproducibility

Baseline [aacdaf0](https://github.com/sampathkumar-co/universal-content-studio/commit/aacdaf08254638fe9c0004e277bfe7d93d081332). All 57 source and release entries checked through GitHub matched the exact local Git blob SHA. The release ZIP SHA-256 is `f927a0728dfde31e75136337bf46d307cce4d391b15b7873976d7c8e72c9314b`. Its 54 manifest entries independently matched. The [fresh Windows install log](install-and-tool-probes.txt) records successful installation and verification for both project-local paths. A stale v0.3 installation refused the v0.4 check as designed. All 20 v0.4 tests passed. The prior Phase 8 benchmark has 24 passing renders for technical comparisons only.

**Installation diagnosis.** The reported manifest failure was not reproduced from the verified Git objects or ZIP. Converting LF to CRLF changed the hashes of 44 files. Changing only HANDOFF.md to CRLF in an isolated release caused the installer to reject that exact file. This is a confirmed installer failure mode, with the external auditor's checkout settings still unknown. Prefer a ZIP-first instruction today. The future spec calls for explicit Git attributes and a release checkout test with autocrlf enabled. [Reproduction receipt](validation-metrics.json)

**Independent evidence grades.** A is freshly executed with output checked, B is pinned local source or prior evidence at the stated revision, C is publicly browsed source or repository material without local execution, and D is a lead. An A for a module does not qualify the entire repository.

| Finding | Evidence and consequence |
| --- | --- |
| The core lacks general timeline execution | `studio.py::segment_filters/render` does per-clip fit/pad, retime, fade, EQ and audio level, followed by concat. `transitions.py`, `object_track.py`, `telugu_voice.py` and HyperFrames work in separate paths. No shared layer schedule exists for video, text, crop and audio events. |
| Intelligent ranking remains unsolved | Shotpilot’s `pipeline/segments.py::smoothness_score` ranks movement smoothness. God Mode’s `validate-footage.mjs` checks provenance, range overlap and assignments. Neither determines the best shot for intent, continuity or product fidelity. |
| A working upstream crop can still fail creatively | Video Agent’s `reframe` rendered 304 × 540, 75 frames on real footage after changing its encoder constant at runtime in the harness. The [sampled frames](reframe-stills.jpg) show the presenter cut off on the right. This becomes a negative control for subject-aware framing. |
| Audio mixer has immediate reusable value | Video Editing `mix.py` generated voice and music stems, ducked the bed, and mastered a four-second real picture with generated Telugu narration and a synthetic bed. It reported −16.0 LUFS and −1.9 true-peak dB. This verifies routing and mastering, with no listening or music-selection judgment. |
| Reference grading can improve with a small module | OpenKatana’s per-channel percentile fit reduced same-frame, deliberately induced RGB percentile error from 29.57/29.78/34.78 to 3.24/3.00/3.33 levels using lift/gamma/gain. Its independent loudness call measured the cinematic extract at −21.8 LUFS and −9.2 dBTP. Same-frame recovery cannot establish cross-shot look fidelity or colour accuracy. |
| Stronger correction is still an engineering gap | OpenKatana emits technical warnings, Cutscene ranks measurable deviations, and UCS gain correction has a narrow bounded loop. No candidate was shown to detect and autonomously fix an unclear visual promise across unfamiliar footage. |
| Current marketing core is more useful than wholesale skill import | Preserve SQLite, provider reports, dated definitions, paid/organic separation and public/private distinction. Corey Haines’s executable GTM recipe consistency check passed 26 cases, with no proof of live conversion tracking or causal attribution. |

## Controls and limitations

The real input clips were the existing attributed jewellery, product presentation and Tears of Steel assets. [Raw functional results](functional-evidence.json), [test output](experiment-log.txt), and the [harness](reproduce-functional-probes.py) describe what executed. The reframe timing in the latest JSON measures cached validation of an already rendered file. Treat timing here as a smoke observation. God Mode passed 11 Node tests. Video Agent’s pytest suite did not run because pytest was unavailable, and its CLI help hit an absent dotenv dependency. Its callable reframe worked with the explicit codec override.

The available host is Windows 10 22H2 build 19045, i3-8100. Resolve, Claude Code and the requested Windows 11/RTX 2050 target were unavailable. No paid usage or accounts were used in tests. Local FFmpeg, NumPy and Node probes made zero model requests. A four-keyframe summary reduced one real tracking JSON payload from 6,629 to 471 bytes (92.9%). The full sidecar is still necessary for frame-level verification. Text transport bytes do not measure actual agent tokens or vision usage. Actual prior cache timing was 5–9 ms warm versus 199–249 ms cold for four short clips. [Measurement receipt](validation-metrics.json)

The first batch clone hit the automatic review usage limit. The continuation recovered the requested checkouts through their canonical repositories and ran all 11 Herk tests. Param141 still needs a live Resolve session. The [continuation report](real-footage/CONTINUATION-REPORT.md) records the scoped real-footage comparisons, visual review and fresh-clone manifest result. The [research checkpoint](RESEARCH-CHECKPOINT.md) links the commit receipts and remaining experiments. There were no skill or upstream changes.

