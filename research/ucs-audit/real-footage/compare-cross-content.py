"""Apply the actual v0.4 reference renderer and compare cross-content grading."""
import json,time
from pathlib import Path
from compare_footage import ROOT, MEDIA, TEMP, OUT, frames, file_sha, crop_content, fields, cv2, np, save
from studio import render
from reference_style import profile,derive
from openkatana import color_match

def upper_guide(frame,label):
    img=frame.copy()
    cv2.rectangle(img,(0,0),(img.shape[1],21),(0,0,0),-1)
    cv2.putText(img,label,(7,15),cv2.FONT_HERSHEY_SIMPLEX,.44,(255,255,255),1)
    return img

def distances(frame,ref):
    val=fields([frame]); ret=fields([ref])
    delta=[abs(a-b) for a,b in zip(val,ret)]
    return dict(luma=round(delta[0],4),spread=round(delta[1],4),saturation=round(delta[2],4))

def run_experiment():
    cinematic=ROOT/"outputs/benchmark-media/cinematic-extract.mp4"
    ref=profile(cinematic,start=0,end=6)
    jewel=MEDIA/"jewellery.mp4"
    replacements=[{"file":str(jewel),"start":2,"end":4.7},{"file":str(jewel),"start":5,"end":8.3}]
    v04=derive(ref,replacements,[360,640],24)
    out=OUT/"v04-cross-content.mp4"
    if not out.exists():
        render(v04["plan"],out)
    panels=[]
    records=[]
    total=0
    for index,(target,clip) in enumerate(zip(ref["shots"],replacements)):
        r=frames(cinematic,target["start"],target["end"],rate=2)
        j=frames(jewel,clip["start"],clip["end"],rate=2)
        stats=color_match.match([crop_content(x) for x in j],[crop_content(x) for x in r])
        lookup,sat,_=stats["_tables"]
        actual=frames(out,total,total+(target["end"]-target["start"]),rate=2)
        total+=round(target["seconds"]*24)/24
        # Compare mid-window frames. v0.4 may select a slightly different source frame after retiming.
        a,b,c=r[len(r)//2],j[len(j)//2],actual[len(actual)//2]
        d=color_match.apply(b,lookup,sat)
        panels.append(np.concatenate([upper_guide(a,"Cinematic reference"),upper_guide(b,"Source"),
                                      upper_guide(c,"v0.4 rendered"),upper_guide(d,"OpenKatana LGG")],axis=1))
        h,w=b.shape[:2]
        # This is a fixed, central area, not a verified product mask.
        central=lambda img: img[h//3:2*h//3,5*w//12:7*w//12].astype(float)
        records.append(dict(index=index,reference_scene=[target["start"],target["end"]],source_window=clip,
            source_distance=distances(b,a),v04_distance=distances(c,a),lgg_distance=distances(d,a),
            lgg_change_from_source_central_rgb=round(float(np.mean(abs(central(d)-central(b)))),3),
            lgg_fit=stats["fit"],v04_controls={k:v for k,v in v04["plan"]["clips"][index].items() if k not in ("file","start","end")}))
    path=OUT/"cross-content-review.jpg"
    cv2.imwrite(str(path),cv2.cvtColor(np.concatenate(panels),cv2.COLOR_RGB2BGR))
    save("reference-cross-content.json",dict(source_sha256=file_sha(jewel),reference_sha256=file_sha(cinematic),
         output_sha256=file_sha(out),total_expected_frames=v04["target_frames"],shots=records,
         caveat="Different content and lighting. Target appearance is not known. RGB changes from source and whole-frame distances are risk indicators, never proof of faithful product colour."))

if __name__=="__main__":
    run_experiment()
