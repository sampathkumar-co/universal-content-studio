# Research continuation — real-footage comparisons

This is an experiment report. The Agent Skill, installed copies, and upstream repositories were left unchanged. Experiments worked from source clones, existing licensed media, and the staged Windows CPU toolchain.

## Main decisions

| Question | Result | Decision |
| --- | --- | --- |
| Can technical measurements rank shots for a brief? | No evidence of reliable editorial ranking in this set. Shotpilot's steadiness method had mean NDCG@3 of **0.618**, chronological selection **0.554**, and the combined sharpness/exposure/steadiness proxy **0.517**. All picked the highest-rated window first on **1 of 4** briefs. | Use these measurements for exclusion and diagnostics, with semantic or brief-specific ranking as a separately evaluated stage. |
| Should FFmpeg scene detection be replaced now? | FFmpeg at 0.35, PySceneDetect Content and PySceneDetect Adaptive all found **3/3** constructed cuts at the exact frames without extra detections on the continuous footage. In this short run FFmpeg was fastest. | Keep FFmpeg as the default until delayed transitions, whip pans, near-duplicate shots and flashes provide evidence for another detector. |
| What improves portrait reframing? | Fixed center retained 95% of the screen-right face on **0/8** sampled frames. A manually specified screen-right region achieved **8/8**. Whole-frame YuNet found **0/8** right faces at the sampled instants, while the three-region variant found **8/8** and preserved the right face without switching to fit on those samples. | Prefer explicit subject intent, confidence and a shot-aware fallback. Use the tiled result as a small positive control. Do not infer a person’s identity or active-speaker status from boxes. |
| How should different content be graded to a reference? | OpenKatana lift/gamma/gain recovered injected exposure/contrast/saturation changes better on **all three** same-shot holdouts. Cross-content matching made both beats closer in luminance but visibly pushed gold toward cooler brown/blue in the first and orange in the second, with a magenta cast on the hand. | Allow LGG as a proposed grade for compatible content. Protect material and skin appearance. Block global style transfer from automatically applying across unrelated subjects. |

## Corpus and independence

The experiment uses four original shots from the previous research corpus: stock jewellery, a wide product demonstration, a silent talking head, and the credited cinematic footage. The research author wrote brief-specific ordinal labels before running predictors, using chronological stills. Those labels are independent of algorithm output, but there was one reviewer and no blinded panel. Eight points from one presenter clip test only horizontal retention. There is no controlled comparison of Telugu comedic performance, continuous gaze, full-body preservation, or lip sync in this follow-up. No paid APIs, model-generation calls, uploads, or downloads of unrelated media occurred.

### Shot ranking and cut detection

The ranking harness evaluated 16 preselected windows. The score combines ordinal ranks for Laplacian sharpness (45%), near-black/near-white exposure (25%), and Shotpilot camera smoothness (30%). These are deliberately generic measurements, not a fitted editorial model. Shotpilot’s pinned `pipeline/motion.py::_estimate_pair` and `pipeline/segments.py::smoothness_score` ran on six-frame-per-second proxies. The low sample rate and merged global movement can confuse handheld camera shake with motivated movement. The chronological challenger is a meaningful baseline here, because coherent source order can reveal an action the quality features miss. The sustained jewellery wrist reveal and product-hand demonstration are examples where subject evidence matters more than sharpness or smoothness alone.

The cut detector comparison used four two-second real windows assembled at frames **50, 100 and 150**, and a second continuous ten-second jewellery take. The search tolerance was ±2 frames. FFmpeg, ContentDetector and AdaptiveDetector registered all three constructed cuts and no extras on the continuous take. The detectors were not tested against fades or same-scene jump cuts.

Evidence: [predeclared labels](predeclared-labels.json), [ranking measurements](shot-ranking.json), [cut detection](scene-detection.json).

### Reframing and editorial tradeoffs

The product-presentation test required the screen-right presenter in the hero version, and both presenters in the conversation version. The measurement checked the fraction of manually marked face width visible. The crop covered only 304/960 of frame width, which made it impossible to keep both separated faces in a uniform crop. Fit preserved both at 8/8 sampled frames, at the cost of small subjects and large empty space. The guided crop and tiled face methods supported the hero edit, but they missed the left presenter by design. The guide was specified from the first frame and the tile regions were chosen for this shot. This is no evidence of automatic subject discovery on arbitrary footage. The tiles and one-second samples cannot establish smoothness or face containment across all frames. Review the contents of the crop, especially product and hand gestures, before choosing it despite a passing face measure.

