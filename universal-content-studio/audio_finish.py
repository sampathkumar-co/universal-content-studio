"""Finish a local picture with aligned dialogue, music and effects stems."""
import argparse
import json
import math
from pathlib import Path
import re
import shutil
import tempfile

from studio import local_input, probe, run

# Gain ramps, bus splitting, sidechain and limiter adapted from
# gitethanwoo/video-editing 8b633c2, skills/make-product-video/scripts/mix.py.
FORMAT = "aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo"
FFMPEG = ["ffmpeg", "-nostdin", "-hide_banner"]


def setting(value, lo, hi, field):
    if type(value) not in (int, float) or not math.isfinite(value) or not lo <= value <= hi:
        raise ValueError(f"{field} must be numeric in [{lo}, {hi}]")
    return value


def loudness(path, filters=()):
    result = run([*FFMPEG, "-nostats", *local_input(path), "-map", "0:a:0",
                  "-af", ",".join([*filters, "ebur128=peak=true"]), "-f", "null", "-"])
    summary = result.stderr.rsplit("Summary:", 1)[-1]
    integrated = re.search(r"I:\s+(-?[\d.]+) LUFS", summary)
    peak = re.search(r"Peak:\s+(-?[\d.]+|-inf) dBFS", summary)
    if not integrated or not peak:
        raise ValueError("FFmpeg did not report integrated loudness and true peak")
    return {"lufs": float(integrated[1]), "true_peak_db": None if peak[1] == "-inf" else float(peak[1])}


def gain_expression(points, total):
    if not 1 <= len(points) <= 24:
        raise ValueError("Provide 1–24 music gain points")
    points = [(setting(t, 0, total, "music point time"),
               setting(g, 0, 1.5, "music point gain")) for t, g in points]
    expression = str(points[0][1])
    for (t0, g0), (t1, g1) in zip(points, points[1:]):
        if t1 <= t0:
            raise ValueError("Music gain times must strictly increase")
        expression += f"+({g1-g0})*clip((t-{t0})/{t1-t0}\\,0\\,1)"
    return expression


def stage_audio(args, graph, row, base, total, number, default_gain, normalize=False):
    file = (base / row["file"]).resolve(strict=True)
    index = args.count("-i")
    args.extend(local_input(file))
    at = setting(row.get("at", 0), 0, total, "audio start")
    trim = setting(row.get("trim", 0), 0, 14400, "audio trim")
    duration = setting(row.get("duration", total - at), .001, total - at + .00001, "audio span")
    fade = setting(row.get("fade_in", 0), 0, duration, "audio fade")
    gain = setting(row.get("gain_db", default_gain), -60, 18, "gain dB")
    filters = [FORMAT, f"atrim=start={trim}:duration={duration}", "asetpts=PTS-STARTPTS"]
    if normalize:
        level = loudness(file, filters)
        if level["true_peak_db"] is not None and level["lufs"] > -60:
            gain += max(-18, min(18, -26 - level["lufs"]))
    if fade:
        filters.append(f"afade=t=in:d={fade}")
    filters.extend([f"volume={gain:.3f}dB", f"adelay={round(at*48000)}S:all=1"])
    label = f"clip{number}"
    graph.append(f"[{index}:a:0]{','.join(filters)}[{label}]")
    return f"[{label}]"


def mix(spec, base, directory, total):
    count = sum(len(spec.get(key, [])) for key in ("dialogue", "effects"))
    if count + bool(spec.get("music")) not in range(1, 25):
        raise ValueError("Provide 1–24 dialogue, music and effects inputs")
    args = [*FFMPEG, "-v", "error", "-filter_complex_threads", "1"]
    graph, buses, stems = [], [], []
    pad = f"apad,atrim=end_sample={round(total*48000)},asetpts=N/SR/TB"
    voice = spec.get("dialogue", [])
    music = spec.get("music")
    duck = music.get("duck", {}) if music else False
    keyed = bool(voice and music and duck is not False)
    for key, clips, default_gain in (("dialogue", voice, 4), ("effects", spec.get("effects", []), -12)):
        if not clips:
            continue
        inputs = [stage_audio(args, graph, row, base, total, len(graph), default_gain,
                              normalize=key == "dialogue" and row.get("normalize", True)) for row in clips]
        filters = [f"amix=inputs={len(inputs)}:normalize=0:dropout_transition=0", pad]
        if key == "dialogue":
            filters[1:1] = ["highpass=f=70", "acompressor=threshold=0.1:ratio=3:attack=5:release=100",
                            "alimiter=limit=0.71:attack=4:release=80:level=0:latency=1"]
        outputs = f"[{key}mix][{key}stem]"
        if key == "dialogue" and keyed:
            outputs += "[key]"
        filters.append(f"asplit={3 if key == 'dialogue' and keyed else 2}")
        graph.append(f"{''.join(inputs)}{','.join(filters)}{outputs}")
        buses.append(f"[{key}mix]")
        stems.append((f"{key}stem", f"stem-{key}.wav"))
    if music:
        timing = {**music, "at": 0, "gain_db": music.get("gain_db", -13)}
        bed = stage_audio(args, graph, timing, base, total, len(graph), -13)
        points = music.get("gain_points", [[0, 1]])
        gain = gain_expression(points, total)
        chain = f"{bed}{pad},volume='{gain}':eval=frame"
        fade_out = setting(music.get("fade_out", 0), 0, total, "music fade-out")
        if fade_out:
            chain += f",afade=t=out:st={total-fade_out}:d={fade_out}"
        if keyed:
            bounds = {"threshold": (.02, .00097563, 1), "ratio": (2.2, 1, 20),
                      "attack": (25, .01, 2000), "release": (450, .01, 9000)}
            if not isinstance(duck, dict) or set(duck) - bounds.keys():
                raise ValueError("Duck requires supported compressor settings")
            values = ":".join(f"{k}={setting(duck.get(k, d), a, b, k)}"
                              for k, (d, a, b) in bounds.items())
            graph.append(chain + "[bed]")
            # Some FFmpeg builds stop the sidechain output at the key's last packet.
            chain = f"[bed][key]sidechaincompress={values}:makeup=1,{pad}"
        graph.append(chain + ",asplit=2[musicmix][musicstem]")
        buses.append("[musicmix]")
        stems.append(("musicstem", "stem-music.wav"))
    graph.append(f"{''.join(buses)}amix=inputs={len(buses)}:normalize=0:dropout_transition=0,{pad}[premix]")
    args.extend(["-filter_complex", ";".join(graph)])
    for label, name in [("premix", "premix.wav"), *stems]:
        args.extend(["-map", f"[{label}]", "-c:a", "pcm_f32le", str(directory / name)])
    run(args)
    measurements = {}
    for name in ["premix.wav", *(name for _, name in stems)]:
        path = directory / name
        audio = next(stream for stream in probe(path)["streams"] if stream["codec_type"] == "audio")
        if audio["time_base"] != "1/48000" or int(audio["duration_ts"]) != round(total * 48000):
            raise RuntimeError(f"{name} did not retain its exact timeline sample count")
        measurements[name] = loudness(path)
    return measurements


