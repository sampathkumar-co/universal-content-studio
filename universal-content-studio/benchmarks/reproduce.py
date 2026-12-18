"""Compare the skill and an upstream Video Editing checkout on matched cuts."""
import argparse
import json
from pathlib import Path
import statistics
import subprocess
import sys
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from intelligence import inspect_media
from media_cache import file_digest
from review_render import review
from studio import probe, render


def measure(function):
    start = perf_counter()
    value = function()
    return value, round(perf_counter() - start, 4)


def baseline(script, source, work, size, fps, start, end):
    width, height = size
    cut = end - start
    graph = (
        f"[0:v]trim=start={start}:end={end},setpts=PTS-STARTPTS,"
        f"scale={width}:{height}:force_original_aspect_ratio=decrease:force_divisible_by=2,"
        f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps={fps}[vout];"
    )
    if any(stream["codec_type"] == "audio" for stream in probe(source)["streams"]):
        graph += (f"[0:a]atrim=start={start}:end={end},asetpts=PTS-STARTPTS,"
                  f"aresample=48000,aformat=channel_layouts=stereo,apad,atrim=duration={cut}[aout]")
    else:
        graph += f"anullsrc=r=48000:cl=stereo,atrim=duration={cut}[aout]"
    graph_file = work / "baseline-filter.txt"
    graph_file.write_text(graph, encoding="utf-8")
    out = work / "standalone.mp4"
    plan = dict(version=1, inputs=[str(source)], filtergraph=str(graph_file), output=str(out),
                work_dir=str(work), video=dict(codec="libx264", pixel_format="yuv420p", fps=fps,
                                               width=width, height=height, args=["-threads", "2"]),
                audio_map="[aout]", audio=dict(codec="aac", sample_rate=48000),
                validation=dict(duration=cut, duration_tolerance=0.15))
    file = work / "baseline-plan.json"
    file.write_text(json.dumps(plan), encoding="utf-8")
    subprocess.run([sys.executable, str(script), "render-ffmpeg", str(file)],
                   check=True, capture_output=True, text=True, timeout=300)
    return probe(out)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("cases", type=Path)
    cli.add_argument("media", type=Path)
    cli.add_argument("new_results", type=Path)
    cli.add_argument("--standalone", type=Path)
    cli.add_argument("--repetitions", type=int, default=3)
    args = cli.parse_args()
    root = args.new_results.resolve()
    root.mkdir()
    media = args.media.resolve()
    if args.repetitions < 1:
        cli.error("--repetitions must be positive")
    results = []
    for case in json.loads(args.cases.read_text(encoding="utf-8-sig")):
        source = (media / case["file"]).resolve(strict=True)
        case_dir = root / case["id"]
        case_dir.mkdir()
        start, end, size, fps = (case[k] for k in ("start", "end", "size", "fps"))
        plan = dict(size=size, fps=fps, clips=[dict(file=str(source), start=start, end=end)])
        digest = file_digest(source)
        expected = end - start
        observations = {"id": case["id"], "source_sha256": digest, "expected_seconds": expected,
                        "expected_size": size, "expected_fps": fps, "attempts": []}
        for i in range(args.repetitions):
            attempt = case_dir / str(i + 1)
            attempt.mkdir()
            options = {"studio": lambda: render(plan, attempt / "studio.mp4")}
            if args.standalone:
                options["video_editing"] = lambda: baseline(args.standalone.resolve(), source, attempt,
                                                            size, fps, start, end)
            order = list(options) if i % 2 == 0 else list(reversed(options))
            output = {}
            for name in order:
                try:
                    metadata, elapsed = measure(options[name])
                    video = next(stream for stream in metadata["streams"] if stream["codec_type"] == "video")
                    from fractions import Fraction
                    duration = float(metadata["format"]["duration"])
                    valid = ([video["width"], video["height"]] == size and
                             Fraction(video["avg_frame_rate"]) == fps and abs(duration - expected) <= 0.15)
                    output[name] = dict(seconds=elapsed, duration=duration, checks_passed=valid)
                except subprocess.CalledProcessError as error:
                    output[name] = {"checks_passed": False,
                                    "error": (error.stderr or error.stdout or str(error))[-2200:]}
            observations["attempts"].append(output)
        observations["medians"] = {
            name: statistics.median(values)
            for name in options
            if (values := [attempt[name]["seconds"] for attempt in observations["attempts"]
                           if attempt[name].get("checks_passed")])
        }
        first = case_dir / "1/studio.mp4"
        if first.exists():
            cache = case_dir / "measurements.db"
            cold, cold_time = measure(lambda: inspect_media(first, cache=cache))
            warm, warm_time = measure(lambda: inspect_media(first, cache=cache))
            assert cold == warm
            measurements, review_time = measure(lambda: review(first, case_dir / "review", cache=cache))
            observations.update(cold_inspection_seconds=cold_time, warm_inspection_seconds=warm_time,
                                review_seconds=review_time, decoded=measurements["decode_verified"],
                                peak=measurements["audio"])
        assert digest == file_digest(source), "Source media changed"
        results.append(observations)
    result = json.dumps(results, indent=2)
    (root / "results.json").write_text(result, encoding="utf-8")
    print(result)


if __name__ == "__main__":
    main()
