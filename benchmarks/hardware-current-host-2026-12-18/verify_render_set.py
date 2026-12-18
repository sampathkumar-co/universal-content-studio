"""Full-decode, metadata, and whole-frame black check for the 12 benchmark videos."""
import argparse,json,re,subprocess
from pathlib import Path

def main():
 ap=argparse.ArgumentParser(); ap.add_argument('--renders',type=Path,required=True); ap.add_argument('--ffmpeg',type=Path,required=True); ap.add_argument('--ffprobe',type=Path,required=True); ap.add_argument('--output',type=Path,required=True); a=ap.parse_args()
 root=a.renders.resolve(strict=True); files=[root/x for x in ('coffee-baseline.mp4','coffee-upgrade.mp4','train-baseline.mp4','train-upgrade.mp4')]
 for case in ('jewellery','product','talking-head','cinematic'): files += [root/case/f'{v}.mp4' for v in ('v04','v06')]
 result=[]
 for f in files:
  meta=json.loads(subprocess.run([str(a.ffprobe),'-v','error','-show_streams','-show_format','-of','json',str(f)],capture_output=True,text=True,check=True).stdout)
  dec=subprocess.run([str(a.ffmpeg),'-hide_banner','-v','error','-xerror','-i',str(f),'-f','null','NUL'],capture_output=True,text=True)
  black=subprocess.run([str(a.ffmpeg),'-hide_banner','-v','info','-i',str(f),'-vf','blackdetect=d=0.04:pix_th=0.02','-an','-f','null','NUL'],capture_output=True,text=True)
  spans=re.findall(r'black_start:([\d.]+) black_end:([\d.]+) black_duration:([\d.]+)',black.stderr); v=next(s for s in meta['streams'] if s['codec_type']=='video')
  result.append({'file':str(f.relative_to(root)),'bytes':f.stat().st_size,'codec':v.get('codec_name'),'size':[v['width'],v['height']],'fps':v['avg_frame_rate'],'duration':float(meta['format']['duration']),'frames':int(v.get('nb_frames',0)),'decode_passed':dec.returncode==0,'whole_frame_black_spans':spans,'audio_present':any(s['codec_type']=='audio' for s in meta['streams'])})
  if dec.returncode: raise RuntimeError(f'decode failed: {f.name}: {dec.stderr[-1000:]}')
 a.output.write_text(json.dumps(result,indent=2),encoding='utf-8'); print(json.dumps(result,indent=2))
if __name__=='__main__':main()
