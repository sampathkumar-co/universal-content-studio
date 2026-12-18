"""Local evidence tools. No network or external Python dependencies."""
import argparse, json, sqlite3, statistics, pathlib, re, datetime
from contextlib import closing
from media_cache import file_digest, inspect_cached
from studio import local_input, probe, run, write_observation, report
P=pathlib.Path

def inspect_media(path, cache=None):
    p=P(path).resolve(strict=True)
    if cache is not None:
        return inspect_cached(p, cache, measure_media)
    return measure_media(p, file_digest(p))


def measure_media(p, digest):
    meta=probe(p)
    if not any(s['codec_type']=='video' for s in meta['streams']): raise ValueError('video required')
    result=run(['ffmpeg','-nostdin','-hide_banner','-nostats',*local_input(p),'-vf',"blackdetect=d=0.2:pix_th=0.10,select='gt(scene,0.35)',showinfo",'-an','-f','null','-'])
    cuts=[float(x) for x in re.findall(r'pts_time:([0-9.]+)',result.stderr)]
    black=[dict(start=float(a),end=float(b)) for a,b in re.findall(r'black_start:([0-9.]+) black_end:([0-9.]+)',result.stderr)]
    audio=None
    if any(s['codec_type']=='audio' for s in meta['streams']):
        r=run(['ffmpeg','-nostdin','-hide_banner','-nostats',*local_input(p),'-vn','-af','volumedetect','-f','null','-'])
        audio={k:v for k,v in re.findall(r'(mean_volume|max_volume):\s*([^\n]+)',r.stderr)}
    return dict(sha256=digest,duration=float(meta['format']['duration']),scene_candidates=cuts,black_intervals=black,audio=audio,limitations='Heuristic scene candidates, not semantic shots or creative quality.')

def compare(db):
    rows=report(db); groups={}
    for r in rows:
        key=(r['platform'],r['concept'] or 'unknown')
        groups.setdefault(key,[]).append(r)
    result=[]
    for (platform,concept),rs in sorted(groups.items()):
        metrics={}
        for field in ['impressions','views','watch_fraction','shares_per_view','leads_per_view']:
            vals=[r[field] for r in rs if r[field] is not None]
            metrics[field]={'median':statistics.median(vals) if vals else None,'n':len(vals)}
        result.append(dict(platform=platform,concept=concept,posts=len(rs),metrics=metrics))
    return {'groups':result,'warning':'Descriptive only. Match post age, format, duration and paid distribution before comparing; no causal or viral predictions.'}

def import_rows(db,path):
    rows=json.loads(P(path).read_text(encoding='utf-8-sig'))
    if not isinstance(rows,list): raise ValueError('JSON array required')
    with closing(sqlite3.connect(db)) as connection, connection:
        connection.execute('BEGIN')
        for r in rows:
            t=datetime.datetime.fromisoformat(r['observed_at'].replace('Z','+00:00'))
            if t.utcoffset() is None: raise ValueError('timestamp must include timezone')
            r['observed_at']=t.astimezone(datetime.timezone.utc).isoformat()
            write_observation(connection,r)
    return {'imported':len(rows)}

def resolve_status():
    try:
        import DaVinciResolveScript as api
    except ImportError: return {'connected':False,'reason':'Resolve scripting module unavailable'}
    app=api.scriptapp('Resolve')
    if not app: return {'connected':False,'reason':'Resolve not reachable'}
    project=app.GetProjectManager().GetCurrentProject()
    return {'connected':True,'version':app.GetVersionString(),'project':project.GetName() if project else None}

def main():
    p=argparse.ArgumentParser(); p.add_argument('command',choices=['inspect','compare','import','resolve-status']); p.add_argument('args',nargs='*')
    p.add_argument('--cache',type=P,help='Project-local SQLite cache for inspect')
    a=p.parse_args()
    f={'inspect':inspect_media,'compare':compare,'import':import_rows,'resolve-status':resolve_status}[a.command]
    if a.cache is not None and a.command != 'inspect':
        p.error('--cache applies only to inspect')
    result=f(*a.args,cache=a.cache) if a.command == 'inspect' else f(*a.args)
    print(json.dumps(result,indent=2))
if __name__=='__main__': main()
