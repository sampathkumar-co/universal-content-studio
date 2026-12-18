# Universal Content Studio development validation

The upgrade adds brief-aware shortlisting, local Shotpilot diagnostics, cut-aware reframing and guarded OpenKatana colour proposals within the existing Agent Skill. It uses the existing FFmpeg renderer and optional OpenCV/NumPy environment. The comparison uses the original `aacdaf0` release and the integration candidate on identical source assets, creative briefs, output dimensions and frame rate. The original follows the conventional shot order in the benchmark plans. Differences therefore include both editorial selection and framing. The [test harness](reproduce.py) records the actual candidates and parameters. The new assets were previously unseen by the project. [Media credits and terms](MEDIA-ATTRIBUTION.md)

## Visual and editorial comparison

The contact sheets show v0.4 on top and the upgraded edit below. One reviewer inspected the frames, identified the clipped product and tight hand framing, widened both, then reviewed the corrected renders. This is a small, unblinded comparison of five briefs.

| Brief | Visual and editorial result | Seconds to render, v0.4 / upgrade |
| --- | --- | ---: |
| Jewellery ad | Opens on the polishing action instead of waiting through the establishing shot. The close crops make the handwork easier to read, and the middle wide shot supplies workshop context. The closing beat returns to a similar machine angle, so the edit still has limited visual variety. [Baseline](jewellery-baseline.mp4) · [Upgrade](jewellery-upgrade.mp4) · [Stills](jewellery-review.jpg) | 2.70 / 3.26 |
| Product showcase | Opens on both pieces of apparatus, moves to the rotating DSLR and ends with a wide context shot. The revised crop preserves the DSLR. The second shot still loses part of the tape machine, consistent with prioritizing the moving camera. [Baseline](product-baseline.mp4) · [Upgrade](product-upgrade.mp4) · [Stills](product-review.jpg) | 1.49 / 2.53 |
| Cinematic reel | Portrait crops make the surf and diagonal foam pattern the main subject. The source shot order and movement stay the same. The new frame sacrifices some horizontal coastline. The colour shift on the middle shot is subtle; the framing makes the larger visual difference. [Baseline](cinematic-baseline.mp4) · [Upgrade](cinematic-upgrade.mp4) · [Stills](cinematic-review.jpg) | 1.51 / 4.16 |
| Talking head | Preserves the source lower third, establishing context and continuous delivery. The upgrade keeps fit deliberately. The small title and black surround remain visible limitations on a phone. [Baseline](talking-head-baseline.mp4) · [Upgrade](talking-head-upgrade.mp4) · [Stills](talking-head-review.jpg) | 1.82 / 1.83 |
| Documentary | The wider subject crop improves face readability and shows hand gestures in the checked frames. It retains part of the interview setting, while the previous fit leaves more of the background. The speech beat and timing are identical. [Baseline](documentary-baseline.mp4) · [Upgrade](documentary-upgrade.mp4) · [Stills](documentary-review.jpg) | 1.55 / 1.86 |

Transitions used the same hard-cut approach or preserved transitions embedded in the source. The earlier craft hook and the product reveal changed pacing through shot choice. New typography and transition effects were outside these comparisons. Product and cinematic sources were silent. Measured integrated loudness was unchanged in the other pairs at −18.9 LUFS for jewellery, −23.3 LUFS for the talking head and −29.3 LUFS for the documentary. The talking-head and documentary pairs had identical decoded PCM hashes. Independent listening was unavailable in this session. Speech clarity and cut comfort remain unverified.

## New research measurements

Changing the brief switched the shortlist from an apparatus-first shot to a context reveal on the product footage and from handwork to a detail shot on the jewellery footage. The technical ordering stays fixed on each source. The labels came from the reviewer’s observations, so this tests the decision mechanism rather than automatic semantic recognition.

On the three-shot control assembled from new real footage, expected cuts at 2 and 5 seconds were measured at 2.021 and 5.021 seconds. One whole-sequence choice fell back to fit. Splitting on the cuts produced fit, crop and fit, with the middle face staying inside the chosen crop on all 36 detector observations. In the native USDA interview montage, the hard-cut scan found one boundary in the sampled section and did not isolate an earlier dissolve. The actual delivery used fit because it needed the source lower third and market context. [Raw ranking, cut, and colour-guard evidence](new-footage-research.json)

An ocean reference gave the documentary subject a visible-risk cast. The guard rejected all three strengths and preserved the original colour. Even the quarter-strength candidate changed protected chroma by 0.066 against the 0.035 limit, despite improving numerical luminance resemblance. The accepted product and surf grades passed the configured guards on their held-out samples.

Cutscene remains pending. The current Windows workstation has no working Linux runtime and upstream filesystem protection requires POSIX. No changes to Cutscene or the host were made.

## Runtime and release checks

Analysis added 0.01–4.14 seconds per comparison on the Windows 10 CPU test host, excluding the separately timed candidate measurements. The compact ranking receipts ranged from 522 to 2,093 bytes. These paths use zero model calls after tagging. End-to-end agent token counts and a blinded review were unavailable. The output review supports a concrete framing or editorial gain in four examples and deliberate equivalence in the talking-head example. It does not establish general creative quality, live Resolve behavior, or Windows 11/RTX 2050 performance.

The upgraded skill passed 25 automated tests and checksum verification in both disposable skill install layouts. Every delivered MP4 decoded successfully. The [consolidated findings](CONSOLIDATED-FINDINGS.md) cover the original research and explain why the integration uses a small set of reusable algorithms. [Test log](TEST-LOG.txt) · [Original 61-file inventory](prior-research-index.txt)
