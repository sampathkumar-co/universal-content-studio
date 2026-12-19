# Universal Content Studio

This folder contains the Agent Skill and checksum-verified installer. Start with [SKILL.md](SKILL.md). Use [creative finishing](references/creative-finishing.md) for story beats, editorial titles, stems, loudness mastering and review.

## Local editing

Use Python 3.11 or later with FFmpeg and FFprobe on PATH. From this folder:

```powershell
python studio.py doctor
python -m unittest discover -v
python studio.py render plan.json edit.mp4
python review_render.py edit.mp4 review
python review_render.py plan.json peak-review --correct-peak-to corrected.mp4
```

Example plan. Clip paths are relative to the working directory. The output and review directory must be new.

```json
{
  "size": [1080, 1920],
  "fps": 30,
  "captions": "captions.srt",
  "clips": [
    {"file": "source.mp4", "start": 1, "end": 4, "speed": 1.25, "fade_in": 0.2},
    {"file": "source.mp4", "start": 5, "end": 8, "gain_db": -3, "fade_out": 0.25}
  ]
}
```

Optional per-clip controls are constant speed (0.5–2), saturation (0–2), contrast (0.5–1.5), brightness (−0.25–0.25), gain in dB (−60 to 12), and fade duration in output seconds. Omitting `captions` produces an MP4 without a subtitle track. If supplied, use an SRT timed to the final edit. MP4 subtitles are selectable. Check script shaping in the intended player for Telugu captions.

The peak correction command looks for near-full-scale audio and applies up to two measured gain adjustments. It writes the gain history plus review frames and WAV evidence. It cannot reconstruct details lost to source clipping. Review pacing, speech intelligibility, sync and picture quality separately. For creative choices, use [the creative workflow](references/creative.md).

## HyperFrames motion example

The editable HTML composition and npm lockfile are in `examples/motion`. The composition uses the local GSAP file included in the pinned HyperFrames npm release. Put the example directory in a writable location and run the following commands from the skill folder. Use only trusted composition projects.

```powershell
npm ci --prefix examples/motion --ignore-scripts --no-audit --no-fund
Copy-Item examples/motion/node_modules/hyperframes/dist/vendor/npm/gsap@3.15.0/dist/gsap.min.js examples/motion/gsap.min.js
$env:HYPERFRAMES_NO_TELEMETRY = '1'
$env:HYPERFRAMES_BROWSER_PATH = 'C:\Program Files\Google\Chrome\Application\chrome.exe'
python studio.py hyperframes examples/motion titles.mp4
```

## Growth analytics

Start with [the growth reference](references/growth.md) for authorized reports, normalized exports and the learning journal. Live connections require the account owner's approved token and supported report permissions. The existing `studio.py record/report` and `intelligence.py import/compare` commands remain available.

## Install the Agent Skill into a project

Extract the release ZIP. In PowerShell, run its installer from the extracted `universal-content-studio` folder. It verifies shipped file hashes and creates matching project-local installs for both hosts.

```powershell
python install.py C:\path\to\your\project
python install.py C:\path\to\your\project --check
```

Open that project in Claude Code and invoke `/universal-content-studio`. Open the same project in Codex and select or mention `$universal-content-studio`. The directories are `.claude/skills/universal-content-studio` and `.agents/skills/universal-content-studio`. The installer refuses to replace a differing installation. Keep prior skills in a separate backup location if replacing them. [Claude Code skill discovery](https://code.claude.com/docs/en/skills) · [Codex skill discovery](https://developers.openai.com/codex/skills)

## Reuse deterministic inspection

```powershell
python intelligence.py inspect input.mp4 --cache .studio-measurements.db
python review_render.py edited.mp4 new-review --cache .studio-measurements.db
```

The optional SQLite cache stores derived evidence and opens no network connections. Source bytes, tool fingerprints and the measurement version govern reuse. Review still generates its visual and audio evidence. The brand journal persists user-provided learnings in SQLite. API responses are freshly queried on explicit authorization and can be reread using `history`. Use a project-local path for media and metric caches.

See [benchmarks](benchmarks/REPORT.md) and the [security, dependency and licensing review](SECURITY-LICENSING.md).

## v0.4 finishing release

See [finishing workflows](references/finishing.md) for FCPXML, advanced transitions, masks, camera motion and voice cues. See [the current source audit](SOURCES.md) for what each adapter actually runs. Read [release verification](RELEASE-VERIFICATION.md) for the creative review, real outputs and external blockers.

## v0.7

See [daily use](references/daily-use.md). Run `python studio.py doctor` to check
core dependencies and optionally initialize the hardware encoders. On edits of
at least eight seconds, auto mode compares up to 48 frames from the opening
shot or transition timeline to CPU x264. It requires at least 0.975 SSIM,
a sample within 150% of the CPU size and a measured 10% encoding speed advantage.
Set `"encoder":"cpu"` for predictable calibration-free export. Inspect the full
export for visible quality. Failed hardware encode or decode retries on CPU.

Shot plans can explicitly preserve a horizontal subject/context range through
`protected_region: [left, right]` in normalized source pixels. Add
`region_margin` to protect edges and `crop_coverage` to retain more source width.
Use `native_fit: true` to fit the complete frame without enlargement. Existing
explicit crop controls continue to behave as authored. For story planning,
`required_tags` on a beat can require evidence the selected shot must contain.

Runtime safety remains scoped to trusted inputs and tools. The motion wrapper
requires browser sandboxing, disables automatic installation and telemetry, and
uses a per-job cache and temporary directory. These settings do not isolate
untrusted HTML from the network. Optional H.264 encoders use your installed
FFmpeg build and drivers. No new dependencies are distributed.


## Audit remediation

Use [practical qualification](references/qualification.md) for the targeted
workflow. FFmpeg 7.0.2 and 9.1 Windows builds were exercised. Native transitions
normalize frame-rate metadata explicitly before each overlap. The doctor reports
optional filters, and the local ASS path has no browser or cloud dependency.
The creative journal supports private, timestamped edit decisions.
