"""Reproduce the four matched one-shot v0.4/v0.6 picture renders."""
import argparse, importlib.util, json, time
from pathlib import Path

def load(name,path):
 spec=importlib.util.spec_from_file_location(name,path); mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod); return mod

def main():
 ap=argparse.ArgumentParser(); ap.add_argument('--workspace',type=Path,required=True); ap.add_argument('--output',type=Path,required=True); args=ap.parse_args()
 root=args.workspace.resolve(strict=True); out=args.output.resolve()
 if out.exists(): ap.error('output directory must be new')
 media=root/'work/phase8/media'; v04path=root/'work/hardware-benchmark/v04-source/universal-content-studio/studio.py'; v06path=root/'work/ucs-creative-integration/universal-content-studio/studio.py'
 for p in (media,v04path,v06path):
  if not p.exists(): ap.error(f'missing local prerequisite: {p.name}')
 v04=load('ucs_v04_studio',v04path); v06=load('ucs_v06_studio',v06path)
 cases=[
  {'id':'jewellery','source':'jewellery.mp4','start':2,'end':6,'size':[540,960],'fps':30,'brief':'A restrained luxury bangles detail; keep the gold and hand action legible.','v06':{'saturation':.98,'contrast':1.03}},
  {'id':'product','source':'product.mp4','start':2,'end':6,'size':[540,960],'fps':25,'brief':'Turn the wide presentation into a portrait product showcase; keep people and screen in context.','v06':{'crop_anchor':.48,'crop_coverage':.56,'contrast':1.05,'brightness':.015}},
  {'id':'talking-head','source':'talking-head.mp4','start':1,'end':5,'size':[540,960],'fps':25,'brief':'Keep the speaker face, microphone and gestures inside safe portrait framing.','v06':{'crop_anchor':.5,'crop_coverage':.8}},
  {'id':'cinematic','source':'cinematic.webm','start':54,'end':60,'size':[640,360],'fps':24,'brief':'Preserve the wide live-action composition while adapting it to a landscape delivery.','v06':{'crop_anchor':.5,'crop_coverage':.68,'contrast':1.04,'saturation':.98}},
 ]
 out.mkdir(parents=True); results=[]
 for c in cases:
  src=(media/c['source']).resolve(strict=True); d=out/c['id']; d.mkdir()
  base={'file':str(src),'start':c['start'],'end':c['end']}; versions={}
  for label,mod,clip in [('v04',v04,dict(base)),('v06',v06,{**base,**c['v06']})]:
   dest=d/(label+'.mp4'); start=time.perf_counter(); meta=mod.render({'fps':c['fps'],'size':c['size'],'clips':[clip]},dest); elapsed=round(time.perf_counter()-start,3)
   vs=next(s for s in meta['streams'] if s['codec_type']=='video')
   versions[label]={'seconds':elapsed,'width':vs['width'],'height':vs['height'],'fps':vs['avg_frame_rate'],'duration':float(meta['format']['duration']),'bytes':dest.stat().st_size}
  results.append({'id':c['id'],'brief':c['brief'],'source':c['source'],'start':c['start'],'end':c['end'],'size':c['size'],'fps':c['fps'],'v06_settings':c['v06'],'versions':versions})
 (out/'results.json').write_text(json.dumps(results,indent=2),encoding='utf-8'); print(json.dumps(results,indent=2))
if __name__=='__main__': main()
