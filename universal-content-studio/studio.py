import argparse,json,sqlite3,subprocess,shutil, pathlib, tempfile, math, sys
from contextlib import closing
P=pathlib.Path

def run(args, **kw):
    return subprocess.run(args,check=True,capture_output=True,text=True,timeout=300,**kw)


def local_input(path):
    source = P(path).resolve(strict=True)
    if not source.is_file():
        raise ValueError('Expected a regular local input file')
    return ['-protocol_whitelist','file','-i',str(source)]


def probe(p):
    return json.loads(run(['ffprobe','-v','error','-show_format','-show_streams','-of','json',*local_input(p)]).stdout)


def segment_filters(clip, start, end, width, height, fps, has_audio, lut_name=None):
    def setting(name, default, minimum, maximum):
        value = clip.get(name, default)
        if type(value) not in (int, float) or not minimum <= value <= maximum:
            raise ValueError(f'invalid {name}')
        return value

    speed = setting('speed', 1, 0.5, 2)
    duration = (end - start) / speed
    saturation = setting('saturation', 1, 0, 2)
    contrast = setting('contrast', 1, 0.5, 1.5)
    brightness = setting('brightness', 0, -0.25, 0.25)
    gain = setting('gain_db', 0, -60, 12)
    fade_in = setting('fade_in', 0, 0, duration)
    fade_out = setting('fade_out', 0, 0, duration)
    if fade_in + fade_out > duration or duration < 1 / fps:
        raise ValueError('segment is too short for the selected effects')
    video = [f'trim=duration={end-start}', f'setpts=(PTS-STARTPTS)/{speed}']
    if lut_name:
        # Grade original pixels before adding neutral canvas padding.
        video += ['format=rgb24', f'lut3d=file={lut_name}:interp=tetrahedral']
    if 'crop_anchor' in clip:
        anchor = setting('crop_anchor', .5, 0, 1)
        if 'crop_coverage' in clip:
            coverage = setting('crop_coverage', .5, .25, 1)
            crop_width = f"'trunc(min(iw,max(iw*{coverage},ih*{width}/{height}))/2)*2'"
            video += [f'crop={crop_width}:ih:(iw-ow)*{anchor}:0',
                      f'scale={width}:{height}:force_original_aspect_ratio=decrease:force_divisible_by=2',
                      f'pad={width}:{height}:(ow-iw)/2:(oh-ih)/2']
        else:
            video += [f'scale={width}:{height}:force_original_aspect_ratio=increase:force_divisible_by=2',
                      f'crop={width}:{height}:(iw-ow)*{anchor}:(ih-oh)/2']
    else:
        video += [f'scale={width}:{height}:force_original_aspect_ratio=decrease:force_divisible_by=2',
                  f'pad={width}:{height}:(ow-iw)/2:(oh-ih)/2']
    video += ['setsar=1', f'fps={fps}']
    if (saturation, contrast, brightness) != (1, 1, 0):
        video.append(f'eq=saturation={saturation}:contrast={contrast}:brightness={brightness}')
    audio = ['asetpts=PTS-STARTPTS']
    if has_audio:
        audio.append(f'atrim=duration={end-start}')
        if speed in (0.5, 2):
            # Stay clear of implementation edge cases at the endpoints of one tempo stage.
            factor = math.sqrt(speed)
            audio.extend([f'atempo={factor:.12g}'] * 2)
        else:
            audio.append(f'atempo={speed}')
        audio.append(f'volume={gain}dB')
    # Give the filter graph its own finite endpoint. Some FFmpeg builds keep
    # pulling an unbounded apad when output -t interleaves a retimed video and audio.
    audio.extend([f'apad=whole_dur={duration}', f'atrim=duration={duration}'])
    for fade, value, onset in [('in', fade_in, 0), ('out', fade_out, duration-fade_out)]:
        if value:
            video.append(f'fade=t={fade}:st={onset}:d={value}')
            audio.append(f'afade=t={fade}:st={onset}:d={value}')
    return duration, ','.join(video), ','.join(audio)


