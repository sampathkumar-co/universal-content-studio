# v0.7 optimization benchmark

Tested source commit: `5e743f0d3990676f5e2086129cb404855d538bb9`. Detailed measurements are in [BEFORE-AFTER.json](BEFORE-AFTER.json).

The native H.264 export now tests actual hardware output before selection. For edits of eight seconds or more, auto mode compares the first sample of up to 48 frames with CPU x264. The gates check frame shape and count, decoding, SSIM, size and encode time. A hardware submission or decode failure triggers a whole-job CPU retry. CPU mode skips calibration. Overlap staging stays on CPU so it does not run a separate hardware probe per shot.

The Windows host initialized QSV. NVENC and AMF failed initialization here. The railway sample passed SSIM at 0.981634 and encoded in 0.720 s against 1.845 s for x264. It used 837,232 bytes versus 542,629, exceeding the 150% size gate. Auto returned the same output size and frame count as the explicit CPU export, and took 4.601 s longer with calibration. The 232-frame documentary overlap also retained CPU because the Quick Sync sample took 0.382 s versus 0.336 s. These targeted cases show why a faster isolated benchmark does not imply a faster or better export. See BEFORE-AFTER.json for measurements.

The previous standalone 1080p encoder benchmark measured peak working sets of 332.2–332.5 MB for CPU and 165.0–168.0 MB for QSV. The v0.7 targeted export measurements do not include a new memory trace. SSIM compares decoded samples against x264 and can miss creative or localized defects.

The four-second portrait product test preserved the floor and camera surroundings at the side of the frame. The subject was smaller and the added letterboxing was conspicuous in the two-second frame. The preserved framing is appropriate only if the brief needs the surrounding setup. The product and documentary assets were new to the v0.7 render experiments and both were previously available for testing. This is no evidence of a held-out audience result. Required narrative tags now filter candidates before scoring, and a distinct source window wins an otherwise equal brief match.

Motion runs with writable job directories, an existing browser, one render worker and an explicit timeout. Chrome reported GPU subprocess exits, cache sharing errors and a fatal startup failure in software mode. Installed headless shell also timed out in the guarded wrapper. There is no v0.7 animated output from this host.

On the same local product file, first inspection took 1.536 s and a cache hit took 0.022 s. Reuse is keyed to media content and tool identity. The reference profile cache also keys on shot boundaries and the installed OpenCV distribution version. OpenCV is optional, and reference profiling was not repeated here. The task routes load specific references. No comparable model token telemetry was available. The shorter path through the instructions is not a measured token saving.

All 35 local Windows regression tests passed, including 31 carried forward. They cover native edits, overlap frames, audio stems and ducking, CPU fallback behavior under simulated hardware failure, framing and scoped cache reuse. No new dependencies or licensing changes to upstream code were introduced.
