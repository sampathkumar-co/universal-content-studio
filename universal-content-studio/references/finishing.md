# Finishing workflows

## Editable handoff to Resolve

Use `python timeline.py export plan.json New-Edit.fcpxml` for frame-aligned straight cuts linked to the original local media. The exporter validates source ranges and preserves distinct editable clip references with audio when present. Set the target timeline size and integer frame rate in the plan. Media with embedded source timecode, nonzero start, alternate video streams or multiple audio streams needs a conform review. These inputs are rejected by the current exporter. With `--cuts-only`, the report enumerates omitted effects and captions. Otherwise it rejects plans that would lose them. This is FCPXML 1.10, from [Apple’s interchange specification](https://developer.apple.com/documentation/professional-video-applications/fcpxml-reference).

Import the file from Resolve’s [Timeline Import workflow](https://documents.blackmagicdesign.com/UserManuals/DaVinci_Resolve_21.1_Reference_Manual.pdf), relink if the source paths moved, and compare the first and last frames of each cut with the reference render. On a host that exposes the official Resolve Python API, `python timeline.py import-resolve New-Edit.fcpxml --project "Disposable Project"` requests a new timeline in the named open project. The API path was tested with a double. Live Resolve import and conformity remain to be verified.

## Motion and reference

- `python transitions.py transition-plan.json edit.mp4` takes the regular studio clip array plus one `transitions` entry per boundary. Entries have `type` and an overlap length in `frames`. Use `fade`, `dissolve`, `smoothleft`, `smoothright`, `wipeleft`, `wiperight`, `circlecrop`, `pixelize` or `fadeblack`. A frame-count check verifies the output length. Audio crossfades over the same boundaries. Time captions after the overlaps.
- `python object_track.py input.mp4 new-folder --start 1 --duration 3 --roi 0.16 0.06 0.66 0.48 --mode matte` follows a manually selected region. Coordinates describe the first displayed frame as fractions of width and height. Inspect frame zero and choose a rectangle with some margin around the subject. One texture-based track is followed until the signal breaks. The matte mode emits numbered grayscale PNG masks and a preview. Follow mode produces a smoothed crop preview and JSON with per-frame boxes. Neither mode identifies people or reconstructs subjects after an occlusion or a new shot.
- `python reference_style.py reference.mp4 report.json --cache measures.db --replacements shots.json --render interpretation.mp4` measures cut positions, luminance, luminance spread, saturation and frame change. First omit `--replacements` to measure the reference. Then supply a plan with ordered clips of your own, one per reference beat. The output transfers shot lengths and bounded colour adjustments. Review material colours and skin tones and remove a measured correction if it misrepresents them. Source identity, framing, title animation and sound are separate editorial choices.

Install the optional wheel sets only in the project environment needed for the task. `optional-vision.txt` lists the tested OpenCV and NumPy versions. `optional-voice.txt` lists the Windows CPU inference stack. Media processing works without them when using the original FFmpeg and HyperFrames commands.

## Selected upstream workflows

```powershell
python upstream.py video-editing CHECKOUT input.mp4 validation.json
python upstream.py chaojifeng CHECKOUT input.srt styled.ass --font Gautami
python upstream.py marketingskills CHECKOUT
python upstream.py shotpilot CHECKOUT input.mp4 camera-motion.csv
python upstream.py god-mode CHECKOUT COMPOSITION beat-check.json
python upstream.py video-agent CHECKOUT input.mp4 audio-regions.json
python upstream.py impeccable INSPECTOR_PROJECT composition.html design-check.json
```

Use a reviewed, clean checkout at the pinned commit per [SOURCES.md](../SOURCES.md). Upstream software and its dependencies remain external. Stage the exact Impeccable package using the lockfile under `examples/design-audit`. The beat validator takes a trusted HyperFrames project with sub-compositions and an actual word-timed transcript at `assets/transcript.json`. The upstream anchor matcher supports ASCII words. Telugu spoken lines use timed SRT or the local generated cues. Video Agent labels loud-enough intervals, which can contain music and noise. The Cutscene adapter requires a POSIX environment and was blocked on Windows. The license for business use of upstream examples can differ from the code license.

## Telugu voice

Download [Indic Tiny TTS Telugu](https://huggingface.co/sulabhkatiyar/indic-tiny-tts-telugu/tree/135ea08dcf0ecae4c6df164598e9cc1d3091fbc4) to a local folder using its full pinned revision and include only `onnx/*`, `indic_tiny_tts/*`, `config.json`, `README.md`, and `LICENSE*`. Before inference the adapter verifies the pinned files against `voice_model.lock.json`. No model file is in the skill ZIP. Run:

```powershell
python telugu_voice.py examples/telugu-script.json YOUR_MODEL_FOLDER new-voice
```

Each script line applies a voice, model speaking-rate control, a timed pause after the cue and a gain adjustment. Use Telugu punctuation and short clauses for phrasing. For a comic pause, leave room after the setup, use a shorter second clause, and preview a reaction cut against the generated cues. For a luxury voiceover, prefer slower delivery with enough space for the product reveal. This backend has a calm baseline voice. Native-emotion performance, pronunciation and audience suitability need human review. Credit Sulabh Katiyar’s model and [AI4Bharat’s Rasa dataset](https://huggingface.co/datasets/ai4bharat/Rasa) as required by the [model licence](https://huggingface.co/sulabhkatiyar/indic-tiny-tts-telugu/blob/135ea08dcf0ecae4c6df164598e9cc1d3091fbc4/LICENSE.md). Never present synthetic narration as the real speaker’s endorsement.

For a second audio check, use the pinned [Whisper.cpp CPU build b5907](https://github.com/ggml-org/whisper.cpp/releases/tag/b5907) and [Whisper base GGML model](https://huggingface.co/ggerganov/whisper.cpp/tree/5359861c739e955e79d9a303bcbc70fb988958b1) with audio_review.py. Use the Windows x64 archive with SHA-256 ecca07b277d943e9b9f4712856a144b857271a6b333104e511e1988e80db582b. Keep adjacent DLLs from that same verified archive. The command checks the executable and model hashes and returns timestamped text. Pass SOURCE BINARY MODEL NEW_REPORT and --language te or --language en. Telugu ASR from the base model made major script and word errors in the validation clip. Treat this as secondary evidence and retain the known script.
