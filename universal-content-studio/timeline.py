"""Export editable straight cuts, or import one into an explicitly named Resolve project."""
import argparse
from fractions import Fraction
import json
from pathlib import Path
import xml.etree.ElementTree as ET

from studio import probe


def time_value(value):
    value = Fraction(value)
    return f"{value.numerator}/{value.denominator}s" if value.denominator != 1 else f"{value.numerator}s"


def export(plan, output, *, name=None, cuts_only=False):
    output = Path(output).resolve()
    if output.suffix.lower() != ".fcpxml" or output.exists():
        raise ValueError("Expected a new .fcpxml output")
    width, height = plan.get("size", [1080, 1920])
    fps = plan.get("fps", 30)
    if type(fps) is not int or fps not in (24, 25, 30, 60):
        raise ValueError("Use a supported integer timeline frame rate")
    if any(type(v) is not int or v < 2 or v > 3840 or v % 2 for v in (width, height)):
        raise ValueError("Invalid output dimensions")
    if not 1 <= len(plan["clips"]) <= 100:
        raise ValueError("Expected 1–100 source clips")

    clip_defaults = {"speed": 1, "saturation": 1, "contrast": 1, "brightness": 0,
                     "gain_db": 0, "fade_in": 0, "fade_out": 0}
    dropped = ["captions"] if "captions" in plan else []
    for i, clip in enumerate(plan["clips"], start=1):
        dropped += [f"clip {i} {key}" for key, default in clip_defaults.items()
                    if clip.get(key, default) != default]
    if dropped and not cuts_only:
        raise ValueError("The FCPXML straight-cut export would omit: " + ", ".join(dropped))

    document = ET.Element("fcpxml", version="1.10")
    resources = ET.SubElement(document, "resources")
    ET.SubElement(resources, "format", id="r1", width=str(width), height=str(height),
                  frameDuration=time_value(Fraction(1, fps)))
    library = ET.SubElement(document, "library")
    title = name or output.stem
    event = ET.SubElement(library, "event", name=title)
    project = ET.SubElement(event, "project", name=title)
    sequence = ET.SubElement(project, "sequence", format="r1", tcStart="0s", tcFormat="NDF",
                             audioLayout="stereo", audioRate="48k")
    spine = ET.SubElement(sequence, "spine")
    media = {}
    offset = Fraction(0)
    for clip in plan["clips"]:
        source = Path(clip["file"]).resolve(strict=True)
        if source not in media:
            info = probe(source)
            videos = [stream for stream in info["streams"] if stream["codec_type"] == "video"
                      and not stream.get("disposition", {}).get("attached_pic")]
            audios = [stream for stream in info["streams"] if stream["codec_type"] == "audio"]
            if len(videos) != 1 or len(audios) > 1:
                raise ValueError("Supported sources have one video and at most one audio stream")
            video = videos[0]
            if any("timecode" in stream.get("tags", {}) for stream in info["streams"]) or "timecode" in info["format"].get("tags", {}):
                raise ValueError("Embedded source timecode requires manual conform")
            if info["format"].get("start_time") and Fraction(info["format"]["start_time"]) != 0:
                raise ValueError("Nonzero source start times require manual conform")
            rate = Fraction(video["avg_frame_rate"])
            if rate <= 0:
                raise ValueError("Source must report a frame rate")
            duration = Fraction(video.get("duration", info["format"]["duration"]))
            format_id = f"r{len(media) * 2 + 2}"
            asset_id = f"r{len(media) * 2 + 3}"
            aformat = ET.SubElement(resources, "format", id=format_id, width=str(video["width"]),
                                    height=str(video["height"]), frameDuration=time_value(1 / rate))
            if any(abs(int(sd.get("rotation", 0))) == 90 for sd in video.get("side_data_list", [])):
                aformat.set("width", str(video["height"]))
                aformat.set("height", str(video["width"]))
            asset = ET.SubElement(resources, "asset", id=asset_id, name=source.stem, start="0s",
                                  duration=time_value(duration), format=format_id, hasVideo="1")
            if audios:
                asset.set("hasAudio", "1")
                asset.set("audioSources", "1")
                asset.set("audioChannels", str(audios[0]["channels"]))
                asset.set("audioRate", str(audios[0]["sample_rate"]))
            ET.SubElement(asset, "media-rep", kind="original-media", src=source.as_uri())
            media[source] = (asset_id, duration, rate)

        asset_id, available, source_rate = media[source]
        start, end = (Fraction(str(clip[k])) for k in ("start", "end"))
        if not 0 <= start < end <= available + Fraction(1, 1000):
            raise ValueError("Invalid source bounds")
        source_start = Fraction(round(start * source_rate), source_rate)
        length = Fraction(round((end - source_start) * fps), fps)
        if source_start < 0 or length <= 0 or source_start + length > available + Fraction(1, 1000):
            raise ValueError("Frame rounding leaves too little media. Adjust the source range.")
        ET.SubElement(spine, "asset-clip", ref=asset_id, name=source.stem,
                      offset=time_value(offset), start=time_value(source_start),
                      duration=time_value(length), tcFormat="NDF")
        offset += length
    sequence.set("duration", time_value(offset))
    ET.indent(document)
    data = ET.tostring(document, encoding="utf-8")
    with output.open("xb") as f:
        f.write(b'<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE fcpxml>\n' + data + b"\n")
    return {"file": str(output), "clips": len(plan["clips"]), "duration": time_value(offset),
            "omitted_effects": dropped}


def resolve_import(xml_path, project_name, *, resolve=None):
    xml_path = Path(xml_path).resolve(strict=True)
    if xml_path.suffix.lower() != ".fcpxml" or not xml_path.is_file():
        raise ValueError("Expected a local FCPXML timeline")
    if resolve is None:
        try:
            import DaVinciResolveScript as api
        except ImportError:
            raise RuntimeError("Resolve scripting is unavailable. Import the FCPXML through the Resolve UI.") from None
        resolve = api.scriptapp("Resolve")
    manager = resolve.GetProjectManager() if resolve else None
    project = manager.GetCurrentProject() if manager else None
    if not project or project.GetName() != project_name:
        raise RuntimeError("Open the expected Resolve project before importing")
    name = xml_path.stem
    for index in range(1, project.GetTimelineCount() + 1):
        existing = project.GetTimelineByIndex(index)
        if existing and existing.GetName() == name:
            raise ValueError("A timeline with that name already exists")
    pool = project.GetMediaPool()
    timeline = pool.ImportTimelineFromFile(str(xml_path), {"timelineName": name, "importSourceClips": True})
    if not timeline:
        raise RuntimeError("Resolve did not return an imported timeline")
    return {"project": project_name, "timeline": timeline.GetName(), "video_tracks": timeline.GetTrackCount("video")}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="command", required=True)
    writer = commands.add_parser("export")
    writer.add_argument("plan", type=Path)
    writer.add_argument("output", type=Path)
    writer.add_argument("--cuts-only", action="store_true")
    importer = commands.add_parser("import-resolve")
    importer.add_argument("timeline", type=Path)
    importer.add_argument("--project", required=True)
    args = cli.parse_args()
    if args.command == "export":
        result = export(json.loads(args.plan.read_text(encoding="utf-8-sig")),
                        args.output, cuts_only=args.cuts_only)
    else:
        result = resolve_import(args.timeline, args.project)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