def render(plan,out):
    out=P(out).resolve(); clips=plan['clips']; w,h=plan.get('size',[1080,1920]); fps=plan.get('fps',30)
    if not clips or len(clips)>100 or any(type(x)!=int or x<2 or x>3840 or x%2 for x in [w,h]) or fps not in [24,25,30,60]: raise ValueError('invalid canvas or clips')
    if out.exists() or out.suffix.lower()!='.mp4': raise ValueError('output must be new MP4')
    captions = None
    if 'captions' in plan:
        captions = P(plan['captions']).resolve(strict=True)
        if captions.suffix.lower() != '.srt':
            raise ValueError('captions must be an SRT file in output timeline time')
    metadata_by_source = {}
    with tempfile.TemporaryDirectory() as d:
        for i,c in enumerate(clips):
            p=P(c['file']).resolve(strict=True)
            stat = p.stat()
            identity = (p, stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns, stat.st_ino)
            if identity not in metadata_by_source:
                metadata_by_source[identity] = probe(p)
            meta=metadata_by_source[identity]; a=float(c['start']); b=float(c['end']); dur=float(meta['format']['duration'])
            if not 0<=a<b<=dur+0.001: raise ValueError('invalid source range')
            if not any(s['codec_type']=='video' for s in meta['streams']): raise ValueError('no video')
            audio=any(s['codec_type']=='audio' for s in meta['streams'])
            lut_name = None
            if 'grade_lut' in c:
                from grade_assist import write_cube
                lut_name = f'grade-{i}.cube'
                write_cube(P(c['grade_lut']), P(d) / lut_name)
            duration, video_filter, audio_filter = segment_filters(c,a,b,w,h,fps,audio,lut_name)
            args=['ffmpeg','-v','error','-nostdin','-filter_threads','1','-ss',str(a),*local_input(p)]
            staged_audio = audio and c.get('speed', 1) != 1
            if staged_audio:
                # Run the tempo path independently of FFmpeg's video filter scheduler.
                wave = P(d) / f'{i}.wav'
                run([*args, '-map','0:a:0','-vn','-af',audio_filter,'-t',str(duration),
                     '-c:a','pcm_f32le','-ar','48000','-ac','2',str(wave)],cwd=d)
                args += local_input(wave)
            elif not audio:
                args += ['-f','lavfi','-i','anullsrc=r=48000:cl=stereo']
            args += ['-t',str(duration),'-map','0:v:0','-map',
                     '1:a:0' if staged_audio or not audio else '0:a:0','-vf',video_filter]
            if not staged_audio:
                args += ['-af',audio_filter]
            args += ['-c:v','libx264','-pix_fmt','yuv420p','-threads','2','-c:a','aac',
                     '-ar','48000','-ac','2',str(P(d)/f'{i}.mp4')]
            run(args,cwd=d)
        manifest=P(d)/'list.txt'; manifest.write_text(''.join(f"file '{i}.mp4'\n" for i in range(len(clips))))
        temp=P(d)/'result.mp4'
        run(['ffmpeg','-v','error','-nostdin','-f','concat','-safe','1',*local_input(manifest),'-c','copy',str(temp)])
        if captions:
            captioned=P(d)/'captioned.mp4'
            duration=probe(temp)['format']['duration']
            run(['ffmpeg','-v','error','-nostdin',*local_input(temp),'-f','srt',*local_input(captions),
                 '-map','0:v:0','-map','0:a:0','-map','1:s:0','-t',duration,
                 '-c','copy','-c:s','mov_text',str(captioned)])
            temp=captioned
        run(['ffmpeg','-v','error','-nostdin','-xerror',*local_input(temp),'-f','null','-'])
        with temp.open('rb') as source, out.open('xb') as destination:
            shutil.copyfileobj(source, destination)
    return probe(out)
def write_observation(connection,row):
    fields=['platform','post_id','observed_at','concept','impressions','views','avg_watch_seconds','duration_seconds','shares','saves','leads','sales']
    for k in fields[:3]:
        if not isinstance(row.get(k),str) or not row[k]: raise ValueError(k)
    for k in fields[4:]:
        v=row.get(k)
        if v is not None and (type(v) not in (int,float) or not math.isfinite(v) or v<0): raise ValueError(k)
    connection.execute('CREATE TABLE IF NOT EXISTS observations(platform TEXT,post_id TEXT,observed_at TEXT,concept TEXT,impressions REAL,views REAL,avg_watch_seconds REAL,duration_seconds REAL,shares REAL,saves REAL,leads REAL,sales REAL,PRIMARY KEY(platform,post_id,observed_at))')
    connection.execute('INSERT INTO observations VALUES (?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(platform,post_id,observed_at) DO UPDATE SET concept=excluded.concept,impressions=excluded.impressions,views=excluded.views,avg_watch_seconds=excluded.avg_watch_seconds,duration_seconds=excluded.duration_seconds,shares=excluded.shares,saves=excluded.saves,leads=excluded.leads,sales=excluded.sales',[row.get(k) for k in fields])


