# Universal Content Studio

**One Agent Skill for creative production and marketing workflows.**

Universal Content Studio brings video editing, motion graphics, media analysis, content strategy, and performance intelligence into a single modular workflow for **Codex** and **Claude Code**. It coordinates existing tools rather than attempting to replace professional editing software.

> **Project status:** The creative development build is on `integration/creative-editing`. The research archive and paired comparisons are on [`research/real-footage-audit`](https://github.com/sampathkumar-co/universal-content-studio/tree/research/real-footage-audit/research/ucs-audit). Check GitHub Actions for CI status on the exact commit you install.

## What it does

| Area | Capabilities |
| --- | --- |
| Creative planning | Brief-aware shot selection, narrative beats, timed music accents, reference composition and guarded colour |
| Video production | FFmpeg edits and transitions, selectable captions, local HyperFrames titles, multibus sound mixing, ducking and measured mastering |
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

Install the development skill from a fresh checkout. Use Python 3.11 or later. Provide an existing project directory distinct from the checkout when you want to keep the source tree clean.

```sh
git clone --branch integration/creative-editing https://github.com/sampathkumar-co/universal-content-studio.git
cd universal-content-studio
python universal-content-studio/install.py /path/to/project
python universal-content-studio/install.py /path/to/project --check
```

The installer verifies the checkout manifest before copying and checks both the `.agents/skills/` and `.claude/skills/` layouts. Install FFmpeg and FFprobe for editing. HyperFrames, vision models and other finishing tools are optional. See [the skill entry point](universal-content-studio/SKILL.md) for workflow selection.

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
