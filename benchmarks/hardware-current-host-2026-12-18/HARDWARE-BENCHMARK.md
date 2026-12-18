# Hardware benchmark — current computer

## Machine identified locally

- Windows 10 Pro 22H2, build 19045, 64-bit. **Not Windows 11.**
- Intel Core i3-8100 at 3.60 GHz, 4 cores / 4 logical processors.
- Intel UHD Graphics 630, driver 31.0.101.2140. DxDiag: 128 MB dedicated and 4,057 MB shared graphics memory (4,185 MB budget). Integrated UMA, not 4 GB discrete VRAM.
- 8 GB RAM; 2.3 GB free at initial inspection (71% in use).
- C: at final inventory: 384.6 GiB free, 91.8 GiB used.

## Local media software

| Tool | Detected | Notes |
|---|---|---|
| Python | 3.12.16 | Codex-bundled; not ordinary PATH Python. NumPy/Pillow available; OpenCV/PyTorch/pytest absent. |
| FFmpeg / FFprobe | 9.1 | Existing local build, off PATH. CPU x264 and QSV compiled. Only Intel QSV tested; no NVIDIA/AMD GPU detected. |
| Node | 24.19.0 | Local. |
| Chrome | 159.0.8154.60 | Installed. |
| HyperFrames | 0.10.46 | Project-local; browser check stalled before render. |
| Resolve / CapCut | Absent | Neither installed nor run. |
| Claude Code CLI | Absent | Live discovery unavailable. |
| Codex CLI | Present | No additional model invocation for discovery. |

## Encoder measurements

A 35.848 s real 1080p VP9 train clip was scaled and H.264 encoded. Intel QSV initialized and wrote valid files. Two runs each at 1080p; one optional QSV 4K upscale.

| Render | Wall | Process CPU | Avg CPU (4 logical) | Peak RAM | Shared GPU memory | Output |
|---|---:|---:|---:|---:|---:|---:|
| CPU H.264 1080p #1 | 19.574 s | 54.406 s | 69.5% | 332.5 MB | — | 15.85 MB |
| CPU H.264 1080p #2 | 19.151 s | 48.719 s | 63.6% | 332.2 MB | — | 15.85 MB |
| QSV H.264 1080p #1 | 10.929 s | 15.844 s | 36.2% | 168.0 MB | 71.4 MB | 17.32 MB |
| QSV H.264 1080p #2 | 13.332 s | 20.688 s | 38.8% | 165.0 MB | 68.4 MB | 17.32 MB |
| QSV H.264 4K upscale | 32.145 s | 32.281 s | 25.1% | 369.2 MB | 240.5 MB | 47.34 MB |

1080p median: CPU 19.36 s, QSV 12.13 s (1.60× faster in these runs). QSV files were larger; no perceptual quality test was done. The 4K job upscaled a 1080p source and does not qualify native 4K picture. No CPU 4K run. Per-engine GPU utilization counters returned no samples; shared-memory counters did sample the QSV PID.

## Native workflow timing

| Case | v0.4 picture + common finish | v0.6 picture + common finish |
|---|---:|---:|
| Espresso, 285 frames at 24 fps | 2.815 s + 1.602 s mix | 7.609 s + 1.664 s mix |
| Railway, 300 frames at 24 fps | 5.241 s + 1.440 s mix | 5.302 s + 1.490 s mix |

The four short one-shot cases took 1.23–4.44 s/video. All creative outputs used the skill's default CPU `libx264`; separate QSV tests do not imply automatic QSV in the renderer.

No FFmpeg render crashed or ran out of memory. Interactive responsiveness, transient temp peak, Windows 11, RTX/NVENC, Resolve and GPU engine utilization are unverified.
