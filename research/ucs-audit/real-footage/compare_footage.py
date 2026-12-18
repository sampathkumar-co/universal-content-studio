"""Read-only research. Run from workspace root with numpy, cv2, FFmpeg on PATH."""
import hashlib, json, math, os, sys, tempfile, time
from pathlib import Path
from collections import defaultdict
import cv2
import numpy as np
ROOT = Path.cwd()
MEDIA = ROOT/"work/phase8/media"
OUT = ROOT/"outputs/ucs-research/real-footage"
TEMP = ROOT/"work/ucs-audit/continuation"
UP = ROOT/"work/upstreams"
for location in ("outputs/universal-content-studio",UP/"shotpilot",UP/"OpenKatana"):
    sys.path.insert(0,str(ROOT/location))
from studio import run, local_input
from pipeline.motion import FrameMotion, _estimate_pair
from pipeline.segments import smoothness_score
from openkatana import color_match
from reference_style import shot_signature, derive

cv2.setNumThreads(2)
OUT.mkdir(parents=True,exist_ok=True)

def save(name,data):
    (OUT/name).write_text(json.dumps(data,indent=2,allow_nan=False),encoding="utf-8")

def read(name):
    return json.loads((OUT/name).read_text(encoding="utf-8-sig"))

def file_sha(path):
    with path.open("rb") as data:
        return hashlib.file_digest(data,"sha256").hexdigest()

def frames(path,start,end,rate=6,w=320,h=240):
    data=__import__("subprocess").run(["ffmpeg","-v","error","-nostdin","-ss",str(start),*local_input(path),
                  "-t",str(end-start),"-an","-vf",f"fps={rate},scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2",
                  "-f","rawvideo","-pix_fmt","rgb24","-"],check=True,capture_output=True,timeout=90).stdout
    return np.frombuffer(data,dtype=np.uint8).reshape(-1,h,w,3).copy()

def crop_content(frame):
    nonblack=np.max(frame,axis=2)>18
    cols=np.where(nonblack.mean(0)>.06)[0]
    rows=np.where(nonblack.mean(1)>.06)[0]
    return frame[rows[0]:rows[-1]+1,cols[0]:cols[-1]+1] if len(cols) and len(rows) else frame

def rank_metrics(fs,rate):
    greys=[cv2.cvtColor(f,cv2.COLOR_RGB2GRAY) for f in fs]
    interior=[cv2.cvtColor(crop_content(f),cv2.COLOR_RGB2GRAY) for f in fs]
    motions=[FrameMotion(0,0,0,0,0,0,0,False)]
    for i,(a,b) in enumerate(zip(greys,greys[1:]),1):
        dx,dy,angle,scale,n=_estimate_pair(a,b)
        motions.append(FrameMotion(i,i/rate,dx,dy,angle,scale,n,n<30))
    clip_frac=float(np.mean([((g<7)|(g>247)).mean() for g in interior]))
    sharp=float(np.median([cv2.Laplacian(g,cv2.CV_64F).var() for g in interior]))
    stability=float(np.median(smoothness_score(motions,rate)))
    return dict(sharpness=round(sharp,4),extreme_luma_fraction=round(clip_frac,4),
                roughness=round(stability,4),failed_tracks=sum(m.tracking_failed for m in motions))

def ordering(entries):
    def order(key,rev=False):
        return sorted(range(len(entries)),key=lambda i:(-entries[i][key] if rev else entries[i][key],i))
    steady=order("roughness")
    focus=order("sharpness",True)
    unclipped=order("extreme_luma_fraction")
    # Monotonic ranks avoid comparing units and score distributions across videos.
    combined=sorted(range(len(entries)),key=lambda i:(.45*focus.index(i)+.25*unclipped.index(i)+.30*steady.index(i),i))
    return {"chronological":list(range(len(entries))),"shotpilot_steadiness":steady,"quality_proxy":combined}

def ndcg(order, grades):
    def discounted(values):
        return sum((2**value-1)/math.log2(i+2) for i,value in enumerate(values[:3]))
    return discounted([grades[i] for i in order])/discounted(sorted(grades,reverse=True))

def rank_run():
    design=read("predeclared-labels.json")
    summary=defaultdict(list)
    out=[]
    for job in design["ranking"]:
        path=MEDIA/job["source"]
        entries=[dict(start=a,end=b,**rank_metrics(frames(path,a,b),6)) for a,b in job["windows"]]
        computed=ordering(entries); grades=job["grades"]
        results={name:{"order":order,"ndcg_3":round(ndcg(order,grades),4),
                       "picked_best":grades[order[0]]==max(grades)}
                 for name,order in computed.items()}
        for name,r in results.items():summary[name].append(r)
        out.append(dict(source_sha256=file_sha(path),**job,features=entries,results=results))
    return {"cases":out,"summary":{name:dict(avg_ndcg_3=round(float(np.mean([r["ndcg_3"] for r in items])),4),
                best_pick_count=sum(r["picked_best"] for r in items),total=len(items)) for name,items in summary.items()}}

