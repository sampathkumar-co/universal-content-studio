"""Deterministic shot selection support and cut-aware portrait planning."""
import argparse
import json
import math
from pathlib import Path
import statistics
import subprocess

from object_track import modules
from studio import local_input, probe


def scalar(value, low, high):
    if type(value) not in (float, int) or not math.isfinite(value) or not low <= value <= high:
        raise ValueError(f"Expected a number in [{low}, {high}]")
    return value


def sample(source, start, end, rate, width=640, height=360):
    scalar(end - start, .12, 120)
    _, np = modules()
    args = ["ffmpeg", "-nostdin", "-v", "error", "-ss", str(start), *local_input(source),
            "-t", str(end - start), "-map", "0:v:0", "-an", "-vf",
            f"fps={rate},scale={width}:{height}", "-threads", "1",
            "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    raw = subprocess.run(args, check=True, capture_output=True, timeout=180).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, height, width, 3)


def quality(frames, fps=6):
    cv2, np = modules()
    from _editing_algorithms.shotpilot import FrameMotion, MIN_FEATURES, _estimate_pair, smoothness_score
    if len(frames) < 2:
        return {"status": "insufficient_frames"}
    gray = [cv2.cvtColor(frame, cv2.COLOR_RGB2GRAY) for frame in frames]
    motions = [FrameMotion(0, 0, 0, 0, 0, 0, 0, False)]
    for index, (before, after) in enumerate(zip(gray, gray[1:]), 1):
        dx, dy, angle, zoom, inliers = _estimate_pair(before, after)
        motions.append(FrameMotion(index, index / fps, dx, dy, angle, zoom, inliers,
                                   inliers < MIN_FEATURES))
    failures = sum(entry.tracking_failed for entry in motions[1:])
    return {
        "status": "ok",
        "frames": len(gray),
        "roughness": round(float(np.median(smoothness_score(motions, fps))), 3),
        "bad_track_fraction": round(failures / (len(motions) - 1), 3),
        "focus": round(float(np.median([cv2.Laplacian(frame, cv2.CV_32F).var() for frame in gray])), 3),
        "extreme_luma_fraction": round(float(np.mean([((frame < 7) | (frame > 247)).mean() for frame in gray])), 3),
    }


def shortlist(candidates, weights, limit=3, *, measure=None):
    if not isinstance(weights, dict) or not weights or not isinstance(candidates, list) or not candidates:
        raise ValueError("Provide observed candidate tags and at least one weighted brief requirement")
    weights = {tag: scalar(weight, 0, 10) for tag, weight in weights.items()}
    total = sum(weights.values())
    if not total:
        raise ValueError("At least one requirement must have positive weight")
    report = []
    for item in candidates:
        if not isinstance(item["tags"], list) or any(not isinstance(tag, str) for tag in item["tags"]):
            raise ValueError("Candidate tags must be an array of text labels")
        tags = set(item["tags"])
        matching = sorted(tags & weights.keys())
        report.append({"id": item["id"], "matched": matching,
                       "relevance": round(sum(weights[tag] for tag in matching) / total, 4)})
    report.sort(key=lambda row: -row["relevance"])
    limit = scalar(limit, 1, 20)
    if type(limit) is not int:
        raise ValueError("Shortlist limit must be an integer")
    by_id = {item["id"]: item for item in candidates}
    if len(by_id) != len(candidates):
        raise ValueError("Candidate IDs must be unique")
    for row in report[:limit]:
        item = by_id[row["id"]]
        if measure is not None:
            row["technical"] = measure(item)
    return {"candidates": report[:limit], "omitted": max(0, len(report) - limit),
            "unknown_requirements": sorted(weights.keys() - set().union(*(set(row["matched"]) for row in report))),
            "method": "Observed brief tags determine order. Technical metrics are advisory."}


def face_detector(weights, width, height):
    cv2, _ = modules()
    detector = cv2.FaceDetectorYN.create(str(Path(weights).resolve(strict=True)), "", (320, 320),
                                         score_threshold=.65)
    side = round(height * .73)
    xs = [0, (width - side) // 2, width - side]
    regions = [(0, 0, width, height)] + [
        (x, y, x + side, y + side) for x in xs for y in (0, height - side)]

    def detect(frame):
        boxes = []
        for left, top, right, bottom in regions:
            image = cv2.resize(frame[top:bottom, left:right], (320, 320))
            _, faces = detector.detect(image)
            if faces is not None:
                for x, _, w, _, *landmarks, confidence in faces:
                    scale = (right - left) / 320
                    a = max(0., float((left + x * scale) / width))
                    b = min(1., float((left + (x + w) * scale) / width))
                    if b > a:
                        boxes.append((a, b, float(confidence)))
        return boxes
    return detect


def choose_crop(boxes_by_frame, hint, width_fraction, rate):
    candidates = []
    held = 0
    hold_frames = max(1, round(rate * .2))
    last = None
    missing = 0
    for boxes in boxes_by_frame:
        nearby = [box for box in boxes if abs((box[0] + box[1]) / 2 - hint) <= .18]
        match = min(nearby, key=lambda box: (abs((box[0] + box[1]) / 2 - hint), -box[2]),
                    default=None)
        if match is not None:
            last = match
            missing = 0
        else:
            missing += 1
        if last is not None and missing <= hold_frames:
            candidates.append(last)
            held += missing > 0
    total = len(boxes_by_frame)
    observations = len(candidates) - held
    if not total or observations / total < .65 or len(candidates) / total < .9:
        return None, {"reason": "insufficient_subject_coverage", "observed": observations,
                      "held": held, "sampled": total}
    left = min(1 - width_fraction, max(0., statistics.median(
        (a + b - width_fraction) / 2 for a, b, _ in candidates)))
    inside = sum(max(0., min(left + width_fraction, b) - max(left, a)) >= (b - a) * .95
                 for a, b, _ in candidates)
    if inside / total < .95:
        return None, {"reason": "subject_outside_stable_crop", "observed": observations,
                      "held": held, "sampled": total, "inside": inside}
    return round(float(left / (1 - width_fraction)), 6), {"reason": "stable_crop",
            "observed": observations, "held": held, "sampled": total, "inside": inside}


def plan_framing(plan, detect=None, cuts=None):
    result = {**plan, "clips": []}
    evidence = []
    for clip in plan["clips"]:
        if "framing" not in clip:
            result["clips"].append(clip)
            continue
        base = {key: value for key, value in clip.items()
                if key not in {"framing", "crop_anchor", "crop_coverage"}}
        mode = clip["framing"]["mode"]
        if mode not in {"face", "region", "fit"}:
            raise ValueError("Supported framing modes are face, region and fit")
        boundaries = [clip["start"], clip["end"]]
        if clip["framing"].get("scan_cuts") and cuts is not None and mode == "face":
            candidates = cuts(clip["file"])
            speed = scalar(clip.get("speed", 1), .5, 2)
            minimum = max(.28, speed / plan.get("fps", 30))
            for point in sorted(set(candidates)):
                if point >= boundaries[-2] + minimum and point <= boundaries[-1] - minimum:
                    boundaries.insert(-1, point)
        if len(boundaries) > 2 and (clip.get("fade_in") or clip.get("fade_out")):
            boundaries = boundaries[:1] + boundaries[-1:]
            mode = "fit"
        parts = []
        for start, end in zip(boundaries, boundaries[1:]):
            part = {**base, "start": start, "end": end}
            detail = {"reason": mode}
            if mode == "region":
                if "protected_region" in clip["framing"]:
                    part["protected_region"] = clip["framing"]["protected_region"]
                    if "coverage" in clip["framing"]:
                        part["crop_coverage"] = scalar(clip["framing"]["coverage"], .25, 1)
                else:
                    part["crop_anchor"] = scalar(clip["framing"]["anchor"], 0, 1)
            elif mode == "face" and detect is not None:
                anchor, detail = detect(clip["file"], start, end, scalar(clip["framing"]["hint"], 0, 1))
                if anchor is not None:
                    part["crop_anchor"] = anchor
            elif mode == "face":
                detail = {"reason": "optional_model_unavailable"}
            if "crop_anchor" in part and "coverage" in clip["framing"]:
                part["crop_coverage"] = scalar(clip["framing"]["coverage"], .25, 1)
            # Contiguous fit ranges are identical. Preserve continuous audio across their source cut.
            crop_keys = {"crop_anchor", "protected_region"}
            if parts and not (crop_keys & parts[-1].keys() or crop_keys & part.keys()):
                parts[-1]["end"] = end
            else:
                parts.append(part)
            evidence.append({"start": start, "end": end, "layout": "crop" if crop_keys & part.keys() else "fit",
                             **detail})
        result["clips"].extend(parts)
    return {"plan": result, "framing": evidence}


def frame_job(plan, weights=None, cache=None):
    from intelligence import inspect_media
    width, height = plan.get("size", [1080, 1920])
    examined = {}
    rate = 12
    detector = face_detector(weights, 640, 360) if weights is not None else None

    def detect(file, start, end, hint):
        video = next(s for s in probe(file)["streams"] if s["codec_type"] == "video")
        if video.get("sample_aspect_ratio", "1:1") not in {"1:1", "N/A"} or any(
            side.get("rotation", 0) for side in video.get("side_data_list", [])
        ):
            return None, {"reason": "rotated_or_non_square_pixel_source"}
        fraction = (width / height) / (video["width"] / video["height"])
        if not .08 < fraction < .95:
            return None, {"reason": "canvas_does_not_need_portrait_crop"}
        cv2, _ = modules()
        boxes = []
        cursor = start
        while end - cursor >= .12:
            # Bound decoded image memory even when a source shot is several minutes long.
            stop = min(cursor + 8, end)
            frames = sample(file, cursor, stop, rate)
            boxes.extend(detector(cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)) for frame in frames)
            cursor = stop
        return choose_crop(boxes, hint, fraction, rate)

    def cuts(file):
        key = Path(file).resolve(strict=True)
        if key not in examined:
            examined[key] = inspect_media(key, cache=cache)["scene_candidates"]
        return examined[key]

    return plan_framing(plan, detect if detector is not None else None, cuts)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("shortlist", "frame"):
        cmd = commands.add_parser(name)
        cmd.add_argument("input", type=Path)
        cmd.add_argument("output", type=Path)
    commands.choices["shortlist"].add_argument("--technical", action="store_true")
    commands.choices["frame"].add_argument("--model", type=Path)
    commands.choices["frame"].add_argument("--cache", type=Path)
    args = parser.parse_args()
    job = json.loads(args.input.read_text(encoding="utf-8-sig"))
    if args.command == "frame":
        evidence = frame_job(job, args.model, args.cache)
    else:
        def measure(item):
            return quality(sample(item["file"], item["start"], item["end"], 6, 320, 180))
        evidence = shortlist(job["candidates"], job["weights"], job.get("limit", 3),
                             measure=measure if args.technical else None)
    with args.output.open("x", encoding="utf-8") as output:
        json.dump(evidence, output, indent=2, allow_nan=False)


if __name__ == "__main__":
    main()
