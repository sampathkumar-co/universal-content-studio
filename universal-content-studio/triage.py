"""Triage local shot windows with bounded samples and same-session comparisons."""
import argparse
import hashlib
import json
from pathlib import Path
import statistics
import subprocess
from time import perf_counter

from edit_assist import scalar
from media_cache import inspect_cached
from runtime import executable
from studio import local_input, probe

WIDTH, HEIGHT = 160, 90


def sample_luma(path, start, end):
    """Decode at most 72 luma frames distributed across the requested window."""
    span = end - start
    rate = min(6, max(1 / span, 72 / span))
    result = subprocess.run(
        [executable("ffmpeg") or "ffmpeg", "-nostdin", "-v", "error", "-ss", str(start),
         *local_input(path), "-t", str(span), "-map", "0:v:0", "-an", "-sn",
         "-vf", f"fps={rate:.9f},scale={WIDTH}:{HEIGHT}:flags=area,format=gray",
         "-frames:v", "72", "-threads", "1", "-f", "rawvideo", "-"],
        capture_output=True, check=True, timeout=120,
    )
    stride = WIDTH * HEIGHT
    return [result.stdout[i:i + stride] for i in range(0, len(result.stdout), stride)
            if i + stride <= len(result.stdout)]


def luma_metrics(frames):
    if not frames:
        raise ValueError("Shot has no sampled frames")
    low, high, detail, similarity = [], [], [], []
    digest = hashlib.sha256()
    fingerprints = []
    for y in (4, 15, 26, 37, 48, 59, 70, 81):
        for x in (8, 25, 42, 59, 76, 93, 110, 127):
            fingerprints.append(y * WIDTH + x)
    for frame in frames:
        digest.update(frame)
        low.append(sum(pixel < 20 for pixel in frame) / len(frame))
        high.append(sum(pixel > 235 for pixel in frame) / len(frame))
        gradients = [abs(4 * frame[i] - frame[i - 1] - frame[i + 1]
                         - frame[i - WIDTH] - frame[i + WIDTH])
                     for y in range(3, HEIGHT - 3, 3) for x in range(3, WIDTH - 3, 3)
                     for i in (y * WIDTH + x,)]
        contrast = statistics.pstdev(frame[::13])
        detail.append(statistics.mean(gradients) / max(8, contrast))
        similarity.append(bytes(frame[i] // 8 for i in fingerprints).hex())
    return {"sampled_frames": len(frames), "low_luma_fraction": round(statistics.median(low), 3),
            "high_luma_fraction": round(statistics.median(high), 3),
            "focus": round(statistics.median(detail), 4),
            "fingerprint": digest.hexdigest(), "coarse_frames": similarity}


def shot_measure(path, start, end, cache=None):
    def measure(source, _digest):
        frames = sample_luma(source, start, end)
        report = luma_metrics(frames)
        try:
            from edit_assist import quality
            from object_track import modules
            _, np = modules()
        except (ImportError, RuntimeError):
            return {**report, "motion_tracking": "optional_opencv_unavailable"}
        array = np.frombuffer(b"".join(frames), np.uint8).reshape(-1, HEIGHT, WIDTH)
        motion = quality(np.repeat(array[..., None], 3, axis=-1), fps=len(frames)/(end-start))
        return {**report, "roughness": motion.get("roughness"),
                "bad_track_fraction": motion.get("bad_track_fraction")}
    scope = ["triage-v1", start, end]
    if cache is not None:
        # The deterministic luma cache remains valid across optional vision installations.
        from importlib.metadata import PackageNotFoundError, version
        try:
            scope.append(version("opencv-python-headless"))
        except PackageNotFoundError:
            try:
                scope.append(version("opencv-python"))
            except PackageNotFoundError:
                scope.append(None)
        return inspect_cached(path, cache, measure, scope=scope)
    return measure(path, None)


def recommendations(shots):
    """Input shots contain local measurements and optional user-authored intent flags."""
    cohorts = {}
    for shot in shots:
        if shot.get("group") and .45 > max(shot["low_luma_fraction"], shot["high_luma_fraction"]):
            cohorts.setdefault(shot["group"], []).append(shot["focus"])
    history = {}
    for shot in shots:
        same_scene = cohorts.get(shot.get("group"), [])
        relative = shot["focus"] / max(.001, statistics.median(same_scene)) if len(same_scene) >= 2 else None
        intent = set(shot.get("intent", []))
        reasons = []
        if shot["low_luma_fraction"] >= .65 and "dark" not in intent:
            reasons.append("underexposure_candidate")
        if shot["high_luma_fraction"] >= .65 and "bright" not in intent:
            reasons.append("overexposure_candidate")
        if relative is not None and relative < .28 and "soft_focus" not in intent:
            reasons.append("low_focus_relative_to_scene")
        if (shot.get("roughness") or 0) > 8 and "camera_movement" not in intent:
            reasons.append("rough_motion_candidate")
        if (shot.get("bad_track_fraction") or 0) > .35 and "camera_movement" not in intent:
            reasons.append("unreliable_feature_tracking")
        key = (shot["fingerprint"], shot["sampled_frames"], round(shot["duration"], 3))
        duplicate = history.get(key)
        if duplicate is not None:
            reasons.append("duplicate_sample")
            shot["duplicate_of"] = duplicate
        elif shot.get("group") and len(shot["coarse_frames"]) >= 4:
            for earlier in history.values():
                previous = next(item for item in shots if item["id"] == earlier)
                if previous.get("group") != shot["group"] or len(previous["coarse_frames"]) != len(shot["coarse_frames"]):
                    continue
                distance = [abs(a-b) for prev, curr in zip(previous["coarse_frames"], shot["coarse_frames"])
                            for a,b in zip(bytes.fromhex(prev), bytes.fromhex(curr))]
                if statistics.mean(distance) <= .35:
                    reasons.append("repetitive_sample_candidate")
                    break
        history.setdefault(key, shot["id"])
        verdict = "review" if reasons else "keep"
        if "duplicate_sample" in reasons or ("low_focus_relative_to_scene" in reasons and relative < .12):
            verdict = "reject"
        if shot.get("protected"):
            verdict = "keep"
            reasons.append("protected_by_brief")
        override = shot.get("override")
        if override is not None:
            if override not in {"keep","review","reject"}:
                raise ValueError("Invalid triage override")
            verdict = override
            reasons.append("explicit_override")
        shot.update(recommendation=verdict, reasons=reasons,
                    relative_focus=round(relative, 3) if relative is not None else None)
    return [{k: v for k, v in shot.items() if k not in {"fingerprint", "coarse_frames"}} for shot in shots]


def triage(candidates, cache=None, *, scene_cuts=False):
    if not 1 <= len(candidates) <= 60 or len({c["id"] for c in candidates}) != len(candidates):
        raise ValueError("Provide 1–60 shots with unique IDs")
    output = []
    scanned = {}
    begin = perf_counter()
    for shot in candidates:
        path = Path(shot["file"]).resolve(strict=True)
        source_duration = float(probe(path)["format"]["duration"])
        start = scalar(shot.get("start", 0), 0, source_duration)
        end = scalar(shot.get("end", source_duration), start + .12, source_duration + .001)
        measures = shot_measure(path, start, end, cache)
        if scene_cuts:
            from intelligence import inspect_media
            if path not in scanned:
                scanned[path] = inspect_media(path,cache=cache)["scene_candidates"]
            measures["scene_cut_candidates"] = [round(t-start,3) for t in scanned[path] if start < t < end]
        output.append({"id": shot["id"], "duration": round(end-start,3),
                       **{k: shot[k] for k in ("group","protected","override","intent") if k in shot}, **measures})
    return {"shots": recommendations(output), "local_seconds": round(perf_counter()-begin,3),
            "model_calls": 0, "limits": "Sample-based. Compare within a scene and review deliberate aesthetics."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("shots", type=Path)
    parser.add_argument("--cache", type=Path)
    parser.add_argument('--scene-cuts',action='store_true',help='Include cached source cut candidates')
    args = parser.parse_args()
    print(json.dumps(triage(json.loads(args.shots.read_text(encoding="utf-8-sig")),args.cache,scene_cuts=args.scene_cuts),indent=2))


if __name__ == "__main__":
    main()
