# Editing decisions

Break the brief into beats with a purpose, such as establishing location, demonstrating the clasp, or showing a reaction. Inspect a small sheet of source frames and verify motion and speech around promising windows. Record observed tags for each candidate. Keep contradictory requirements visible, such as a close-up that loses the other speaker. Refresh the tags if the brief changes or the source frames fail to cover the action.

## Choose shots

Run `python edit_assist.py shortlist candidates.json shortlist.json --technical`. Supply `weights` for the requirements of one beat, `limit` for the maximum returned, and `candidates` with unique `id`, `tags`, `file`, `start` and `end`. Use `weights` only for features you can verify in the source. The result exposes exact matched and missing requirements. Shotpilot reports motion roughness and how often global tracking fails. Focus and extreme luminance are additional diagnostics. Check handheld and deliberately moving shots by playback. Select and order the final shots using the narrative and audio, including the frames before and after each cut.

## Reframe portraits

Add a `framing` object to a clip in a normal cut plan. Use `{"mode":"face","hint":0.67,"scan_cuts":true}` for a priority subject near 67% of the source width. Run `python edit_assist.py frame plan.json evidence.json --model PATH/TO/yunet.onnx --cache inspections.db`. Supply a trusted local YuNet weight compatible with the installed optional OpenCV runtime. The helper resets at detected cuts and chooses a stable shot-wide crop when enough detections fit. A brief can explicitly request `{"mode":"region","anchor":0.8}` for a non-face product or action. Anchor 0 is the leftmost crop and 1 is the rightmost. Use `{"mode":"fit"}` for graphics, wide establishes, or separated participants. Review the cut candidates, screen text, hands and products. Fix any missed cut by making separate source ranges with their own framing hints. Use `evidence.json`'s `plan` object as the render plan.

Use `"coverage":0.5` in a face or region request to retain at least half the source width. The result can have modest letterboxing and makes room for gestures or a second product. Cut scans flag likely hard cuts. Review dissolves and content changes independently.

## Qualify a reference grade

Run `python grade_assist.py job.json report.json lut.json`. Supply `source` and `reference` objects with `file`, `start`, `end` and a normalized `region` array `[left, top, right, bottom]`. Select comparable visible content and mark one or more source regions in `protected`, such as skin, a neutral surface and a brand colour. Avoid graphics and letterbox areas in calibration. The helper fits OpenKatana lift/gamma/gain on the initial samples and tests progressively milder candidates on withheld samples. It measures luminance improvement and guardrails for protected-region chroma, exposure and clipping. If a candidate passes, attach the local LUT with `grade_lut` on the shot. Review the actual render at colour-sensitive moments and use the original grade if the change changes the product or mood. A reported identity decision keeps the original picture.

## Review and delivery

Review the opening, each transition, the longest speech beat and the final frame. Check the title and subtitles on the target aspect ratio. Listen across scene joins and inspect measured clipping and loudness. Use `review_render.py` to extract targeted frames and audio. Compare the proposed correction against the same brief and keep the earlier render to make reversal easy. Read the finishing reference only for tasks that need professional timeline interchange, masking, transitions or Telugu delivery.
