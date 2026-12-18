# Universal Content Studio

**One Agent Skill for creative production and marketing workflows.**

Universal Content Studio brings video editing, motion graphics, media analysis, content strategy, and performance intelligence into a single modular workflow for **Codex** and **Claude Code**. It coordinates existing tools rather than attempting to replace professional editing software.

> **Project status:** v0.4 development release. The local build has been reported to pass 20 automated tests across two installed skill copies, with 24 prior technical benchmark renders. The full v0.4 source and release assets have not yet been uploaded to this GitHub repository. Reports of successful local tests are not GitHub CI results.

## What it does

| Area | Capabilities |
| --- | --- |
| Creative planning | Shot selection, concept development, luxury/product video guides, reference pacing and colour workflows |
| Video production | FFmpeg editing, transitions, speed and colour controls, captions, audio processing, and HyperFrames motion graphics |
| Editable workflows | FCPXML timeline export for compatible editors; live DaVinci Resolve import remains to be verified |
| Visual analysis | Scene and frame analysis, tracking, masks, following crops, and technical render checks |
| Voice and sound | Audio inspection and local Telugu narration experiments; native-speaker listening review remains open |
| Marketing intelligence | Persistent analytics, read-only platform adapters, competitor comparison and evidence-based reach diagnostics |
| Quality and efficiency | Render inspection, structured creative review, media caching, local file validation and controlled credential handling |

Individual capabilities depend on optional tools or models being installed and configured. A completed technical check is not a guarantee of creative quality, platform performance, or editor compatibility.

## How the skill is organised

The project is designed around **one master Agent Skill**, with supporting modules called as needed:

```text
Universal Content Studio
  ├── Creative direction and reference analysis
  ├── Media intelligence and shot selection
  ├── Editing adapters (FFmpeg, HyperFrames, optional NLE)
  ├── Audio and voice workflows
  ├── Technical and creative review
  └── Marketing analysis and persistent learning
```

It is **not** a new video editor, website, SaaS service or mandatory paid subscription.

## Installation

**The public source package is not yet present in this repository.** Until the audited release is uploaded, installation from a GitHub clone is not available. The latest locally prepared archive is named `universal-content-studio-v0.4.zip`.

Once the release contents are published, the supported installation procedure and required tool versions will be documented here. In general, Codex looks for project skills under `.agents/skills/`, while Claude Code uses `.claude/skills/`. The installed package must contain a valid `SKILL.md`; simply cloning this README is not an installation.

## Example requests

> Use Universal Content Studio to review my raw product footage, select the best shots, make a cinematic vertical ad, inspect the output for defects, and deliver the MP4 and editable timeline.

> Analyse my content performance using authorised read-only analytics, separate measured findings from hypotheses, and propose three testable changes to the next video.

> Analyse this reference video for pacing, framing, typography and transitions, then create an original edit with a similar visual language using footage I own.

## Design principles

- **Local-first:** Prefer local rendering and deterministic media analysis where practical.
- **Modular:** Load only the workflow modules relevant to the task.
- **Non-destructive:** Preserve input media and keep editable outputs when possible.
- **Evidence-based:** Distinguish measured performance from possible explanations.
- **Transparent:** Report unavailable integrations and unverified quality claims.
- **Security-conscious:** Never publish content or send account data to third parties without appropriate authorisation.
- **Commercial use:** Check the licences and attribution requirements of every model, asset, library and integrated tool.

## Validation and known limitations

The v0.4 development handoff reports Windows tests for FFmpeg and HyperFrames rendering, FCPXML generation, tracking/masking experiments, caching, and marketing adapter tests using sample responses. Independent verification on the final target machine and external platforms is still pending.

Known open items include:

- Live DaVinci Resolve import and playback.
- Confirmation of compatibility and performance on Windows 11 with an RTX 2050.
- Claude Code CLI discovery of the installed skill.
- Native Telugu speaker review of narration quality and intelligibility.
- Full upstream dependency and redistribution checks before publishing the entire implementation.

## Repository and licensing

The repository currently declares **Apache License 2.0**. This applies to original material distributed under that licence. Third-party repositories, models, fonts, audio, shaders and media may carry **different** terms. Their notices and applicable licences must be preserved, and inclusion requires a separate redistribution check.

Contributions, bug reports and reproducible examples are welcome as the public source is prepared.

---

**Current goal:** Publish a reproducible, appropriately licensed Agent Skill that transforms natural-language creative requests into editable, inspected media outputs and evidence-based content decisions.
