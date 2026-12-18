"""Independent framing probe with human-marked horizontal subject bounds."""
from compare_footage import MEDIA, OUT, TEMP, cv2, np, save, read, file_sha
import subprocess
import time
import argparse

def decode(path,seconds=8,fps=4):
    width,height=960,540
    p=subprocess.run(["ffmpeg","-v","error","-nostdin","-i",str(path),"-t",str(seconds),
                      "-vf",f"fps={fps},scale={width}:{height}","-an","-f","rawvideo","-pix_fmt","bgr24","-"],
                     capture_output=True,check=True)
    return np.frombuffer(p.stdout,np.uint8).reshape(-1,height,width,3)

def make_detector(tiled=False):
    model=TEMP/"yunet.onnx"
    if model.exists():
        d=cv2.FaceDetectorYN.create(str(model),"",(320,320),score_threshold=.65)
        def detect(frame):
            regions=[(0,0,960,540)]
            if tiled:
                regions += [(110,120,410,420),(490,120,790,420)]
            result=[]
            for x0,y0,x1,y1 in regions:
                small=cv2.resize(frame[y0:y1,x0:x1],(320,320))
                _, faces=d.detect(small)
                if faces is not None:
                    result.extend((float((x0+x*(x1-x0)/320)/960),
                                   float((x0+(x+w)*(x1-x0)/320)/960),float(s))
                                  for x,y,w,h,*rest,s in faces)
            # Keep the strongest box when regions detect the same subject.
            chosen=[]
            for new in sorted(result,key=lambda b:b[2],reverse=True):
                if not any(max(0,min(new[1],old[1])-max(new[0],old[0]))>
                           .35*min(new[1]-new[0],old[1]-old[0]) for old in chosen):
                    chosen.append(new)
            return chosen
        return "YuNet tiled (three regions)" if tiled else "YuNet full frame",detect
    xml=str(__import__("pathlib").Path(cv2.data.haarcascades)/"haarcascade_frontalface_default.xml")
    d=cv2.CascadeClassifier(xml)
    def detect(frame):
        g=cv2.cvtColor(frame,cv2.COLOR_BGR2GRAY)
        g=cv2.equalizeHist(g)
        return [(x/g.shape[1],(x+w)/g.shape[1],1.0) for x,y,w,h in
                d.detectMultiScale(g,scaleFactor=1.09,minNeighbors=4,minSize=(21,21))]
    return "OpenCV Haar",detect

def crop(frame, x, fit, size=(304,540)):
    if fit:
        height=round(frame.shape[0]*size[0]/frame.shape[1])
        prepared=cv2.resize(frame,(size[0],height),interpolation=cv2.INTER_AREA)
        image=np.zeros((size[1],size[0],3),np.uint8)
        start=(size[1]-height)//2
        image[start:start+height]=prepared
        return image
    left=round(x*frame.shape[1])
    return frame[:,left:left+size[0]].copy()

def visualize(pictures,label):
    tiles=[]
    for i,frame in enumerate(pictures):
        image=cv2.resize(frame,(146,260))
        cv2.rectangle(image,(0,0),(146,22),(0,0,0),-1)
        cv2.putText(image,f"{label} {i}s",(4,15),cv2.FONT_HERSHEY_SIMPLEX,.40,(255,255,255),1,cv2.LINE_AA)
        tiles.append(image)
    return np.concatenate(tiles,axis=1)

def contain(crop_start,crop_width,box,fit):
    if fit:
        return 1.0
    a,b=box
    return max(0,min(crop_start+crop_width,b)-max(crop_start,a))/(b-a)

def evaluate(source, labels, tiled=False):
    fps=4
    start=time.perf_counter()
    frames=decode(source,len(labels),fps)
    detector, detect=make_detector(tiled)
    extent=304/960
    midpoint=(1-extent)/2
    records=[]
    corrections={key:[] for key in ("fixed_center","face_or_fit","region_fit_prior","oracle_crop","fit")}
    positions={key:[] for key in corrections}
    cam=None
    for i,frame in enumerate(frames):
        j=i//fps
        manual=labels[j]
        detections=detect(frame)
        detections=sorted([d for d in detections if .10<=((d[0]+d[1])/2)<=.86],key=lambda d:d[0])
        right=[d for d in detections if (d[0]+d[1])/2>.52]
        if right:
            largest=max(right,key=lambda d:d[1]-d[0])
            target=(largest[0]+largest[1])/2
            cam=target if cam is None else .25*target+.75*cam
        # The brief supplies a coarse screen-right mark from frame zero only.
        prior=.66 if cam is None else cam
        oracle=sum(manual["right"])/2
        clamp=lambda c:max(0,min(1-extent,c-extent/2))
        methods={"fixed_center":(midpoint,False),"face_or_fit":(clamp(cam) if cam is not None else midpoint,not right),
                 "region_fit_prior":(clamp(prior),False),"oracle_crop":(clamp(oracle),False),
                 "fit":(midpoint,True)}
        if i%fps==0:
            scores={}
            for mode,(x,fit) in methods.items():
                image=crop(frame,x,fit)
                corrections[mode].append(image)
                scores[mode]=dict(right=round(contain(x,extent,manual["right"],fit),4),
                                  left=round(contain(x,extent,manual["left"],fit),4),fit=fit)
            records.append(dict(second=j,detections=detections,manual=manual,scores=scores))
        for mode,(x,fit) in methods.items():
            positions[mode].append((x,fit))
    pct=lambda test:round(100*sum(test)/len(records),2)
    for key in corrections:
        out=OUT/(("tiled-" if tiled else "")+key+"-contact.jpg")
        cv2.imwrite(str(out),visualize(corrections[key],key))
    summary={}
    for mode in corrections:
        samples=[x["scores"][mode] for x in records]
        summary[mode]=dict(hero95_percent=pct(s["right"]>=.95 for s in samples),
                           both95_percent=pct(min(s["right"],s["left"])>=.95 for s in samples),
                           use_fit_percent=pct(s["fit"] for s in samples),
                           x_pan_max_normalized=round(max(abs(a[0]-b[0]) for a,b in zip(positions[mode],positions[mode][1:])),5))
    return dict(detector=detector,source_sha256=file_sha(source),rows=records,summary=summary,
                elapsed_seconds=round(time.perf_counter()-start,2),
                rationale="A half-to-three-quarter right prior is scene-specific. Fit preserves annotated width but reduces people to a small part of portrait frame. Oracle reads annotations and is upper bound only.")

if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("--tiled",action="store_true")
    args=cli.parse_args()
    design=read("predeclared-reframe.json")
    save("reframe-tiled.json" if args.tiled else "reframe.json",
         evaluate(MEDIA/design["source"],design["labels"],args.tiled))