Evidence: [manual bounds](predeclared-reframe.json), [whole-frame metrics](reframe.json), [tiled metrics](reframe-tiled.json), [guided hero crop](region_fit_prior-contact.jpg), [tiled hero crop](tiled-face_or_fit-contact.jpg), [two-person fit](fit-contact.jpg). YuNet CPU used the OpenCV 4.x static-shape weight, SHA-256 `8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4`. [OpenCV Zoo model files and terms](https://github.com/opencv/opencv_zoo/tree/48b10fa505aeb51fbd127fc60a5c660040e823b7/models/face_detection_yunet) · [weight hash](https://huggingface.co/opencv/opencv_zoo/blob/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx)

### Reference matching

In the same-shot recovery experiment, three frame pairs calibrated each method and four different frames from each shot were used for scoring against untouched frames.

| Inverse grading on real images | Distorted input RGB MAE | v0.4 EQ proxy | OpenKatana LGG | OpenKatana curves |
| --- | ---: | ---: | ---: | ---: |
| Jewellery | 26.54 | 8.98 | **3.11** | 7.19 |
| Product presentation | 13.08 | 3.75 | **0.67** | 0.78 |
| Talking head | 15.29 | 6.30 | **4.58** | 5.45 |

Higher numerical resemblance is not a product-fidelity guarantee. Cross-content transfer used the actual v0.4 `reference_style.profile/derive` and renderer, plus OpenKatana's LGG preview, to map a cinematic wide-to-detail rhythm onto the jewellery source. On the first beat, the whole-picture luminance gap fell from 0.295 ungraded, through 0.175 on the v0.4 render, to 0.005 in the LGG preview. That preview also changed central-zone RGB values by a mean 64.97 levels. The centre rectangle is not a product segmentation mask. Human viewing of the sampled comparison showed the strong cast. The v0.4 output preserved the shot rhythm and moderated exposure, and the result remains a coarse cadence and tone match. No title, motion choreography or soundtrack reconstruction was demonstrated.

Evidence: [held-out recovery](reference-recovery.json), [recovery contact sheet](grade-comparison.jpg), [cross-content measurements](reference-cross-content.json), [cross-content side by side](cross-content-review.jpg), [actual v0.4 reference render](v04-cross-content.mp4).

## Fresh-clone manifest finding

The original release commit `aacdaf08254638fe9c0004e277bfe7d93d081332` matches all **54** files named in its manifest. Cloned HEAD `e85aae8e8327a6d90a9bb0eb23a4c1b9f1c8acd0` changes the nested skill README and has **one mismatch** in Git-object bytes. This reproduces a repository manifest defect at that particular commit independent of Windows EOL handling. The published ZIP and original commit remain the known verified version. Repair and publish a refreshed manifest only during an implementation pass. [Git-object receipt](cloned-baseline-manifest.json)

## Recovered source checkouts

The [batch clone receipt](../CONTINUATION-CLONE-RECEIPTS.txt), [canonical OpenTimelineIO receipt](../OTIO-CLONE-RECEIPT.txt) and [canonical SmartCut receipt](../SMARTCUT-CLONE-RECEIPT.txt) record the checkout commits. The former student-kit URL now resolves to Herk Edit Kit. Its pinned checkout passed [11 of 11 Node tests](herk-test-log.txt). Param141's `bridge/operations.py` uses `DeleteClips` before `AppendToTimeline` for its replacement path and attempts recovery on append failure. Its own source notes that grades and Fusion cannot be preserved by that operation. Live execution remains pending. PaddleVideo contains both the TransNetV2 backbone and partitioner, and still needs a compatible runtime and verified weights for a comparison. [Param141 bridge source](https://github.com/Param141/davinci-resolve-ai-bridge/blob/51233694adf31ef0abf1b92da575993e16599a85/bridge/operations.py#L929-L943) · [PaddleVideo backbone](https://github.com/PaddlePaddle/PaddleVideo/blob/18afeb51827c5bb12cc69a79fffef33b1a23fb25/paddlevideo/modeling/backbones/transnetv2.py) · [PaddleVideo partitioner](https://github.com/PaddlePaddle/PaddleVideo/blob/18afeb51827c5bb12cc69a79fffef33b1a23fb25/paddlevideo/modeling/framework/partitioners/transnetv2_partitioner.py)

## Reproduction and remaining scope

Run the four Python probes in this directory from the workspace root with Python 3.12, NumPy 2.2.6, OpenCV 4.12.0.88 and FFmpeg 9.1 on PATH. Use the pinned clones in the accompanying receipt and the previously staged model file under `work/ucs-audit/continuation/yunet.onnx`. First run `compare_footage.py`. Run the reframing probe both with and without `--tiled`. The script writes measurements, previews and research contact sheets only. The lightweight CPU results on Windows 10 do not verify Windows 11, RTX 2050, a live Resolve conform, or the current Cutscene POSIX reference pipeline. There was no testable agent token A/B here.

Media credits: [Lara Jameson jewellery source](https://www.pexels.com/video/person-wearing-a-gold-bangles-8844368/), [Pavel Danilyuk product source](https://www.pexels.com/video/a-woman-and-a-man-giving-a-presentation-8005480/), [ANTONI SHKRABA production presenter](https://www.pexels.com/video/woman-looking-at-camera-and-speaking-8135208/), under the [Pexels License](https://www.pexels.com/license/). Cinematic reference [Tears of Steel](https://commons.wikimedia.org/wiki/File:Tears_of_Steel_1080p.webm), © Blender Foundation | mango.blender.org, [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/). Derivatives use trimming, rescaling, grading and comparison annotations.
