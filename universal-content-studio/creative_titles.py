"""Render bounded editorial title graphics with a trusted local HyperFrames runtime."""
import argparse
from html import escape
import json
from pathlib import Path
import shutil

from audio_finish import setting
from creative_plan import TITLES
from studio import hyperframes, probe

PALETTES = {
    "editorial": ("#f4e4c7", "#d8a76b", "Georgia, serif", 1),
    "documentary": ("#fcf7ed", "#edb155", "Arial, sans-serif", .84),
    "product": ("#eef5f6", "#9cddd0", "Arial, sans-serif", .92),
}
POSITIONS = {"top": "top:11%", "bottom": "bottom:14%"}


def title_text(value, limit):
    if not isinstance(value, str) or len(value) > limit or any(ord(ch) < 32 for ch in value):
        raise ValueError(f"Title field must have up to {limit} visible characters")
    return escape(value)


def markup(lines, width, height, seconds, motion):
    sections, animations, end = [], [], 0
    for i, row in enumerate(lines):
        style, position = row.get("style", "editorial"), row.get("position", "bottom")
        if style not in TITLES or position not in POSITIONS:
            raise ValueError("Use a known title family and safe position")
        t = setting(row.get("start", 0), end, seconds, "title start")
        length = setting(row["length"], 1.2, seconds - t, "title duration")
        end = t + length
        text = title_text(row["title"], 55)
        if not text.strip():
            raise ValueError("Provide a readable title")
        kicker = title_text(row.get("kicker", ""), 36)
        sub = title_text(row.get("subtitle", ""), 58)
        foreground, accent, face, scale = PALETTES[style]
        size = round(min(width / 8.8, height / 9.7) * scale)
        placement = POSITIONS[position]
        if height > width:
            placement = "bottom:31%" if position == "bottom" else "top:15%"
        section = (
            f'<section id="title{i}" class="clip title-slot" data-start="{t}" '
            f'data-duration="{length}" data-track-index="1"><div class="title" style="{placement};'
            f'--accent:{accent};--foreground:{foreground};--display:{face};--title-size:{size}px">'
            f'<span class="rail"></span>{f"<p class=kicker>{kicker}</p>" if kicker else ""}'
            f'<h1>{text}</h1>{f"<p class=subtitle>{sub}</p>" if sub else ""}</div></section>'
        )
        sections.append(section)
        if motion:
            animations.extend([
                f"tl.fromTo('#title{i} .title',{{autoAlpha:0,y:12}},"
                f"{{autoAlpha:1,y:0,duration:.42,ease:'power2.out'}},{t});",
                f"tl.fromTo('#title{i} .rail',{{scaleX:0}},"
                f"{{scaleX:1,duration:.45,ease:'power2.out'}},{t+.05});",
                f"tl.to('#title{i} .title',{{autoAlpha:0,duration:.22,ease:'power1.in'}},{end-.22});",
            ])
    return f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'self' data: blob:; script-src 'self' 'unsafe-inline'; style-src 'unsafe-inline'; media-src 'self' blob:">
<title>Editorial titles</title><script src="./gsap.min.js"></script>
<style>
* {{box-sizing:border-box}}
html,body {{margin:0;background:#111;width:100%;height:100%;overflow:hidden}}
#scene {{position:relative;width:{width}px;height:{height}px;overflow:hidden}}
#picture {{position:absolute;inset:0;width:100%;height:100%;object-fit:contain}}
.title-slot {{position:absolute;inset:0;pointer-events:none}}
.title {{position:absolute;left:8%;width:84%;padding:4% 6% 4% 4%;color:var(--foreground);
background:linear-gradient(97deg,rgba(12,14,15,.94) 0%,rgba(12,14,15,.79) 72%,rgba(12,14,15,0) 100%) }}
.title h1 {{font:700 var(--title-size)/1.01 var(--display);margin:.14em 0 .08em;overflow-wrap:break-word}}
.title p {{font:500 {round(width*.035)}px/1.22 Arial,sans-serif;margin:.42em 0 .15em}}
.title .kicker {{font-weight:700;letter-spacing:.15em;color:var(--accent);text-transform:uppercase}}
.rail {{display:block;height:2px;width:17%;background:var(--accent);transform-origin:left}}
</style></head><body>
<main id="scene" data-composition-id="editorial" data-start="0" data-duration="{seconds}"
data-width="{width}" data-height="{height}">
<video class="clip" id="picture" src="./picture.mp4" muted playsinline data-start="0"
       data-duration="{seconds}" data-track-index="0"></video>
{''.join(sections)}
</main><script>
const tl=gsap.timeline({{paused:true}});
{''.join(animations)}
window.__timelines={{editorial:tl}};
</script></body></html>'''


def prepare(picture, titles, project, gsap, motion=True):
    picture = Path(picture).resolve(strict=True)
    gsap = Path(gsap).resolve(strict=True)
    if picture.suffix.lower() != ".mp4" or gsap.name != "gsap.min.js":
        raise ValueError("Use a local edited MP4 and an audited local GSAP distribution")
    video = next(s for s in probe(picture)["streams"] if s["codec_type"] == "video")
    width, height, seconds = video["width"], video["height"], float(video["duration"])
    if not 1 <= len(titles) <= 6 or not 180 <= width <= 3840:
        raise ValueError("Provide 1–6 titles on a supported picture")
    page = markup(titles, width, height, seconds, motion)
    project = Path(project).resolve()
    project.mkdir(exist_ok=False)
    shutil.copyfile(picture, project / "picture.mp4")
    shutil.copyfile(gsap, project / "gsap.min.js")
    (project / "index.html").write_text(page, encoding="utf-8")
    fps = video["avg_frame_rate"].split("/")
    rate = int(fps[0]) / int(fps[1])
    return rate if rate in (24, 25, 30, 60) else 30


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("picture", type=Path)
    parser.add_argument("titles", type=Path)
    parser.add_argument("project", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--runtime", type=Path, required=True)
    parser.add_argument("--gsap", type=Path, required=True)
    parser.add_argument("--static", action="store_true")
    args = parser.parse_args()
    titles = json.loads(args.titles.read_text(encoding="utf-8-sig"))
    fps = prepare(args.picture, titles, args.project, args.gsap, not args.static)
    print(json.dumps(hyperframes(args.project, args.output, runtime=args.runtime, fps=int(fps)), indent=2))


if __name__ == "__main__":
    main()
