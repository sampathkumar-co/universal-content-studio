# Real-footage benchmark

Four real-footage cases were run three times per tool using the same source time, output geometry and frame rate. The standalone comparator was Video Editing's `video_workbench.py render-ffmpeg` from revision `8b633c2d698410e523f95335aa6433766264cc7f`. Both used FFmpeg 9.1 CPU encoding and verified output. These are elapsed workflow times, which include process setup and each tool's validation. Alternating run order reduced ordering effects. A three-run sample supports comparison on this machine only.

| Case | Studio median | Video Editing median | Cold / warm analysis | Studio / baseline pass count |
| --- | ---: | ---: | ---: | ---: |
| Jewellery, 540 × 960 at 30 fps | 4.39 s | 4.58 s | 239.1 / 6.8 ms | 3/3 · 3/3 |
| Headphone presentation, 960 × 540 at 25 fps | 3.75 s | 3.63 s | 198.5 / 5.3 ms | 3/3 · 3/3 |
| Talking head, 540 × 960 at 25 fps | 2.47 s | 2.35 s | 249.0 / 9.0 ms | 3/3 · 3/3 |
| Live-action science-fiction extract, 864 × 360 at 24 fps | 1.76 s | 2.38 s | 212.4 / 6.6 ms | 3/3 · 3/3 |

All 24 outputs met size, rate and a 0.15-second duration tolerance. Studio outputs carried roughly 21 ms of extra container duration in these runs, consistent with AAC packet/priming timing. The comparator matched requested container duration on all four cases. No source hash changed. On these short output files, a warm inspection returned identical evidence in 5.3–9.0 ms versus 198.5–249.0 ms cold. FFmpeg and SQLite commands made zero model calls. Agent token usage during editorial review was unavailable and no cross-agent token savings are claimed. [Raw measurements](results.json)

## Render review and corrections

- **Jewellery.** The opening cut spent time showing the display before the hand action became readable. The revised cut starts on the hands picking up the bangle and follows through to the wrist. A brief fade marks the end. The grade was left neutral to preserve the jewellery colour.
- **Headphone presentation.** The faces and projection were both dark in the first render. A modest brightness and contrast adjustment made the presenters easier to separate from the backdrop. The small product is still difficult to read from this wide shot. A closer source angle would be needed for a sellable demo.
- **Talking head.** Framing kept the head, mic and gestures in view. The stock source is silent. This case exercises picture and duration only and cannot show intelligibility or lip sync.
- **Cinematic and reference.** The extract preserves a wide shot to close-up cut in the source and retains its sound. It reached a sample peak of −9.6 dBFS. The source extract supplies texture and pacing evidence, with no style recreation claim.
- **Motion graphics on real footage.** HyperFrames 0.10.46 rendered the revised jewellery clip with an editable title and contrast gradient. The verified file is silent H.264, 540 × 960, 120 frames at 30 fps. Sampled frames show the bangle stays visible during the title. This is a workflow smoke test with no independent standalone motion comparison.
- **YouTube and Telugu comedy.** A cinematic extract and talking head are partial inputs for a YouTube workflow. No channel-ready video or reliable real Telugu performance was available in these benchmark sources.

The render checks were separate from editing. Review used sampled images, full-file decode, and audio measurements where available. A full listening and motion assessment, independent human blind scoring, and target Windows 11/RTX testing remain open. The jewellery video found locally in Downloads was empty. Public clips were used as substitutes, and the derivative outputs are shipped separately from the skill archive.

## Reproduce

Save the licensed source downloads under the names in [cases.json](cases.json), then run this command from the skill folder with FFmpeg and FFprobe available.

```powershell
python benchmarks/reproduce.py benchmarks/cases.json C:\path\to\media C:\path\to\new-results --standalone C:\path\to\video_workbench.py
```

The bytes can differ if a source offers another transcode. Compare fingerprints in the raw results before comparing times or frame-level measurements.

- `jewellery.mp4` is [Person Wearing a Gold Bangles](https://www.pexels.com/video/person-wearing-a-gold-bangles-8844368/), Lara Jameson.
- `product.mp4` is [A Woman and a Man Giving a Presentation](https://www.pexels.com/video/a-woman-and-a-man-giving-a-presentation-8005480/), Pavel Danilyuk.
- `talking-head.mp4` is [Woman Looking at Camera and Speaking](https://www.pexels.com/video/woman-looking-at-camera-and-speaking-8135208/), ANTONI SHKRABA production. These three clips are under the [Pexels License](https://www.pexels.com/license/).
- `cinematic.webm` is the [360p VP9 transcode](https://upload.wikimedia.org/wikipedia/commons/transcoded/c/cb/Tears_of_Steel_1080p.webm/Tears_of_Steel_1080p.webm.360p.vp9.webm) of [Tears of Steel](https://commons.wikimedia.org/wiki/File:Tears_of_Steel_1080p.webm), © Blender Foundation | mango.blender.org, under [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/). The derived output was trimmed to source 54–60 seconds, resized and encoded as H.264/AAC.
