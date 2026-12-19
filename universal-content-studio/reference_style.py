"""Measure reference cadence and colour, then transfer them onto supplied shot ranges."""
import argparse
import json
import math
from pathlib import Path
import statistics
import tempfile

from intelligence import inspect_media
from media_cache import inspect_cached
from object_track import modules
from studio import local_input, probe, render, run


def shot_signature(source, start, end):
    cv2, np = modules()
    if not 0 <= start < end:
        raise ValueError("Invalid shot window")
    # Work at a small fixed scale and frame rate. Remove padding from colour statistics.
    with tempfile.TemporaryDirectory() as scratch:
        path = Path(scratch) / "sample.mp4"
        rate = max(4, math.ceil(4 / (end-start)))
        run(["ffmpeg", "-v", "error", "-nostdin", "-ss", str(start), *local_input(source),
             "-t", str(end-start), "-map", "0:v:0", "-an", "-vf",
             f"scale=256:256:force_original_aspect_ratio=decrease:force_divisible_by=2,fps={rate}",
             "-c:v", "libx264", "-threads", "2", "-pix_fmt", "yuv420p", str(path)])
        capture = cv2.VideoCapture(str(path))
        samples, motion = [], []
        previous = None
        try:
            while True:
                ok, frame = capture.read()
                if not ok:
                    break
                hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                content = gray[round(gray.shape[0]*0.12):round(gray.shape[0]*0.88),
                               round(gray.shape[1]*0.10):round(gray.shape[1]*0.90)]
                sat = hsv[round(gray.shape[0]*0.12):round(gray.shape[0]*0.88),
                          round(gray.shape[1]*0.10):round(gray.shape[1]*0.90), 1]
                samples.append((float(content.mean()/255), float(content.std()/255),
                                float(sat.mean()/255)))
                if previous is not None:
                    motion.append(float(cv2.absdiff(content, previous).mean()/255 * rate))
                previous = content
        finally:
            capture.release()
    if not samples:
        raise ValueError("No frames in shot window")
    measures = [round(statistics.median(column), 4) for column in zip(*samples)]
    return dict(luma=measures[0], luma_spread=measures[1], saturation=measures[2],
                frame_change_per_second=round(statistics.median(motion), 4) if motion else None)


def pacing_profile(path, *, cache=None, start=0.0, end=None, observations=None):
    """Build an editable cadence profile without optional vision or music packages."""
    metrics = inspect_media(path, cache=cache)
    end = min(metrics["duration"], end) if end is not None else metrics["duration"]
    if not 0 <= start < end or end-start > 120:
        raise ValueError("Choose a reference window of up to 120 seconds")
    observations = observations or {}
    allowed = {"composition","typography","transitions","music","emphasis","narrative"}
    if not isinstance(observations, dict) or set(observations) - allowed:
        raise ValueError("Use named reference observation axes")
    for key, values in observations.items():
        if not isinstance(values, list) or len(values) > 30:
            raise ValueError(f"Invalid {key} reference notes")
        for item in values:
            if (not isinstance(item,dict) or type(item.get("at")) not in (int,float)
                    or not start <= item["at"] <= end or not isinstance(item.get("note"),str)
                    or not 1 <= len(item["note"]) <= 240):
                raise ValueError(f"Add timestamped evidence for {key}")
    boundaries = [start]
    for cut in sorted(set(metrics["scene_candidates"])):
        if boundaries[-1]+.28 <= cut <= end-.28:
            boundaries.append(cut)
    boundaries.append(end)
    spans = [round(b-a,4) for a,b in zip(boundaries,boundaries[1:])]
    return {"reference_sha256":metrics["sha256"],"window":[start,end],
            "cut_candidates":boundaries[1:-1],"shot_seconds":spans,
            "median_shot_seconds":statistics.median(spans),
            "cuts_per_minute":round(max(0,len(spans)-1)*60/(end-start),3),
            "audio_volume_full_source":metrics["audio"],"observations":observations,
            "limitations":"Cuts are scene-change candidates. Creative axes are timestamped reviewer observations."}


