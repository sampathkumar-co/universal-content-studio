# Token and execution report

All benchmark render scripts ran locally and made **zero hosted-model/API calls**. This proves those deterministic render/measurement steps did not need model tokens; it does not prove a v0.4/v0.6 agent token reduction.

This Codex session did not expose per-task token counters. Input, cached input, output and reasoning tokens are unavailable; no actual counts are provided. No controlled same-model/effort agent comparison was run. Existing cache tests passed, but cold/warm analysis was not remeasured here.

Measured editing wall times appear in `raw/coffee-evidence.json`, `raw/train-evidence.json`, `raw/cases-evidence.json` and `raw/hardware-metrics.json`. They exclude briefing and review. Espresso v0.6 took longer because it rendered multiple cropped segments and overlaps; train times were similar.

A valid token experiment needs the same model/version, effort, source, brief, cache state and acceptance rubric, with platform counters captured separately for analysis, plan, render review and correction. Never infer token counts from text length.
