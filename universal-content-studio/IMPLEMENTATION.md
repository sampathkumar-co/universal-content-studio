# v0.2 partial executable core
Python standard library, FFmpeg and FFprobe only for tested core. No external packages bundled. HyperFrames adapter follows https://github.com/heygen-com/hyperframes/blob/main/docs/deploy/overview.mdx; not installed or tested. Resolve, upstream skills, model integration, platform OAuth, aesthetic QA and security/licensing audit remain pending. GitHub DNS failed in this environment. No upstream source copied. FFmpeg distribution licensing depends on build; inspect `ffmpeg -L` before redistribution. No claim of commercial clearance for external assets. Use only trusted local inputs; subprocesses use argument lists, no shell; this is not a sandbox for untrusted media or HTML. Analytics accepts manually exported metrics mapped to schema, not live APIs; timestamps should be ISO UTC. Heuristic diagnostics are not causal. Tests use synthetic media, not production jewellery footage. Install by copying this folder to the agent's supported skills directory; discovery not tested. Run tests with `python -m unittest -v`.

## v0.3
Added intelligence.py and test_intelligence.py: scene/black/audio inspection, normalized JSON analytics import, concept comparisons and read-only Resolve discovery. See HANDOFF.md for current limitations.

## Latest local workflow implementation

See [HANDOFF.md](HANDOFF.md) for the current implementation and test evidence. The previous sections describe the original archive. The updated local core adds constant-speed edits, colour and gain controls, fades, selectable SRT captions, a review workflow with peak correction, and an exercised HyperFrames adapter. Provider reads and the experiment journal share the existing SQLite database alongside the original normalized observations.
