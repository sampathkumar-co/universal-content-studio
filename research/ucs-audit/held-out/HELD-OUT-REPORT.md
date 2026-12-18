# Real-footage follow-up

This research pass scored 710 decoded frames across two complete clips, tested six ranking briefs on four independent productions and reran reference-colour comparisons on the new footage. The skill and upstream repositories were unchanged. All measurements used local CPU processing.

## Full-clip portrait reframing

The evaluator processed every decoded source frame at 25 fps. The product clip was the existing presenter negative control extended to all 334 frames. The held-out Wikimedia montage supplied 376 frames, including 87 frames with a labeled interview subject. The reviewer marked horizontal face bounds on source stills before running detectors. Interpolation fills the intervals between those anchors. Both the product and interview briefs supplied a coarse subject position from the start. The tiled comparisons used a pinned YuNet weight, full-frame detection, the previous shot-specific tile layout and a general overlapping grid. The hold variant reused the last valid camera position for up to five consecutive missing detections.

| Method | Product priority face ≥95% in an actual crop | Product fit frames | Product layout switches | Interview layout switches across the montage |
| --- | ---: | ---: | ---: | ---: |
| Fixed centre | 0/334 | 0 | 0 | 0 |
| Full-frame YuNet or fit | 32/334 | 302 | 23 | 19 |
| Previous shot-specific tiles or fit | 328/334 | 6 | 10 | 25 |
| General tiles or fit | 293/334 | 41 | 26 | 13 |
| General tiles with five-frame hold | 326/334 | 8 | 6 | 7 |
| Always fit | 0/334 | 334 | 0 | 0 |

All adaptive variants retained the product face across 334 frames when fit counted. Any crop-only score would miss the layout tradeoff. The general grid plus hold cut product switches from 26 to 6 and increased the maximum crop-only pan speed from 0.160 to 0.212 source widths per second. The fit layout preserved both product presenters. The crop layouts all lost the other presenter. The visual comparison shows a stronger product close-up in the cropped panels and small subjects in the fit panel.

The fixed centre and every adaptive method retained the already centred interview subject on 87/87 labeled source frames. The adaptive variants registered peak pans of 1.12–1.15 source widths per second over the whole montage, including cuts, which the current experiment does not distinguish from camera jitter. Visual inspection also showed fixed centre cutting off the outro title and fit preserving it. B-roll and graphics were not scored for composition. A brief-aware, cut-aware choice between crop and fit remains necessary. These clips do not validate automatic speaker choice or subject discovery.

[Full-clip measurements](full-clip-reframe.json) · [Product frame trace](product-frame-trace.csv) · [Interview frame trace](jimmy-frame-trace.csv) · [Product five-way preview](product-reframe-preview.mp4) · [Interview five-way preview](jimmy-reframe-preview.mp4)

## Held-out shot ranking

Four productions supplied 16 distinct candidate windows. Two productions each repeated the four windows with a changed brief. One reviewer graded source-only windows before the predictor run. The feature weights and Shotpilot method were carried over from the preceding experiment.

| Method | Mean NDCG@3 | Best first | Best in top two |
| --- | ---: | ---: | ---: |
| Chronological | 0.5421 | 1/6 | 1/6 |
| Shotpilot steadiness | 0.6202 | 2/6 | 4/6 |
| Sharpness, exposure and steadiness | 0.5690 | 2/6 | 2/6 |

The pair of cycling briefs changed the preferred window from the rider profile to the broad alpine vista. The two street briefs changed it from a legible bus front to a reveal of pedestrians crossing. All three input-agnostic rankers necessarily returned the same order within each of those pairs. Steadiness can help triage footage, and the experiment gives a concrete requirement for the next ranker to respond to brief changes. The repeated briefs share a production, and the assessment had one reviewer.

## Held-out reference colour

Matched-shot recovery used a known FFmpeg exposure, contrast and saturation perturbation. Each test fit on the first three frames and evaluated later withheld frames, excluding a gap frame. The metric is mean absolute RGB error on the central half of the image in each dimension. The v0.4 EQ column reproduces the bounded control calculation used in the preceding comparison. The standalone comparisons run the pinned OpenKatana matching code.

| Production | Distorted | v0.4 EQ proxy | OpenKatana LGG | OpenKatana curves |
| --- | ---: | ---: | ---: | ---: |
| Street traffic | 22.09 | 6.98 | **1.15** | 2.02 |
| Alpine cycling | 16.02 | 10.69 | 1.16 | **1.14** |
| Track racing | 18.62 | **5.29** | 5.55 | 9.04 |
| Inset interview | **14.08** | 49.20 | 54.80 | 32.60 |

The inset interview reverses the earlier recovery result. The generated brightening lifts the original black surround, which changes the footprint returned by the intensity-based content crop. Visual review shows tinted surrounds and skin shifts. A post-hoc control scored the same inset pixels under both calibration approaches. For LGG, error dropped from 44.74 with automatic content-region calibration to 0.68 with a fixed inset. The distorted baseline was 11.65. That controlled result isolates the region-selection failure in this clip.

For unrelated source/reference pairs, the tests measured global luminance, contrast and saturation gaps plus RGB change in hand-marked subject patches. The alpine skyline gained numeric resemblance at the price of a strong yellow cast and darker shadows. The near bus front looked brighter and less contrasty with the v0.4 EQ proxy. Its luminance gap fell from 0.0953 to 0.0167 while the bus patch moved 42.69 RGB levels on average. The interview acquired a cool cast with OpenKatana. The test provides evidence for stable measurement regions and visual subject-colour checks before applying a grade across productions. It covers tone and colour. Cadence, motion, typography and sound reconstruction were outside this comparison.

[Predictions and raw metrics](heldout-ranking-reference.json) · [Perturbation recovery contact sheet](heldout-recovery.jpg) · [Cross-production contact sheet](heldout-transfer.jpg)

## Cutscene runtime and reproduction

No working POSIX runtime was available on the Windows 10 test host. The WSL launcher returned help and exit code 1 when asked to list distributions. On native Windows, the unmodified Cutscene import failed in `safefs.py` because `os.O_DIRECTORY` is unavailable. The pinned checkout is [f1b011d](https://github.com/BryceOB13/cutscene/tree/f1b011dd253f25dcd2048ab1198321e6c3de7fa5). In a POSIX checkout the focused pytest targets are `tests/reference/test_match.py`, `tests/reference/test_measure.py` and the `test_ladder_*.py` family. [Runtime receipt](posix-runtime-check.txt)

Run `full_clip_reframe.py` and `compare_heldout.py` from the workspace root with the existing OpenCV and NumPy dependencies, the pinned source clones and FFmpeg on PATH. The previous experiment holds the [YuNet hash and clone context](../real-footage/CONTINUATION-REPORT.md). The [predeclared input labels](labels.json) and [media download receipt](media-receipt.json) identify the footage. [Media attribution and preview terms](MEDIA-ATTRIBUTION.md).
