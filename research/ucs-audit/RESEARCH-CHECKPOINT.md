# Research checkpoint

## Full-clip and held-out pass

The [follow-up report](held-out/HELD-OUT-REPORT.md) records 710 decoded frames, six held-out ranking briefs built from four productions, reference-colour experiments and visual previews. It includes the exact media hashes, code used, labels and per-frame traces. Crop/fit switches, brief-dependent ranking and inset-frame colour fitting remain the priority failure modes. The available Windows 10 workstation could not run Cutscene on POSIX. No integration was started.

## Latest continuation

The blocked clones were recovered using the canonical repositories. Read the [real-footage continuation report](real-footage/CONTINUATION-REPORT.md) for methods, limits and linked measurements. Acquisition is recorded in the [batch clone receipt](CONTINUATION-CLONE-RECEIPTS.txt), [canonical OpenTimelineIO receipt](OTIO-CLONE-RECEIPT.txt) and [canonical SmartCut receipt](SMARTCUT-CLONE-RECEIPT.txt). The obsolete OpenTimelineIO path in the batch receipt is superseded by the canonical receipt. The earlier unresolved SenseVoice lead was cloned as `QwenAudio/SenseVoice`. The Herk checkout passed [all 11 Node tests](real-footage/herk-test-log.txt). The Param141 and PaddleVideo checkouts were source-reviewed. A live Resolve session and the PaddleVideo model runtime were unavailable for this continuation.

Shot ranking, cut detection, portrait reframing and reference-colour comparisons ran on real footage. The [fresh-clone manifest comparison](real-footage/cloned-baseline-manifest.json) distinguishes the verified original release Git objects from the stale README hash on the newer branch snapshot. The baseline skill and remote repositories were left unchanged.

Next evidence still needed includes blinded held-out footage, full-frame-sequence reframing checks, Cutscene in an isolated POSIX runtime, a live Resolve conform, target Windows 11/RTX 2050 profiling and actual agent token measurements. The sections below preserve the earlier checkpoint and its evidence trail.

## Resume here

The v0.4 baseline hash is `aacdaf08254638fe9c0004e277bfe7d93d081332`. Its 57 remote file IDs match. The extracted ZIP is at `work/release-v04-verify/universal-content-studio`. The audit harness wrote its disposable experiments to `work/ucs-audit/experiments`, with source inputs unchanged in `work/phase8/media` and prior render folders. Keep data relative to the workspace root when rerunning the harness. The previous build reports and benchmark JSON remain in the skill release folder.

| Checkout | Commit | Acquisition |
| --- | --- | --- |
| claude-video-editing-god-mode | 45b6518b1a221e3564787304555c15adcf602f48 | Existing local clone |
| hyperframes | cbd684ee73f2d182aa18659bffe5d449bb2e3b33 | Existing local clone |
| video-agent | cc00d2815869cbf2d708426a5082612f0c3b4dbf | Existing local clone |
| video-editing | 8b633c2d698410e523f95335aa6433766264cc7f | Existing local clone |
| resolve-creative-editor-mcp | 4c49f6f2f8140e07a6cf546681ba72c6bfc44a2a | Existing local clone |
| openmotion | 8f550c3a371f972ac4987dd47ed0456ebde275cf | Existing local clone |
| OpenKatana | 3f8237979c52585725fe597894426c18ed1c7347 | Existing local clone |
| cutscene | f1b011dd253f25dcd2048ab1198321e6c3de7fa5 | Existing local clone |
| chaojifeng-video-content-creator | 3a2c236f834961927477bd6c9de0f5c0bb68e591 | Existing local clone |
| marketingskills | 90606af73c0848bc7d86e011a2e305c83961e0b3 | Existing local clone |
| shotpilot | 25fbd0b1afaef980814b473dafdd5d7a67e15900 | Existing local clone |
| nateherkai/herk-edit-kit | 10511e5af86fc47756ea89803b397422e2d89284 | GitHub branch comparison |
| Param141/davinci-resolve-ai-bridge | 51233694adf31ef0abf1b92da575993e16599a85 | GitHub branch comparison |
| Breakthrough/PySceneDetect | 30337dd07c3ae399def2d685e3bff3c5c26518b8 | GitHub branch comparison |
| GuanYixuan/pyJianYingDraft | 1e228479dda361e312e85f6037002346cf6dca9a | GitHub branch comparison |
| FunAudioLLM/SenseVoice | unresolved | GitHub branch comparison |
| PaddlePaddle/PaddleVideo | 18afeb51827c5bb12cc69a79fffef33b1a23fb25 | GitHub branch comparison |

## Evidence saved

- [Remote blob verification](remote-blob-verification.json) and [fresh install](install-and-tool-probes.txt).
- [Pinned source blobs and Herk fixture result](pinned-source-evidence.json), [line ending reproduction and context proxy](validation-metrics.json).
- [Test log](experiment-log.txt), [functional measurements](functional-evidence.json), [reframe stills](reframe-stills.jpg), [functional harness](reproduce-functional-probes.py).
- [Capability matrix](CAPABILITY-MATRIX.md) with exact files and evidence grades. Retain artifacts from these completed checks instead of running them again.
- No paid calls or changes to the skill or upstream repositories.

## Earlier experiment queue

1. Complete blocked clones for Herk, Param141, PySceneDetect, PaddleVideo, pyJianYingDraft, SenseVoice and the alternative leads that survive triage. Also obtain the baseline via a normal Git clone. The previous automatic approval review skipped the clone batch when usage was exhausted. Use the pins above on resume if available and record any changed HEAD separately.
2. Run POSIX Cutscene reference fixtures in an available isolated POSIX environment. Validate `match_values` against known misses and camera/caption labels before debating a Windows port. Never replace safe POSIX flags with no-ops. Test overlap, frame/track fidelity and colour on licensed media.
3. Test Windows 11/RTX 2050 and installed Resolve Free/Studio plus Claude Code. Verify install from Git with LF/CRLF settings. Check bridge operation behavior on a disposable project and confirm any version-gated claims from vendor documentation.
4. Add blinded, licensed held-out annotated footage. Compare crop decisions, shot ranking, reference and audio quality. Capture actual agent token usage as described in the acceptance plan. Technical test receipts alone cannot reproduce the external Claude score.
