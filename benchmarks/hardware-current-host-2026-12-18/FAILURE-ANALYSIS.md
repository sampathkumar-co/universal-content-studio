# Failure and limitation analysis

1. **HyperFrames did not render.** Package 0.10.46 and Chrome 159 were present. The first run's cache hit a restricted-profile permission error. Redirecting `HYPERFRAMES_CACHE_DIR` into the writable benchmark directory removed that error. The next run chose software browser mode, remained at “Chrome is still starting,” then exited before check/render. The skill's check gate was not bypassed.
2. **Target hardware absent.** This is Windows 10 Pro 22H2, i3-8100 and UHD 630 (128 MB dedicated/4,057 MB shared), not Windows 11 / RTX 2050. No remote system was accessed. NVENC not benchmarked.
3. **Vision deps absent.** OpenCV, Torch and pytest absent from active Python. Tracking/masking not run; no dependency installation/network attempt.
4. **Talking-head input is silent.** It cannot test speech, captions, intelligibility or lip-sync.
5. **Insufficient real footage.** There is no Telugu comedy, fast-paced reel, close product demo, distinct reference pair or live social analytics. Those categories are unverified.
6. **Review limits.** Four sampled frames per output were viewed; no full-playback human reviewer. Audio input is unsupported in the playback tool. Blind packet has no scores.
7. **Tokens unavailable.** No actual model-token telemetry surfaced.
8. **PATH friction.** Python/FFmpeg existed off standard PATH. Without a process-local FFmpeg PATH, initial tests had six `FileNotFoundError`; after PATH adjustment, 31 passed. Skill doctor was null before that adjustment.
9. **Clone/discovery scope.** Fresh clone was local/offline, not GitHub. No extra agent invocation; Claude Code CLI absent.

No FFmpeg render crashed or exhausted memory. Only failed rendering path was the HyperFrames browser startup.
