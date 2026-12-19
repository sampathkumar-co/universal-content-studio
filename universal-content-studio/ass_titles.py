"""Render planned titles or captions into a local MP4 using FFmpeg/libass."""
import argparse
import json
import math
from pathlib import Path
import re
import shutil
import tempfile

from _editing_algorithms.fontcov import missing
from studio import local_input, media_capabilities, probe, run


def timestamp(value):
    cs = round(value * 100)
    return f"{cs//360000}:{cs//6000%60:02}:{cs//100%60:02}.{cs%100:02}"


def ass_document(cues, width, height, duration, family, font=None):
    if not isinstance(cues, list) or not 1 <= len(cues) <= 200:
        raise ValueError("Provide 1â€“200 caption or title cues")
    if not re.fullmatch(r"[\w -]{1,60}", family):
        raise ValueError("Invalid font family name")
    mx, my = math.ceil(width * .08), math.ceil(height * .15)
    title_size = max(12, round(min(width * .095, height * .071)))
    text_size = max(10, round(min(width * .064, height * .046)))
    content = [
        "[Script Info]", "ScriptType: v4.00+", f"PlayResX: {width}", f"PlayResY: {height}",
        "WrapStyle: 0", "ScaledBorderAndShadow: yes", "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour,"
        " Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline,"
        " Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
    ]
    for label, size, alignment in (("Title", title_size, 5), ("Caption", text_size, 2)):
        content.append(f"Style: {label},{family},{size},&H00FFFFFF,&H00FFFFFF,&H44000000,&H00000000,"
                       f"{-1 if label == 'Title' else 0},0,0,0,100,100,0,0,1,2,0,{alignment},{mx},{mx},{my},1")
    content.extend(["", "[Events]",
                    "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"])
    reading_flags = []
    for index, cue in enumerate(cues):
        start, end = cue["start"], cue["end"]
        if any(type(t) not in (int,float) or not math.isfinite(t) for t in (start,end)) or not 0 <= start < end <= duration + .02 or end-start < .2:
            raise ValueError("Title bounds must use final timeline seconds")
        label = cue.get("style","Caption")
        if label not in {"Title","Caption"}:
            raise ValueError("Choose Title or Caption")
        value = cue["text"]
        if (not isinstance(value, str) or not 1 <= len(value.strip()) <= 110
                or len(value.splitlines()) > 2 or any(ch in value for ch in "\\{}\x00\r")
                or any(ord(ch) < 32 and ch != "\n" for ch in value)):
            raise ValueError("Use plain text up to 110 characters and two authored lines")
        if font is not None:
            absent = missing(font, value)
            if absent is None or absent:
                raise ValueError(f"Unverified '{family}' font coverage at cue {index + 1}: {absent}")
        elif any(ord(ch) > 127 for ch in value):
            raise ValueError("Choose an explicit local font file for multilingual text")
        if len(value.replace("\n","")) / (end-start) > 18:
            reading_flags.append(index + 1)
        fade = cue.get("fade", label == "Title")
        if type(fade) is not bool:
            raise ValueError("fade must be a boolean")
        position = cue.get("position", "center" if label == "Title" else "bottom")
        alignment = {"top": 8, "center": 5, "bottom": 2}
        if position not in alignment:
            raise ValueError("Choose top, center or bottom")
        tags = rf"\an{alignment[position]}"
        if fade and end-start >= .45:
            tags += r"\fad(180,180)"
        animation = "{" + tags + "}"
        text = value.replace("\n",r"\N")
        content.append(f"Dialogue: 0,{timestamp(start)},{timestamp(end)},{label},,0,0,0,,{animation}{text}")
    return "\n".join(content)+"\n", reading_flags