def profile(path, *, cache=None, start=0.0, end=None):
    path = Path(path).resolve(strict=True)
    metrics = inspect_media(path, cache=cache)
    end = min(metrics["duration"], end) if end is not None else metrics["duration"]
    if not 0 <= start < end or end-start > 120:
        raise ValueError("Choose a reference window of up to 120 seconds")
    boundaries = [start]
    for cut in sorted(set(metrics["scene_candidates"])):
        if boundaries[-1] + 0.28 <= cut <= end - 0.28:
            boundaries.append(cut)
    boundaries.append(end)
    if len(boundaries) > 25:
        raise ValueError("Choose a reference window with at most 24 usable shots")
    def measure(source, digest):
        shots = [dict(start=a, end=b, seconds=round(b-a, 4), **shot_signature(source,a,b))
                 for a, b in zip(boundaries, boundaries[1:])]
        return dict(reference_sha256=digest, shots=shots,
                    limitations="Scene changes and colour are measurements. Motion includes camera and subject changes.")

    if cache is not None:
        from importlib.metadata import PackageNotFoundError, version
        try:
            vision = version("opencv-python-headless")
        except PackageNotFoundError:
            try:
                vision = version("opencv-python")
            except PackageNotFoundError:
                vision = None
        if vision:
            return inspect_cached(path, cache, measure, scope=["reference-profile-v1", boundaries, vision])
    return measure(path, metrics["sha256"])


def derive(profile_result, shots, size, fps):
    reference = profile_result["shots"]
    if len(reference) != len(shots):
        raise ValueError(f"Provide {len(reference)} ordered replacement shot ranges")
    target = []
    evidence = []
    timeline_frames = 0
    for beat, item in zip(reference, shots):
        path = Path(item["file"]).resolve(strict=True)
        start, end = (float(item[key]) for key in ("start", "end"))
        if not 0 <= start < end <= float(probe(path)["format"]["duration"]) + 0.001:
            raise ValueError("Replacement range exceeds the source")
        observed = shot_signature(path,start,end)
        frames = max(1, round(beat["seconds"]*fps))
        speed = (end-start) * fps / frames
        if not 0.5 <= speed <= 2:
            raise ValueError("Replacement needs a different length for this reference beat")
        brightness = max(-0.12, min(0.12, beat["luma"] - observed["luma"]))
        contrast = max(0.82, min(1.18, beat["luma_spread"] / max(0.03, observed["luma_spread"])))
        saturation = max(0.7, min(1.3, beat["saturation"] / max(0.04, observed["saturation"])))
        timeline_frames += frames
        applied = dict(file=str(path),start=start,end=end,speed=round(speed,8),
                       brightness=round(brightness,4),contrast=round(contrast,4),
                       saturation=round(saturation,4))
        target.append(applied)
        evidence.append(dict(reference=beat,replacement=observed,applied=applied))
    return dict(plan=dict(size=size,fps=fps,clips=target), target_frames=timeline_frames,
                evidence=evidence, limits="Matches cadence and approximates tone. Inspect skin and product colour, shot continuity, framing and motion before approval.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("new_report", type=Path)
    parser.add_argument("--cache",type=Path)
    parser.add_argument("--start", type=float, default=0)
    parser.add_argument("--end", type=float)
    parser.add_argument("--replacements", type=Path, help="JSON with size, fps, and ordered clips")
    parser.add_argument("--render", type=Path)
    parser.add_argument("--pacing-only",action="store_true")
    parser.add_argument("--observations",type=Path,help="Timestamped notes for reference axes")
    args = parser.parse_args()
    if args.new_report.exists():
        parser.error("Report must be a new file")
    if args.render and not args.replacements:
        parser.error("--render needs ordered replacement clips")
    observations = json.loads(args.observations.read_text(encoding="utf-8-sig")) if args.observations else None
    if args.pacing_only:
        if args.replacements:
            parser.error("Use the pacing profile in the creative story plan")
        result = pacing_profile(args.reference,cache=args.cache,start=args.start,end=args.end,
                                observations=observations)
    else:
        result = profile(args.reference, cache=args.cache, start=args.start, end=args.end)
        if observations:
            result["pacing"] = pacing_profile(args.reference,cache=args.cache,start=args.start,
                                              end=args.end,observations=observations)
    if args.replacements:
        config = json.loads(args.replacements.read_text(encoding="utf-8-sig"))
        result["reconstruction"] = derive(result, config["clips"], config.get("size",[1080,1920]),
                                         config.get("fps",30))
        if args.render:
            render(result["reconstruction"]["plan"], args.render)
    with args.new_report.open("x",encoding="utf-8") as f:
        json.dump(result,f,indent=2)


if __name__ == "__main__":
    main()
