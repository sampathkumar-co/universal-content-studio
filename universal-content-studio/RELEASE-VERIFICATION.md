# v0.4 verification and remaining work

This release returns to the unfinished core work and preserves the earlier benchmarks, source media, caching, protocol restrictions and package installer. All 13 original tests plus seven finishing tests pass on Windows. The 24 earlier benchmark render files remain in the workspace. Their previously published binary-independent results are unchanged.

## Exercised on real media

| Workflow | What was verified | What remains |
| --- | --- | --- |
| Editable timeline | A four-second two-clip FCPXML references the original MP4 and passes Apple’s published 1.10 DTD with lxml. The unit tests check frame offsets, media identity and the official Resolve method call. | The live Resolve application and its scripting module were absent. Actual NLE relinking, conform and timeline playback are unverified. This export carries straight-cut edits. |
| Tracking and masking | KLT with forward/backward checks and a RANSAC similarity estimate tracked 72/72 frames (3 seconds at 24 fps) of real portrait footage. GrabCut emitted 72 matte frames. A separately rendered following crop holds the face within the composition. | The matte resolves the selected face/headphone region. Fine hair, shoulder coverage, long occlusions and automatic re-identification remain open. |
| Advanced transition | A 15-frame dissolve between two real jewellery selections encoded 105 frames for the resulting 3.5-second cut. The audio crossfade runs over the same overlap. The creative pass tried a shorter eight-frame blend to reduce visual noise over the hands. | More effect types are available locally. This footage validates the dissolve/fade paths only. |
| Reference reconstruction | The software found two usable beats in the cinematic reference, at approximately 2.69 and 3.33 seconds. It transferred cadence and bounded colour properties onto different footage and rendered a 145-frame interpretation at 24 fps. | The first reference beat made the store footage look darker. Preserve product colour for a selling cut. Framing, choreography, sound design and full style recreation were not reproduced automatically. |
| Telugu audio and captions | The pinned two-voice ONNX backend generated a 13.95-second, 24 kHz mono WAV with three original Telugu cues. Configured pauses and changes in rate are attached to those cues. Chaojifeng converted the SRT into three styled ASS events. | It is a calm-reading model with controllable pacing. Emotional acting, natural comic timing, pronunciation approval and native listening review remain pending. |
| Marketing evidence | The source-pinned conversion recipe checker validated 26 recipes. Fixture tests cover duplicate observations, paid/organic mismatch and isolation of public competitor metrics. | No account access, live tags or private competitor behavior was verified. |
| Design and audience | An Impeccable scan flagged a small uppercase label and its typography in the first motion composition. The revised title removes the label and uses one short line over a gradient. The repeat scan returned no findings and the four-second HyperFrames output decoded. The growth workflow turns matched distribution, start and completion measurements into specific editorial test hypotheses. | A static composition scan does not assess brand taste or audience response. Confirm effects on comparable posts before drawing causal conclusions. |

## Separate creative review

The standalone Video Editing cut and studio jewellery cut were reviewed against the same short retail brief, with attention to the subject, opening gesture, proof of fit and clarity at phone size. The standalone cut gives the display more context and the shopper enters later. The studio revision opens closer to the act of picking up the bangle and reaches the wrist sooner. That gives the revision a clearer product demonstration. The bright background still draws attention away from the piece.

The sampled dissolve frames showed grainy overlap on fingers. The shorter blend reduces time spent between poses. It is acceptable as a transition example. A direct cut on the movement may give the hand and metal cleaner edges for a product-fidelity brief. In the motion-title revision the smaller visual hierarchy gives more room to the wrist while retaining the lower gradient to keep the type readable. On the portrait clip, the moving crop keeps eyes near center but sacrifices some hand gesture on the edge. Choose the wider take when the gesture explains what is being said.

This was a separate visual review of rendered frames, including material near cuts. No blinded human panel or perceptual quality score was obtained. Frame sampling and decoded measurements cannot verify lip sync, temporal edge flicker in fast motion, or audio intelligibility.

## Separate audio review

The pinned Video Agent analysis identified non-silent signal across the full six-second cinematic extract. FFmpeg’s independent loudness measurement found a −9.21 dBTP true peak and a 0.90 LU loudness range. Whisper base labeled this extract as music. On a separate 20-second source window it returned six English dialogue segments with probable word errors. The Telugu waveform measured −3.48 dBTP and 7.80 LU. Whisper produced three timed segments but output the wrong scripts and garbled words. The ASR result cannot clear Telugu intelligibility or identify whether errors come from the recognizer, the voice, or both. Keep the generated SRT aligned to the known spoken script and have a native listener confirm pronunciation and delivery before release.

## External and unqualified work

- This host is Windows 10 22H2, build 19045, on an Intel Core i3-8100. Windows 11 with an RTX 2050 was unavailable. Resolve was absent. No Studio license or new system software was purchased or installed.
- Codex repository discovery is checked separately in the installed project. Claude Code’s project files can be installed and verified by hash. The CLI was unavailable for live discovery.
- Cutscene’s audited revision depends on POSIX descriptor flags absent on native Windows. WSL was unavailable as an existing execution environment. The release does not weaken its safeguards.
- The [source audit](SOURCES.md) separates partial commands from redundant, rejected and pending systems. Unqualified heavyweight models and duplicate renderers remain optional.
