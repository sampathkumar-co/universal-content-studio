# Phases 1–5 handoff

The current v0.4 evidence is in [release verification](RELEASE-VERIFICATION.md) and [the current source audit](SOURCES.md). The sections below preserve the previous passes and their environment notes.

## Release follow-up

The next pass preserved the working core and added project-local media caching, security controls, a dependency inventory, real-footage benchmarks, and a verified project installer. See [README.md](README.md) for setup, [SECURITY-LICENSING.md](SECURITY-LICENSING.md) for the release boundary, and [the benchmark report](benchmarks/REPORT.md) for real-footage evidence. The sections below record the earlier implementation pass.

The Downloads archive was used as the starting point. The updated source and verified samples are in this folder.

| Phase | Work delivered | Remaining verification or implementation |
| --- | --- | --- |
| 1. Upstream selection | Targeted source inspection at recorded commits and a pinned HyperFrames 0.10.46 test. See [SOURCES.md](SOURCES.md). | Full upstream and model qualification, including dependency and asset licensing. |
| 2. Editing | FFmpeg cuts and fades, constant speed, colour adjustments, audio gain and embedded selectable SRT. HyperFrames renders the editable HTML motion example. | Resolve Free and editable NLE timeline import. Optical speed ramps, tracking, masking, advanced grades and motion-matched crossfades. |
| 3. Creative workflows | [Reusable workflows](references/creative.md) for creative briefing, shot selection, reference analysis, luxury ads, demos, Telugu comedy and talking objects. | End-to-end semantic shot selection, Telugu voice synthesis and review on real footage. |
| 4. Marketing | Authorized GET adapters for YouTube summaries and retention, and Instagram media Insights. SQLite provider history, transactional imports and an experiment journal. | Live account verification, broader report coverage, and attribution and private conversion data integrations. |
| 5. QA | Decode, scene candidates, black frames, audio levels, timestamps, extracted review frames and WAV. Bounded audio peak correction tested through both correction passes. | Independent review with real footage, full-motion and listening checks on production assets, and autonomous creative corrections. |

## Windows evidence

- Portable FFmpeg 9.1 Gyan essentials archive matched the published SHA-256 `B9BBBB3ACECE000CBEEC994F856649354E52C773807841E78908374B24D658FD`. The archive and executable are outside this deliverable.
- Nine automated tests passed. They cover old commands and Windows SQLite cleanup, transaction rollback, caption and retiming output, journal linkage, and mocked provider payloads. See [TEST_RESULTS.txt](TEST_RESULTS.txt).
- The repository's historical FFmpeg QA sample decoded successfully at 480 × 270 with a 3.021-second container duration. Review frames show the opening fade and test-pattern cut. Detected cut at 1.621 seconds. An intentionally overdriven test tone initially peaked at 0.0 dBFS. Successive renders measured −9.0 and −12.0 dBFS. The automated workflow repeated those results. Audio review used decoded sample measurements. A listening check was unavailable.
- The repository's historical HyperFrames QA sample rendered with HyperFrames 0.10.46 and local headless Chrome. The restricted run passed lint and could not start Chrome. The approved local run passed the browser check and produced a 640 × 360 H.264 file with 90 frames at 30 fps. FFmpeg decoded it. Sampled frames show the graphic and title animating in. The composition is intentionally silent.
- `resolve-status` reported the Resolve scripting module unavailable. The standard Windows Resolve application and scripting paths were absent.
- Provider tests used fixed response fixtures. Live access requires authorized YouTube and Instagram credentials and the relevant account/app permissions.

System-wide installation, distribution, security and licensing audit, optimization and the broader benchmark are outside this pass. Keep upstream dependencies separate from the skill, and use the pinned example when rerunning HyperFrames.
