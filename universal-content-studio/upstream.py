"""Run selected capabilities from reviewed local upstream snapshots."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from studio import local_input, run

PINS = {
    "video-editing":"8b633c2d698410e523f95335aa6433766264cc7f",
    "chaojifeng":"3a2c236f834961927477bd6c9de0f5c0bb68e591",
    "marketingskills":"90606af73c0848bc7d86e011a2e305c83961e0b3",
    "shotpilot":"25fbd0b1afaef980814b473dafdd5d7a67e15900",
    "cutscene":"f1b011dd253f25dcd2048ab1198321e6c3de7fa5",
    "god-mode":"45b6518b1a221e3564787304555c15adcf602f48",
    "video-agent":"cc00d2815869cbf2d708426a5082612f0c3b4dbf",
}


def checked(root, name):
    root = Path(root).resolve(strict=True)
    git = shutil.which("git")
    if not git:
        raise RuntimeError("Git is required to check the audited upstream revision")
    commit = run([git,"-C",str(root),"rev-parse","HEAD"]).stdout.strip()
    if commit != PINS[name]:
        raise ValueError(f"{name} must use the reviewed commit {PINS[name]}")
    changes = run([git,"-C",str(root),"status","--porcelain","--untracked-files=no"]).stdout
    if changes.strip():
        raise ValueError("Upstream tracked files differ from the reviewed checkout")
    return root


def stage_file(candidate, destination):
    with Path(candidate).open("rb") as data, Path(destination).open("xb") as output:
        shutil.copyfileobj(data, output)


def video_validation(root, input_path, output, *, expect_audio=1):
    root = checked(root,"video-editing")
    script = root/"skills/video-editing/scripts/video_workbench.py"
    source = Path(input_path).resolve(strict=True)
    output = Path(output).resolve()
    if output.exists() or output.suffix.lower() != ".json":
        raise ValueError("Expected a new validation JSON path")
    with tempfile.TemporaryDirectory() as directory:
        report = Path(directory)/"report.json"
        run([sys.executable,str(script),"validate",str(source),"--report",str(report),
             "--audio-streams",str(expect_audio),"--allow-silent"],cwd=directory)
        result=json.loads(report.read_text(encoding="utf-8-sig"))
        if not result.get("passed"):
            raise RuntimeError("Upstream validation failed")
        stage_file(report,output)
    return dict(passed=True,checks=result["checks"],revision=PINS["video-editing"])


def subtitle_style(root, srt, output, *, style="bilibili_white_heavy_outline", font=None):
    root = checked(root,"chaojifeng")
    script = root/"scripts/render_from_transcript.py"
    source = Path(srt).resolve(strict=True)
    output = Path(output).resolve()
    if source.suffix.lower() != ".srt" or output.exists() or output.suffix.lower() != ".ass":
        raise ValueError("Expected a local SRT input and a new ASS output")
    if font and (not 1 <= len(font) <= 60 or any(not (c.isalnum() or c in " -_") for c in font)):
        raise ValueError("Use a local font family name without ASS separators")
    with tempfile.TemporaryDirectory() as directory:
        rendered = Path(directory)/"captions.ass"
        reply = run([sys.executable,"-X","utf8",str(script),"--srt-input",str(source),
                     "--ass-output",str(rendered),"--style",style],cwd=directory)
        result = json.loads(reply.stdout)
        if result.get("status")!="ok" or result.get("subtitle_events",0)<1:
            raise RuntimeError("The upstream converter returned no captions")
        if font:
            lines = rendered.read_text(encoding="utf-8-sig").splitlines()
            for i, line in enumerate(lines):
                if line.startswith("Style:"):
                    columns=line.split(",")
                    columns[1]=font
                    lines[i]=",".join(columns)
            rendered.write_text("\n".join(lines)+"\n",encoding="utf-8")
        stage_file(rendered,output)
    return dict(output=str(output),events=result["subtitle_events"],revision=PINS["chaojifeng"])


def marketing_check(root):
    root = checked(root,"marketingskills")
    path = root/"skills/conversion-tracking/scripts/check_recipes.py"
    result = run([sys.executable,"-X","utf8",str(path)],cwd=root)
    return dict(revision=PINS["marketingskills"],report=result.stdout.strip(),
                scope="Checks GTM recipes against upstream snippets. Does not install tags or validate live conversion data.")


def shotpilot_motion(root,input_path,output,*,seconds=6):
    root = checked(root,"shotpilot")
    if not 0 < seconds <= 20:
        raise ValueError("Evaluate a source window of up to 20 seconds")
    output=Path(output).resolve()
    if output.exists() or output.suffix.lower()!=".csv":
        raise ValueError("Expected a new CSV output")
    with tempfile.TemporaryDirectory() as folder:
        proxy=Path(folder)/"source.mp4"
        csv=Path(folder)/"motion.csv"
        run(["ffmpeg","-v","error","-nostdin",*local_input(input_path),"-t",str(seconds),
             "-map","0:v:0","-an","-vf","scale=640:640:force_original_aspect_ratio=decrease:force_divisible_by=2,fps=24",
             "-c:v","libx264","-threads","2",str(proxy)])
        snippet=(
            "import sys; from pathlib import Path; import cv2; cv2.setNumThreads(2); "
            "sys.path.insert(0,sys.argv[1]); from pipeline.motion import analyze_motion,save_csv; "
            "motions=analyze_motion(Path(sys.argv[2]),24); save_csv(motions,Path(sys.argv[3])); "
            "print(len(motions))"
        )
        result=run([sys.executable,"-c",snippet,str(root),str(proxy),str(csv)],cwd=folder)
        stage_file(csv,output)
    return dict(revision=PINS["shotpilot"],frames=int(result.stdout.strip()),file=str(output))


def cutscene_probe(root,input_path,output):
    if not all(hasattr(os, flag) for flag in ("O_DIRECTORY", "O_NOFOLLOW")):
        raise RuntimeError("This Cutscene revision requires POSIX descriptor safety flags. Use a verified POSIX environment.")
    root=checked(root,"cutscene")
    source=Path(input_path).resolve(strict=True)
    output=Path(output).resolve()
    if output.exists() or output.suffix.lower()!=".json":
        raise ValueError("Expected a new JSON output")
    # Load the reviewed source explicitly instead of relying on another globally installed CLI.
    snippet=("import sys; sys.path.insert(0,sys.argv.pop(1)); "
             "from cutscene.cli import main; raise SystemExit(main())")
    with tempfile.TemporaryDirectory() as folder:
        result=run([sys.executable,"-X","utf8","-c",snippet,str(root/"src"),"probe",str(source)],cwd=folder)
        value=json.loads(result.stdout)
        with output.open("x",encoding="utf-8") as f:
            json.dump(value,f,indent=2)
    return dict(revision=PINS["cutscene"],file=str(output))


def design_scan(project, composition, output):
    project = Path(project).resolve(strict=True)
    installed = project / "node_modules" / "impeccable"
    entry = installed / "cli/bin/cli.js"
    package = json.loads((installed/"package.json").read_text(encoding="utf-8"))
    if package.get("name") != "impeccable" or package.get("version") != "4.13.16":
        raise ValueError("Use the reviewed project-local Impeccable 4.13.16 release")
    if not entry.resolve(strict=True).is_relative_to(installed.resolve(strict=True)):
        raise ValueError("Unexpected Impeccable executable location")
    composition = Path(composition).resolve(strict=True)
    output = Path(output).resolve()
    node = shutil.which("node")
    if not node or composition.suffix.lower() != ".html" or output.exists():
        raise ValueError("Expected Node, a local HTML composition, and a new report path")
    result = subprocess.run([node,str(entry),"detect","--json","--no-config",
                             "--no-inline-ignores",str(composition)],
                            cwd=project,capture_output=True,text=True,encoding="utf-8",timeout=60)
    if result.returncode not in (0,2):
        raise RuntimeError(f"Impeccable could not scan the composition (exit {result.returncode})")
    findings=json.loads(result.stdout)
    with output.open("x",encoding="utf-8") as f:
        json.dump(findings,f,indent=2)
    return dict(version=package["version"],findings_present=result.returncode==2,file=str(output))


def beat_check(root, project, output):
    import re
    root=checked(root,"god-mode")
    project=Path(project).resolve(strict=True)
    html=(project/"index.html").read_text(encoding="utf-8-sig")
    # The upstream matcher strips non-ASCII letters. Reject unsupported anchors
    # before the matcher can treat an empty normalized anchor as a match.
    paths=re.findall(r'''data-composition-src\s*=\s*["']([^"']+)''',html,re.I)
    if not paths:
        raise ValueError("No sub-composition beats found")
    for path in paths:
        beat=(project/path).resolve(strict=True)
        if not beat.is_relative_to(project):
            raise ValueError("Beat HTML points outside the reviewed project")
        element=beat.read_text(encoding="utf-8-sig")
        anchor=re.search(r'''data-anchor\s*=\s*["']([^"']+)''',element,re.I)
        if not anchor or not anchor.group(1).isascii() or not re.search(r"[A-Za-z0-9]",anchor.group(1)):
            raise ValueError("God Mode requires a supported ASCII time anchor for each beat")
    output=Path(output).resolve()
    node=shutil.which("node")
    if output.exists() or output.suffix.lower()!=".json" or not node:
        raise ValueError("Expected Node and a new JSON report")
    result=subprocess.run([node,str(root/"scripts/validate-beat-sync.mjs"),str(project),"--json"],
                          cwd=project,capture_output=True,text=True,encoding="utf-8",timeout=40)
    if result.returncode not in (0,1) or not result.stdout.strip():
        raise RuntimeError("God Mode could not evaluate the local transcript and beats")
    report=json.loads(result.stdout)
    with output.open("x",encoding="utf-8") as f:
        json.dump(report,f,indent=2)
    return dict(revision=PINS["god-mode"],beats=len(report["rows"]),
                passed=all(row["status"]=="OK" for row in report["rows"]),file=str(output))


def silence_review(root, source, output):
    root=checked(root,"video-agent")
    source=Path(source).resolve(strict=True)
    output=Path(output).resolve()
    if output.exists() or output.suffix.lower()!=".json":
        raise ValueError("Expected a new JSON report")
    with tempfile.TemporaryDirectory() as folder:
        proxy=Path(folder)/"review.mp4"
        run(["ffmpeg","-v","error","-nostdin",*local_input(source),"-map","0:v:0","-map","0:a:0",
             "-vf","scale=480:-2","-c:v","libx264","-threads","2","-c:a","aac",str(proxy)])
        snippet=("import json,sys; sys.path.insert(0,sys.argv[1]); "
                 "from video_agent import speech_segments; print(json.dumps(speech_segments(sys.argv[2])))")
        result=run([sys.executable,"-c",snippet,str(root),str(proxy)],cwd=folder)
    spans=[{"start":a,"end":b,"kind":"non_silent" if label=="speech" else label}
           for a,b,label in json.loads(result.stdout)]
    report=dict(revision=PINS["video-agent"],spans=spans,
                limitation="Signal threshold at −30 dBFS. Non-silent includes music, noise, and speech.")
    with output.open("x",encoding="utf-8") as f:
        json.dump(report,f,indent=2,ensure_ascii=False)
    return report


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    sub=cli.add_subparsers(dest="workflow",required=True)
    for name in [*PINS,"impeccable"]:
        command=sub.add_parser(name)
        command.add_argument("checkout",type=Path)
        if name!="marketingskills":
            command.add_argument("input",type=Path)
            command.add_argument("output",type=Path)
        if name=="video-editing":
            command.add_argument("--audio-streams",type=int,choices=(0,1),default=1)
        if name=="chaojifeng":
            command.add_argument("--style",default="bilibili_white_heavy_outline")
            command.add_argument("--font")
        if name=="shotpilot":
            command.add_argument("--seconds",type=float,default=6)
    args=cli.parse_args()
    if args.workflow=="video-editing":
        result=video_validation(args.checkout,args.input,args.output,expect_audio=args.audio_streams)
    elif args.workflow=="chaojifeng":
        result=subtitle_style(args.checkout,args.input,args.output,style=args.style,font=args.font)
    elif args.workflow=="marketingskills":
        result=marketing_check(args.checkout)
    elif args.workflow=="shotpilot":
        result=shotpilot_motion(args.checkout,args.input,args.output,seconds=args.seconds)
    elif args.workflow=="impeccable":
        result=design_scan(args.checkout,args.input,args.output)
    elif args.workflow=="god-mode":
        result=beat_check(args.checkout,args.input,args.output)
    elif args.workflow=="video-agent":
        result=silence_review(args.checkout,args.input,args.output)
    else:
        result=cutscene_probe(args.checkout,args.input,args.output)
    print(json.dumps(result,indent=2))


if __name__=="__main__":
    main()