def caption_bounds(width, height, cues, graph, folder):
    """Measure actual libass text extents against a clean black test canvas."""
    last = max(cue["end"] for cue in cues)
    if last > 120 or len(cues) > 60:
        return {"status":"review_required","reason":"caption pass exceeds the local sampling bound"}
    x_min, x_max = math.ceil(width * .08), math.floor(width * .92)
    y_max = math.floor(height * .85)
    log = run(["ffmpeg","-v","info","-nostdin","-hide_banner","-filter_threads","1",
               "-f","lavfi","-i",f"color=black:s={width}x{height}:r=6:d={last+.2}",
               "-vf",graph+",bbox=min_val=85","-an","-f","null","-"],cwd=folder).stderr
    boxes = [(float(t),int(a),int(b),int(bottom)) for t,a,b,bottom in
             re.findall(r"pts_time:([\d.]+) x1:(\d+) x2:(\d+) y1:\d+ y2:(\d+)",log)]
    failed = [{"at":t,"left":a,"right":b,"bottom":bottom} for t,a,b,bottom in boxes
              if a < x_min or b >= x_max or bottom >= y_max]
    missing_cues = [index+1 for index,cue in enumerate(cues)
                    if not any(cue["start"] <= t < cue["end"] for t,*_ in boxes)]
    return {"status":"review_required" if failed or missing_cues else "sampled_safe",
            "sampled_text_frames":len(boxes), "outside_safe_zone":failed[:24],
            "cues_without_visible_sample":missing_cues,
            "limits":"Raster samples at 6 fps. Review readability and line breaks separately."}


def overlay(picture, output, cues, family="Arial", font=None):
    picture, output = Path(picture).resolve(strict=True), Path(output).resolve()
    if output.exists() or output.suffix.lower() != ".mp4":
        raise ValueError("Choose a new MP4 path")
    filters = media_capabilities().get("filters", {})
    if not filters.get("ass"):
        raise RuntimeError("Local captions need an FFmpeg build with libass. See studio.py doctor.")
    meta = probe(picture)
    video = next(s for s in meta["streams"] if s["codec_type"] == "video")
    font = Path(font).resolve(strict=True) if font is not None else None
    if font is not None and (font.suffix.lower() not in {".ttf",".otf"} or font.stat().st_size > 32_000_000):
        raise ValueError("Choose a local single-face TTF or OTF")
    ass, flags = ass_document(cues, video["width"], video["height"],
                              float(video.get("duration",meta["format"]["duration"])), family, font)
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        (work/"titles.ass").write_text(ass,encoding="utf-8")
        font_option = ""
        if font:
            (work/"fonts").mkdir()
            shutil.copyfile(font,work/"fonts"/("face"+font.suffix))
            font_option = ":fontsdir=fonts"
        graph = f"ass=titles.ass{font_option}:shaping=complex"
        safety = (caption_bounds(video["width"],video["height"],cues,graph,work) if filters.get("bbox")
                  else {"status":"review_required","reason":"FFmpeg bbox is unavailable"})
        temporary = work/"titles.mp4"
        run(["ffmpeg","-v","error","-nostdin","-filter_threads","1",*local_input(picture),
             "-vf",graph,"-map","0:v:0","-map","0:a:0?",
             "-c:v","libx264","-threads","2","-pix_fmt","yuv420p","-fps_mode","passthrough","-c:a","copy",str(temporary)],cwd=work)
        run(["ffmpeg","-v","error","-nostdin","-xerror",*local_input(temporary),"-f","null","-"])
        encoded = next(s for s in probe(temporary)["streams"] if s["codec_type"] == "video")
        if video.get("nb_frames") and encoded.get("nb_frames") != video["nb_frames"]:
            raise RuntimeError("Title pass changed the picture frame count")
        with temporary.open("rb") as source, output.open("xb") as destination:
            shutil.copyfileobj(source,destination)
    return {"engine":"ffmpeg_libass", "selected_font":family, "font_coverage_checked":font is not None,
            "fast_reading_cues":flags, "caption_bounds":safety, "safe_margins": {"horizontal":.08,"bottom":.15},
            "review":"Review rendered text shaping and margins at delivery size."}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("picture")
    cli.add_argument("cues", type=Path)
    cli.add_argument("output")
    cli.add_argument("--family",default="Arial")
    cli.add_argument("--font")
    args = cli.parse_args()
    print(json.dumps(overlay(args.picture,args.output,json.loads(args.cues.read_text(encoding="utf-8-sig")),
                             args.family,args.font),indent=2))


if __name__ == "__main__":
    main()