def frame_eq(frame,brightness,contrast,saturation):
    p=__import__("subprocess").run(["ffmpeg","-v","error","-nostdin","-f","rawvideo","-pix_fmt","rgb24",
              "-s",f"{frame.shape[1]}x{frame.shape[0]}","-i","-","-vf",
              f"eq=brightness={brightness}:contrast={contrast}:saturation={saturation}",
              "-frames:v","1","-f","rawvideo","-pix_fmt","rgb24","-"],
              input=frame.tobytes(),check=True,capture_output=True)
    return np.frombuffer(p.stdout,dtype=np.uint8).reshape(frame.shape).copy()

def fields(imgs):
    px=np.concatenate([crop_content(img).reshape(-1,3) for img in imgs])
    g=cv2.cvtColor(px.reshape(-1,1,3),cv2.COLOR_RGB2GRAY).mean()/255
    spread=cv2.cvtColor(px.reshape(-1,1,3),cv2.COLOR_RGB2GRAY).std()/255
    sat=cv2.cvtColor(px.reshape(-1,1,3),cv2.COLOR_RGB2HSV)[:,:,1].mean()/255
    return float(g),float(spread),float(sat)

def v04_controls(source,reference):
    l,c,s=fields(source); ll,cc,ss=fields(reference)
    return dict(brightness=float(np.clip(ll-l,-.12,.12)),contrast=float(np.clip(cc/max(.03,c),.82,1.18)),
                saturation=float(np.clip(ss/max(.04,s),.7,1.3)))

def reference_run():
    packages=[]
    sheets=[]
    for name,start,end,corruption in [("jewellery.mp4",2,6,(-.085,.90,.80)),
                                       ("product.mp4",4,8,(.055,1.07,1.12)),
                                       ("talking-head.mp4",6,10,(-.050,1.04,1.20))]:
        clean=frames(MEDIA/name,start,end,rate=2)
        modified=np.array([frame_eq(f,*corruption) for f in clean])
        train=[0,2,4]; test=[1,3,5,7]
        ref=[crop_content(clean[i]) for i in train]; src=[crop_content(modified[i]) for i in train]
        clip_fit=color_match.match(src,ref)
        tables,sat,curves=clip_fit["_tables"]
        base=v04_controls(src,ref)
        predictions={"identity":[modified[i] for i in test],
                     "v04_controls":[frame_eq(modified[i],**base) for i in test],
                     "openkatana_lgg":[color_match.apply(modified[i],tables,sat) for i in test],
                     "openkatana_curves":[color_match.apply(modified[i],curves) for i in test]}
        benchmark={}
        for algorithm,pred in predictions.items():
            distances=[]
            for index,frame in zip(test,pred):
                # Evaluate identical centre 50% coordinates across all same-shot variants.
                h,w=frame.shape[:2]
                sample=frame[h//4:3*h//4,w//4:3*w//4].astype(float)
                original=clean[index,h//4:3*h//4,w//4:3*w//4].astype(float)
                distances.append(float(np.mean(abs(sample-original))))
            benchmark[algorithm]=dict(rgb_mae=round(float(np.mean(distances)),4),held_out=distances)
        packages.append(dict(source=name,sha256=file_sha(MEDIA/name),window=[start,end],
                             correction=base,train_indices=train,test_indices=test,bench=benchmark))
        sheets.append(np.concatenate([clean[3],*[pred[1] for pred in predictions.values()]],axis=1))
    cv2.imwrite(str(OUT/"grade-comparison.jpg"),cv2.cvtColor(np.concatenate(sheets),cv2.COLOR_RGB2BGR))
    return {"cases":packages,"columns":["original","distorted","v0.4 bounded EQ proxy","OpenKatana LGG","OpenKatana curves"],
            "scope":"Fit on three frames, held-out frames from same real shot. v0.4 bounds reproduced on shared pixel samples; full reference_style.py tested separately. Only an induced exposure/contrast/saturation shift, not stylistic reconstruction."}

if __name__=="__main__":
    t=time.perf_counter()
    save("shot-ranking.json",rank_run())
    save("reference-recovery.json",reference_run())
    print("seconds",round(time.perf_counter()-t,2))
