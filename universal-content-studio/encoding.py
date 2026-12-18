"""Qualify hardware H.264 with packets and a decoded comparison to CPU x264."""
import re
import subprocess
from time import perf_counter

CPU = ("-c:v", "libx264", "-pix_fmt", "yuv420p", "-threads", "2")
HARDWARE = {
    "nvenc": ("-c:v", "h264_nvenc", "-preset", "p5", "-rc", "constqp", "-qp", "20", "-pix_fmt", "yuv420p"),
    "qsv": ("-c:v", "h264_qsv", "-preset", "medium", "-global_quality", "20", "-pix_fmt", "nv12"),
    "amf": ("-c:v", "h264_amf", "-quality", "quality", "-rc", "cqp", "-qp_i", "20",
            "-qp_p", "21", "-qp_b", "23", "-pix_fmt", "nv12"),
}
FAILURES = (subprocess.CalledProcessError, subprocess.TimeoutExpired)


def hardware_status(run):
    from studio import local_input
    import tempfile
    from pathlib import Path

    status = {}
    with tempfile.TemporaryDirectory() as folder:
        for name, options in HARDWARE.items():
            target = Path(folder) / (name + ".mp4")
            try:
                run(["ffmpeg", "-v", "error", "-nostdin", "-f", "lavfi", "-i",
                     "testsrc2=s=320x240:r=24:d=0.5", *options, str(target)], timeout=10)
                run(["ffmpeg", "-v", "error", "-xerror", *local_input(target), "-f", "null", "-"], timeout=10)
                status[name] = "initialized_and_decoded"
            except (*FAILURES, OSError, ValueError):
                status[name] = "unavailable"
    return status


def qualify(args, folder, run, *, cpu=CPU, cwd=None):
    """Use the real filter graph and source pixels. This is a sample gate, not a full visual review."""
    from studio import local_input, probe
    base = folder / "qualify-cpu.mp4"

    def sample(options, output):
        start = perf_counter()
        run([*args, *options, "-frames:v", "48", "-an", str(output)], cwd=cwd, timeout=25)
        return perf_counter() - start

    evidence = {}
    try:
        cpu_time = sample(cpu, base)
        baseline = next(s for s in probe(base)["streams"] if s["codec_type"] == "video")
    except (*FAILURES, OSError, ValueError, StopIteration):
        return cpu, {"reason": "cpu_sample_unavailable"}
    evidence["cpu"] = {"seconds": round(cpu_time, 3), "bytes": base.stat().st_size}
    selected = cpu
    best = cpu_time * .9
    for name, options in HARDWARE.items():
        target = folder / f"qualify-{name}.mp4"
        try:
            elapsed = sample(options, target)
            stream = next(s for s in probe(target)["streams"] if s["codec_type"] == "video")
            fields = ("width", "height", "nb_frames", "r_frame_rate")
            if any(stream.get(k) != baseline.get(k) for k in fields):
                evidence[name] = {"reason": "sample_geometry_or_timing"}
                continue
            result = run(["ffmpeg", "-v", "info", "-nostdin", "-xerror", "-filter_complex_threads", "1",
                          *local_input(base), *local_input(target), "-lavfi",
                          "[0:v]format=yuv420p[a];[1:v]format=yuv420p[b];[a][b]ssim=shortest=1",
                          "-an", "-f", "null", "-"], timeout=20)
            score = re.search(r"All:(\d+\.\d+)", result.stderr)
            similarity = float(score[1]) if score else 0
            size = target.stat().st_size
            reason = ("quality" if similarity < .975 else "size" if size > base.stat().st_size * 1.5
                      else "speed" if elapsed >= cpu_time * .9 else "qualified")
            evidence[name] = {"reason": reason, "seconds": round(elapsed, 3), "bytes": size,
                              "ssim_vs_cpu": similarity}
            if reason == "qualified" and elapsed < best:
                selected, best = options, elapsed
        except (*FAILURES, OSError, ValueError, StopIteration):
            evidence[name] = {"reason": "initialization_or_decode_failed"}
    return selected, evidence
