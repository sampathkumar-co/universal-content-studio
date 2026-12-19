"""Render overlapping video and audio transitions between ordered studio clips."""
import argparse
import json
from pathlib import Path
import tempfile

from studio import local_input, probe, render, run
from encoding import CPU, FAILURES, qualify

TRANSITIONS = ("fade", "dissolve", "smoothleft", "smoothright", "wipeleft", "wiperight",
               "circlecrop", "pixelize", "fadeblack")


def transition_render(plan, output):
    output = Path(output).resolve()
    if output.exists() or output.suffix.lower() != ".mp4":
        raise ValueError("Output must be a new MP4")
    clips = plan["clips"]
    transitions = plan["transitions"]
    fps = plan.get("fps",30)
    if not 2 <= len(clips) <= 12 or len(transitions) != len(clips)-1:
        raise ValueError("Provide one overlap for each pair of adjacent clips")
    if "captions" in plan:
        raise ValueError("Apply selectable captions after overlaps, using the final timeline")
    if type(fps) is not int or fps not in (24,25,30,60):
        raise ValueError("Expected a supported integer timeline frame rate")
    names, overlaps = [], []
    for boundary in transitions:
        name = boundary["type"]
        frames = boundary["frames"]
        if type(frames) is not int or not ((name == "cut" and frames == 0) or
                                          (name in TRANSITIONS and 2 <= frames <= 2*fps)):
            raise ValueError("Invalid transition type or frame count")
        names.append(name)
        overlaps.append(frames)
    with tempfile.TemporaryDirectory() as scratch:
        args = ["ffmpeg","-v","error","-nostdin","-filter_complex_threads","1"]
        durations = []
        graph = []
        for i, clip in enumerate(clips):
            segment = Path(scratch) / f"{i}.mp4"
            result = render(dict(clips=[clip], fps=fps, size=plan.get("size",[1080,1920]), encoder="cpu"),segment)
            stream = next(s for s in result["streams"] if s["codec_type"]=="video")
            frames = int(stream["nb_frames"])
            before = overlaps[i-1] if i else 0
            after = overlaps[i] if i < len(overlaps) else 0
            if frames <= before + after:
                raise ValueError("Clip is too short for its requested overlaps")
            durations.append(frames)
            args += local_input(segment)
            # Some FFmpeg builds clear the advertised frame rate at setpts.
            # Reassert CFR on every input and join so an xfade receives valid links.
            graph += [f"[{i}:v]settb=1/{fps},setpts=N,fps={fps},format=yuv444p[v{i}]",
                      f"[{i}:a]aresample=48000,apad,atrim=end_sample={frames*48000//fps},asetpts=N/SR/TB[a{i}]"]
        counter = durations[0]
        video, audio = "v0", "a0"
        for i, (name, frames) in enumerate(zip(names,overlaps), start=1):
            start = (counter-frames)/fps
            if name == "cut":
                graph += [f"[{video}][v{i}]concat=n=2:v=1:a=0,settb=1/{fps},setpts=N,fps={fps}[x{i}]",
                          f"[{audio}][a{i}]concat=n=2:v=0:a=1,asetpts=N/SR/TB[m{i}]"]
            else:
                graph += [f"[{video}][v{i}]xfade=transition={name}:duration={frames/fps:.9f}:offset={start:.9f},fps={fps}[x{i}]",
                          f"[{audio}][a{i}]acrossfade=ns={frames*48000//fps}:c1=tri:c2=tri[m{i}]"]
            video, audio = f"x{i}", f"m{i}"
            counter += durations[i]-frames
        candidate = Path(scratch) / "out.mp4"
        mode = plan.get("encoder", "auto")
        if mode not in {"auto", "cpu"}:
            raise ValueError("encoder must be auto or cpu")
        command = args + ["-filter_complex",";".join(graph),"-map",f"[{video}]","-map",f"[{audio}]"]
        cpu = (*CPU, "-preset", "fast")
        options, sample = cpu, {}
        if mode == "auto" and counter / fps >= 8:
            options, sample = qualify(command, Path(scratch), run, cpu=cpu)
        evidence = {"selected": options[1], "sample": sample}

        def encode(options):
            run([*command, *options, "-c:a","aac",str(candidate)])
            run(["ffmpeg","-v","error","-nostdin","-xerror",*local_input(candidate),"-f","null","-"])
            result = probe(candidate)
            stream = next(s for s in result["streams"] if s["codec_type"]=="video")
            if int(stream["nb_frames"]) != counter:
                raise RuntimeError(f"Expected {counter} video frames, encoded {stream['nb_frames']}")

        try:
            encode(options)
        except (*FAILURES, RuntimeError):
            if options == cpu:
                raise
            candidate.unlink(missing_ok=True)
            evidence.update(fallback="hardware render or validation failed", selected=cpu[1])
            encode(cpu)
        import shutil
        with candidate.open("rb") as source, output.open("xb") as destination:
            shutil.copyfileobj(source,destination)
    return {"frames":counter,"fps":fps,"seconds":counter/fps,"transitions":names, "encoding":evidence}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan",type=Path)
    parser.add_argument("output")
    args=parser.parse_args()
    plan=json.loads(args.plan.read_text(encoding="utf-8-sig"))
    print(json.dumps(transition_render(plan,args.output),indent=2))


if __name__ == "__main__":
    main()
