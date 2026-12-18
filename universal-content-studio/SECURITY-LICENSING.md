# Security, dependencies and commercial-use review

Review date 2026-12-18. This review covers the shipped skill, its declared dependencies, and the media used in the release benchmark.

## Runtime and licensing inventory

| Item | Verified version or scope | Release decision |
| --- | --- | --- |
| Python | Python 3.12.16 tested. The core requires Python 3.11 or newer and uses the standard library, including SQLite. | Use a supported local interpreter. No Python wheels or runtime are bundled. [Python license](https://docs.python.org/3/license.html) |
| FFmpeg and FFprobe | Gyan 9.1 essentials. Publisher archive SHA-256 matches `b9bbbb3acece000cbeec994f856649354e52c773807841e78908374b24d658fd`. The build identifies itself as GPL v3 or later and enables libx264. | External executable. The archive is excluded. Review codec patent obligations for the intended use and jurisdiction before commercial redistribution. [FFmpeg legal guidance](https://ffmpeg.org/legal.html) · [Gyan build information](https://www.gyan.dev/ffmpeg/builds/) |
| HyperFrames | Optional npm package 0.10.46, exact lockfile and npm registry integrity. Apache-2.0 declared. Node 24.19.0 and Chrome 159.0.8154.60 exercised on this host. | Keep the runtime and vendored JS external to the skill. If redistributing runtime files separately, review each component and include applicable license and attribution. [HyperFrames source license](https://github.com/heygen-com/hyperframes/blob/cbd684ee73f2d182aa18659bffe5d449bb2e3b33/LICENSE) |
| GSAP and other vendor content | HyperFrames includes GSAP 3.14.2 and 3.15.0 as vendor assets. The demo used the latter. Its terms sit outside the npm dependency advisory graph. | The package includes neither GSAP nor a browser. Review the standard license before distributing GSAP or enabling a hosted animation product. [GSAP standard terms](https://gsap.com/standard-license/) |
| Video Editing comparator | Source checkout at `8b633c2d698410e523f95335aa6433766264cc7f`, MIT. This Python entry point uses the standard library and the selected local FFmpeg build. | Benchmark-only external checkout. No code copied into the skill. [Video Editing license](https://github.com/gitethanwoo/video-editing/blob/8b633c2d698410e523f95335aa6433766264cc7f/LICENSE) |
| Other shortlisted repos and model weights | Candidate snapshots are described in [SOURCES.md](SOURCES.md). Resolve was unavailable. | Outside the release dependency set. No model, paid package, candidate tool, stock footage, private exports or downloaded runtime is included in the ZIP. |

See [dependency inventory](DEPENDENCIES.json) for lockfile entries, observed Windows installs, and declared license labels. npm reported zero known advisories for the optional motion project's audited dependency graph. The advisory result records the scan scope and date, and does not cover embedded JS, the host browser or native binaries. FFmpeg's release and build configuration were checked against the publisher and [FFmpeg's security page](https://ffmpeg.org/security.html). The static build's full embedded library CVE inventory remains unverified. No broad commercial clearance applies to user media, fonts, likenesses, patents or future integrations.

## Code review and mitigations

| Boundary | Change or verified behaviour | Remaining exposure |
| --- | --- | --- |
| Media input | `studio.local_input` requires a local file and passes only the file protocol to FFmpeg and FFprobe for real inputs. The internally generated concat manifest retains `-safe 1`. Commands use argument vectors and media commands disable stdin. | A local parser can still contain bugs or open other local resources. Use restricted OS isolation for untrusted assets. |
| Originals and outputs | Studio renders to temporary files, verifies decoding before publication, and uses exclusive creation for a new MP4. The benchmark checked source SHA-256 again after each case. | A failed final copy can leave a partial output under the new output name. |
| Analytics | `platform_insights.get_json` accepts only the two intended HTTPS report endpoints, refuses redirects and caps response size. Hidden prompt, no command-line token and no token persistence. | The app requests data through the configured OS trust and proxy settings. Authorized reports and derived SQLite files still contain private data. Live credentials were excluded from the tests. |
| Cache and installation | The cache key uses media SHA-256, tool identity and a measurement version. Tests cover hits, changes and reuse by another local filename. The installer checks file hashes and fails on a conflicting install or linked install path. | Cache databases belong in a trusted writable project directory. Hash manifests detect drift and corruption and have no publisher signature. |
| Motion composition | Use reviewed local projects and the pinned project-local npm lockfile. Installation verified with lifecycle scripts disabled. The skill supplies no hooks and requests no account access for motion renders. | Compositions are executable HTML and JavaScript. Use a controlled browser environment for unknown assets. FFmpeg input restrictions do not apply to HyperFrames. |

The benchmark used CPU-based rendering on Windows 10 22H2 build 19045 with an Intel Core i3-8100. A Windows 11 i5 and RTX 2050 4 GB configuration could not be verified. No GPU-heavy model is required by this package.

## v0.4 optional finishing dependencies

Vision uses Apache-2.0 OpenCV and BSD-licensed NumPy. Telugu voice uses the external CPU ONNX Runtime stack and the pinned Indic Tiny TTS Telugu snapshot. See the verified file hashes in voice_model.lock.json and its [upstream license breakdown](https://huggingface.co/sulabhkatiyar/indic-tiny-tts-telugu/blob/135ea08dcf0ecae4c6df164598e9cc1d3091fbc4/LICENSE.md). Acoustic weights are CC BY 4.0, Vocos is MIT, some optional transliteration tables are CC BY-SA 4.0, and code and data remain separate from the package. Impeccable is a separate pinned npm dependency. The previous npm advisory count covers the HyperFrames lock audited in that pass. It is not a vulnerability scan of v0.4’s new optional stacks. Use clean pinned local checkouts and trusted media for every optional workflow.