def master(picture, premix, directory, settings, total):
    target = setting(settings.get("lufs", -16), -30, -10, "master loudness")
    ceiling = setting(settings.get("true_peak_db", -1.5), -6, -1, "true peak ceiling")
    initial = loudness(premix)
    if initial["true_peak_db"] is None:
        raise ValueError("Cannot master a silent premix")
    gain = min(24., target - initial["lufs"])
    limit = ceiling - .5
    attempts = []
    for trial in range(3):
        limiter = f"alimiter=limit={10**(limit/20):.7f}:attack=4:release=80:level=0:latency=1"
        candidate = directory / f"master-{trial}.mp4"
        run([*FFMPEG, "-v", "error", *local_input(picture), *local_input(premix),
             "-map", "0:v:0", "-map", "1:a:0", "-map", "0:s?", "-c:v", "copy", "-c:s", "copy",
             "-af", f"volume={gain:.3f}dB,{limiter}", "-c:a", "aac", "-b:a", "256k",
             "-t", str(total), "-movflags", "+faststart", str(candidate)])
        measured = loudness(candidate)
        attempts.append({"gain_db": gain, "limiter_db": limit, **measured})
        peak = measured["true_peak_db"]
        if peak is not None and peak <= ceiling and abs(measured["lufs"] - target) <= 1:
            return candidate, {"status": "target_met", "target_lufs": target, "ceiling_db": ceiling,
                               "attempts": attempts}
        if peak is not None and peak > ceiling:
            limit -= peak - ceiling + .35
        gain = max(-30., min(24., gain + max(-4., min(4., target - measured["lufs"]))))
    safe = [(abs(row["lufs"] - target), i) for i, row in enumerate(attempts)
            if row["true_peak_db"] is not None and row["true_peak_db"] <= ceiling]
    if not safe:
        raise RuntimeError("The encoded master exceeded the true-peak ceiling")
    index = min(safe)[1]
    return directory / f"master-{index}.mp4", {"status": "peak_safe_target_miss", "selected": index,
                                               "target_lufs": target, "ceiling_db": ceiling,
                                               "attempts": attempts}


def finish(picture, spec, base, destination):
    picture = Path(picture).resolve(strict=True)
    destination = Path(destination).resolve()
    if destination.exists():
        raise ValueError("Provide a new delivery directory")
    stream = next(s for s in probe(picture)["streams"] if s["codec_type"] == "video")
    total = setting(float(stream["duration"]), .25, 3600, "picture duration")
    with tempfile.TemporaryDirectory(dir=destination.parent) as folder:
        scratch = Path(folder)
        delivery = scratch / "delivery"
        delivery.mkdir()
        stems = mix(spec, Path(base).resolve(), delivery, total)
        candidate, receipt = master(picture, delivery / "premix.wav", scratch, spec.get("master", {}), total)
        run([*FFMPEG, "-v", "error", "-xerror", *local_input(candidate), "-f", "null", "-"])
        shutil.move(candidate, delivery / "master.mp4")
        evidence = {"seconds": total, "stems": stems, "master": receipt}
        (delivery / "mix-report.json").write_text(json.dumps(evidence, indent=2), encoding="utf-8")
        if destination.exists():
            raise FileExistsError(destination)
        delivery.rename(destination)
    return evidence


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("picture", type=Path)
    parser.add_argument("job", type=Path)
    parser.add_argument("delivery", type=Path)
    args = parser.parse_args()
    job = json.loads(args.job.read_text(encoding="utf-8-sig"))
    print(json.dumps(finish(args.picture, job, args.job.resolve().parent, args.delivery), indent=2))


if __name__ == "__main__":
    main()
