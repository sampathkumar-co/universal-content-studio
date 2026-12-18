# Creative benchmark — paired local renders

## Method

Six matched source/brief pairs rendered on this machine. Espresso and railway are multibeat real-footage stories. Their v0.4 picture baseline uses the v0.4 renderer and fixed-length cuts; v0.6 uses the story-plan compiler and transition renderer. Both receive the same v0.6 audio finish to isolate picture decisions and music ducking. This is not a pure version-to-version audio stack comparison. Output frame counts match. Titles were excluded after HyperFrames failed its browser check, so this is not end-to-end v0.6 output.

Four 4–6 second pairs use the same single source range, brief, size and fps. v0.6 adds only bounded crop/grade values recorded in `raw/cases-evidence.json`. They test renderer controls, not agent intelligence.

The sources appeared in earlier v0.6 research/benchmark runs. These are real, attributed clips but **not unseen/held-out footage**. All 12 outputs decoded completely and matched geometry/fps/frame counts; no fully black intervals were detected. Container duration can exceed the video timeline by about 21 ms due to AAC.

## Visual review and scores

Four sampled frames per output were inspected at 10%, 35%, 65% and 90% of its duration. The following scores are provisional first-party visual-only scores, not blind reviews. Composition and brief fit come from those samples; story/pacing for coffee and train also use saved beat times. They do not claim full playback.

| Case | Story v0.4/v0.6 | Composition v0.4/v0.6 | Pacing v0.4/v0.6 | Brief fit v0.4/v0.6 | Timestamped observation |
|---|---:|---:|---:|---:|---|
| Espresso | 6.5/7.5 | 6.5/8.0 | 6.0/7.5 | 7.5/8.0 | 1.2, 4.2, 7.7, 10.7 s: v0.6 fills portrait and enlarges grounds/tamp/cup; it loses workstation context. |
| Railway | 6.5/7.0 | 7.0/7.0 | 6.5/7.0 | 7.0/7.5 | 1.25, 4.38, 8.13, 11.25 s: both keep approach → wheels → cab; timing difference is modest. |
| Jewellery | unverified/unverified | 8.0/8.0 | unverified/unverified | 7.0/7.0 | 0.4, 1.4, 2.6, 3.6 s: hands and bangles remain visible; mild grade has no clear creative gain. |
| Product presentation | unverified/unverified | 4.5/6.5 | unverified/unverified | 5.5/6.5 | 0.4, 1.4, 2.6, 3.6 s: crop enlarges speakers but removes projection/room context; not a product close-up. |
| Talking head | unverified/unverified | 8.0/8.0 | unverified/unverified | 8.0/8.0 | 0.4, 1.4, 2.6, 3.6 s: face, mic, gestures visible. Source is silent; captions are untested. |
| Cinematic | unverified/unverified | 6.0/6.5 | unverified/unverified | 6.0/6.5 | 0.6, 2.1, 3.9, 5.4 s: crop fills 16:9 but the 640×266 source gets softer. |

| Rubric axis | Result |
|---|---|
| Transitions/effects | Unverified quality score; coffee has motivated overlaps, train uses hard cuts. No full-motion review. |
| Typography/motion | Unverified; no title render. |
| Colour | Unverified as an aesthetic judgement; bounded values were applied. |
| Music/voice | Unverified by listening. Masters met −16 LUFS, peaks −1.5 dBTP coffee and −5 dBTP train. Upgraded music stems are 8.0 dB and 11.3 dB lower by integrated stem loudness; this does not prove audibility/balance. |
| Technical delivery | 10/10 on all 12: codec/size/fps/frame count/decode passed; no whole-frame black interval. |
| Autonomous correction | Unverified; the title correction was not rendered. |
| Reference fidelity | Unverified; no separate reference pair scored. |

No weighted overall score is given because six rubric dimensions lack evidence. The six-pair blind packet has not been scored by another reviewer.

## Category coverage

- Jewellery ad: short credited cut, not a finished campaign. Experimental.
- Fast viral Instagram reel: unverified; no fast-cut/reach test and no virality claim.
- Cinematic product showcase: presentation scene, weak close-up evidence; not qualified.
- Talking head with animated captions: framing tested, but no source audio and no captions. Unverified.
- Telugu comedy: not tested; no source/voice and no native listener.
- Documentary story: short railway story only. Experimental.
- Professional motion-graphics ad: HyperFrames check stalled. Failed on this host.
- Reference editing: not run; no separate reference/target pair.

## Audio

Dialogue/music stems align to the 570,000/600,000 PCM sample timeline. Masters met −16 LUFS. An audio playback attempt returned “audio input unsupported”; intelligibility, timbre, music audibility and abrupt transitions remain unverified.