def record(db,row):
    with closing(sqlite3.connect(db)) as connection, connection:
        write_observation(connection,row)
def report(db):
    with closing(sqlite3.connect(db)) as c:
        c.row_factory=sqlite3.Row; rows=[dict(r) for r in c.execute('SELECT a.* FROM observations a WHERE observed_at=(SELECT MAX(observed_at) FROM observations b WHERE a.platform=b.platform AND a.post_id=b.post_id)')]
    for r in rows:
        def ratio(a,b): return r[a]/r[b] if r[a] is not None and r[b] else None
        r['watch_fraction']=ratio('avg_watch_seconds','duration_seconds'); r['shares_per_view']=ratio('shares','views'); r['leads_per_view']=ratio('leads','views'); r['hypotheses']=[]
        if r['watch_fraction'] is not None and r['watch_fraction']<.35: r['hypotheses'].append('Explore hook and pacing; inspect retention curve and compare similar-length posts. Threshold is heuristic, not platform rule.')
        if r['impressions'] is None: r['hypotheses'].append('Reach cannot be diagnosed without distribution metrics.')
    return rows
def hyperframes(project,out,*,runtime=None,fps=None):
    project=P(project).resolve(strict=True); out=P(out).resolve()
    exe=shutil.which('hyperframes') if runtime is None else None
    if exe and P(exe).suffix.lower() not in {'.cmd','.bat'}:
        command=[exe]
    else:
        installed=(P(runtime).resolve(strict=True) if runtime else project)/'node_modules'/'hyperframes'
        node=shutil.which('node')
        if not node or not (installed/'package.json').is_file():
            raise RuntimeError('HyperFrames not found. Use an audited project-local installation on Windows.')
        bin_spec=json.loads((installed/'package.json').read_text(encoding='utf-8'))['bin']
        entry=(installed/(bin_spec['hyperframes'] if isinstance(bin_spec,dict) else bin_spec)).resolve(strict=True)
        if not entry.is_relative_to(installed.resolve()):
            raise ValueError('HyperFrames bin points outside its package')
        command=[node,str(entry)]
    if out.exists(): raise ValueError('output exists')
    if out.suffix.lower() != '.mp4': raise ValueError('output must be a new MP4')
    check_options = ['--samples=5', '--at-transitions', '--max-transition-samples=12'] if runtime else []
    try:
        run(command+['check',*check_options],cwd=project,encoding='utf-8',errors='replace')
    except subprocess.CalledProcessError as error:
        diagnostic = (error.stderr or error.stdout or '')[-2500:]
        raise RuntimeError(f'HyperFrames check failed: {diagnostic}') from error
    with tempfile.TemporaryDirectory() as folder:
        temporary=P(folder)/'render.mp4'
        options = ['--fps',str(fps)] if fps is not None else []
        if runtime:
            options += ['--workers','2']
        try:
            run(command+['render','--output',str(temporary),*options],cwd=project,encoding='utf-8',errors='replace')
        except subprocess.CalledProcessError as error:
            diagnostic = (error.stderr or error.stdout or '')[-2500:]
            raise RuntimeError(f'HyperFrames render failed: {diagnostic}') from error
        verified=probe(temporary)
        if not any(s['codec_type']=='video' for s in verified['streams']):
            raise ValueError('HyperFrames did not produce a video stream')
        with temporary.open('rb') as source, out.open('xb') as destination:
            shutil.copyfileobj(source, destination)
    return probe(out)
def main():
    p=argparse.ArgumentParser(); p.add_argument('command',choices=['doctor','probe','render','record','report','hyperframes']); p.add_argument('args',nargs='*'); a=p.parse_args(); x=a.args
    if a.command=='doctor': result={k:shutil.which(k) for k in ['ffmpeg','ffprobe','node','hyperframes','git']}
    elif a.command=='probe': result=probe(x[0])
    elif a.command=='render': result=render(json.loads(P(x[0]).read_text(encoding='utf-8-sig')),x[1])
    elif a.command=='record': record(x[0],json.loads(P(x[1]).read_text(encoding='utf-8-sig'))); result={'stored':True}
    elif a.command=='report': result=report(x[0])
    else: result=hyperframes(*x)
    print(json.dumps(result,indent=2))
if __name__=='__main__': main()
