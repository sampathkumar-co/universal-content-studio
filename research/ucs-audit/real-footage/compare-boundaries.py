"""Compare shot detectors on known cuts built from real footage and one unedited shot."""
from compare_footage import ROOT, MEDIA, TEMP, OUT, frames, run, save
from pathlib import Path
import re,sys,time
import numpy as np
sys.path.insert(0,str(ROOT/"work/ucs-audit/repos/PySceneDetect"))
from scenedetect import AdaptiveDetector, ContentDetector, detect

def capture(source,start,seconds,target):
    run(["ffmpeg","-v","error","-nostdin","-y","-ss",str(start),"-i",str(MEDIA/source),
         "-t",str(seconds),"-an","-vf","fps=25,scale=480:270:force_original_aspect_ratio=decrease,pad=480:270:(ow-iw)/2:(oh-ih)/2,setsar=1",
         "-c:v","libx264","-pix_fmt","yuv420p","-threads","2",str(target)])

def run_show():
    work=TEMP/"scenes"
    work.mkdir(exist_ok=True)
    shots=[("jewellery.mp4",4.0,2),("product.mp4",0,2),("talking-head.mp4",6,2),("cinematic.webm",57,2)]
    for i,(name,start,duration) in enumerate(shots):
        capture(name,start,duration,work/f"shot{i}.mp4")
    capture("jewellery.mp4",0,10,work/"continuous.mp4")
    concat=work/"list.txt"
    concat.write_text("".join(f"file 'shot{i}.mp4'\n" for i in range(len(shots))),encoding="utf-8")
    montage=work/"montage.mp4"
    run(["ffmpeg","-v","error","-nostdin","-y","-f","concat","-safe","1","-i",str(concat),"-c","copy",str(montage)])
    items=[]
    for path, truth in [(montage,[50,100,150]),(work/"continuous.mp4",[])]:
        start=time.perf_counter()
        native=run(["ffmpeg","-hide_banner","-nostats","-nostdin","-i",str(path),"-vf","select='gt(scene,0.35)',showinfo","-an","-f","null","-"])
        times=[round(float(t)*25) for t in re.findall(r"pts_time:([0-9.]+)",native.stderr)]
        predictions={"ffmpeg_scene_0_35":dict(frames=times,seconds=round(time.perf_counter()-start,3))}
        for name,engine in [("adaptive",AdaptiveDetector(min_scene_len=10)),("content",ContentDetector(min_scene_len=10))]:
            start=time.perf_counter()
            found=detect(str(path),engine,show_progress=False,start_in_scene=True)
            times=[s[0].get_frames() for s in found if s[0].get_frames()>0]
            predictions[name]=dict(frames=times,seconds=round(time.perf_counter()-start,3))
        for value in predictions.values():
            matched=set()
            for cur in value["frames"]:
                choices=[g for g in truth if g not in matched and abs(g-cur)<=2]
                if choices:
                    matched.add(min(choices,key=lambda x:abs(x-cur)))
            value.update(tp=len(matched),fp=len(value["frames"])-len(matched),fn=len(truth)-len(matched))
        items.append(dict(case=path.name,ground_truth_frames=truth,predictions=predictions))
    save("scene-detection.json",{"fps":25,"tolerance_frames":2,"results":items,"montage_sources":shots,
          "limits":"Straight cuts constructed from real footage and one visually inspected continuous take. No dissolves or independent labels beyond constructed boundaries."})

if __name__=="__main__":
    run_show()
