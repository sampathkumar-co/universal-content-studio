import importlib, json, math, os, pathlib, subprocess, sys, time, wave
from pathlib import Path
import numpy as np
root=Path.cwd()
up=root/"work/upstreams"
scratch=root/"work/ucs-audit/experiments"
scratch.mkdir(exist_ok=True)
out=root/"outputs/ucs-research"
source=root/"work/phase8/media/product.mp4"
cinema=root/"outputs/benchmark-media/cinematic-extract.mp4"
report={}
def run(*args):
    return subprocess.run(list(map(str,args)),capture_output=True,encoding="utf-8",errors="replace",check=True,timeout=75)
def case(name,f):
    start=time.perf_counter()
    try:
        result=f()
        report[name]={"state":"passed","seconds":round(time.perf_counter()-start,3),"evidence":result}
    except Exception as exc:
        detail=exc.stderr if isinstance(exc,subprocess.CalledProcessError) else str(exc)
        report[name]={"state":"failed","error":detail[-1700:]}
    (out/"functional-evidence.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
def decode(p):
    run("ffmpeg","-v","error","-nostdin","-xerror","-i",p,"-f","null","-")
    m=json.loads(run("ffprobe","-v","error","-show_streams","-show_format","-of","json",p).stdout)
    return dict(duration=float(m["format"]["duration"]),streams=[{k:s[k] for k in ("codec_type","width","height","nb_frames") if k in s} for s in m["streams"]])
def reframe():
    trimmed=scratch/"product-src.mp4"
    reframed=scratch/"product-reframed.mp4"
    if not trimmed.exists():
        run("ffmpeg","-v","error","-nostdin","-i",source,"-t",3,"-vf","scale=960:540","-c:v","libx264","-an",trimmed)
    sys.path.insert(0,str(up/"video-agent"))
    import video_agent
    video_agent.VCODEC="libx264"
    if not reframed.exists():
        video_agent.reframe(str(trimmed),str(reframed),aspect="9:16",mode="crop")
    metrics=decode(reframed)
    stream=metrics["streams"][0]
    assert abs(stream["width"]/stream["height"]-9/16)<0.015
    return dict(metrics,production_change_required="Override macOS default codec on Windows; static crop.")
def mix():
    folder=scratch/"mix";folder.mkdir(exist_ok=True)
    picture=root/"outputs/benchmark-media/revised-jewellery.mp4"
    voice=root/"outputs/phase5-evidence/telugu/voice.wav"
    (folder/"vo").mkdir(exist_ok=True)
    run("ffmpeg","-y","-v","error","-nostdin","-i",voice,"-t",2.7,folder/"vo/line.mp3")
    run("ffmpeg","-y","-v","error","-nostdin","-f","lavfi","-i","sine=frequency=220:duration=5",folder/"bed.wav")
    plan={"total":4,"out":"out","vo":{"dir":"vo","clips":{"line":0.25}},
          "music":{"file":"bed.wav","gain_points":[[0,0.15],[4,0.15]],
                   "duck":{"threshold":0.02,"ratio":2.2,"attack":25,"release":450}}}
    pp=folder/"plan.json";pp.write_text(json.dumps(plan),encoding="utf-8")
    script=up/"video-editing/skills/make-product-video/scripts/mix.py"
    log=run(sys.executable,script,"mix",pp)
    dst=folder/"master.mp4"
    log2=run(sys.executable,script,"master",pp,picture,dst)
    return dict(decode(dst),log=(log.stdout+log2.stdout)[-1500:],
                stems=sorted(p.name for p in (folder/"out").glob("*.wav")))
def quality():
    sys.path.insert(0,str(up/"OpenKatana"))
    from openkatana import qa,color_match
    baseline=qa.loudness(cinema)
    def image(clip,filters):
        b=subprocess.run(["ffmpeg","-v","error","-i",str(clip),"-vf",filters,"-frames:v","1","-f","rawvideo","-pix_fmt","rgb24","-"],capture_output=True,check=True,timeout=20).stdout
        return np.frombuffer(b,np.uint8).reshape((144,256,3))
    raw=image(source,"scale=256:144")
    dim=image(source,"scale=256:144,eq=brightness=-0.11:saturation=0.80")
    fit=color_match.match([dim],[raw])
    return {"real_audio_loudness":baseline,"same-shot_fit":fit["fit"]}
case("video_agent_reframe",reframe)
case("video_editing_music_mix",mix)
case("openkatana_color_and_loudness",quality)
print(json.dumps(report,indent=2))
