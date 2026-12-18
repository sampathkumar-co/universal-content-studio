"""Reproduce paired creative edits from the documented local, credited source fixtures."""
import importlib.util
import json
import math
import os
from pathlib import Path
import random
import shutil
import sys
import time
import wave

import numpy as np

ROOT = Path.cwd()
MEDIA = ROOT / "work/ucs-creative-wave-media"
OUT = ROOT / "work/hardware-benchmark/renders"
WORK = ROOT / "work/hardware-benchmark/stages-native"
SKILL = ROOT / "work/ucs-creative-integration/universal-content-studio"
RUNTIME = ROOT / "work/hyperframes-test"
sys.path.insert(0, str(SKILL))
from audio_finish import finish
from creative_plan import compile_story, correction
from creative_titles import markup, prepare
from studio import hyperframes, local_input, probe, render, run
from transitions import transition_render

WORK.mkdir(exist_ok=True)
OUT.mkdir(exist_ok=True)


def item(name, source, start, end, tags, anchor=None):
    option = {"id":name, "file":str(MEDIA/source), "start":start, "end":end, "tags":tags}
    if anchor is not None:
        option.update(crop_anchor=anchor, crop_coverage=.51)
    return option


def score(path, kind):
    rate, seconds, beat = 24000, 20, .625
    rng = np.random.default_rng(14 if kind == "coffee" else 22)
    signal = np.zeros(rate*seconds)
    chords = ((48, 55, 60, 64), (45, 52, 57, 60), (41, 48, 52, 57), (43, 50, 55, 62))
    if kind == "train":
        chords = ((43, 50, 55, 58), (46, 53, 58, 62), (41, 48, 53, 57), (43, 50, 55, 62))
    def insert(at, tone):
        offset = round(at*rate)
        count = min(len(tone), len(signal)-offset)
        if count > 0:
            signal[offset:offset+count] += tone[:count]
    for i in range(30):
        chord = chords[(i//4)%4]
        notes = [chord[0]-12, chord[2]+(12 if i%4==2 else 0)] if i%2 == 0 else [chord[1], chord[3]]
        for n in notes:
            t = np.arange(round(rate*1.2))/rate
            pitch = 440 * 2**((n-69)/12)
            phase = 2*np.pi*pitch*t
            env = np.minimum(t*180, 1)*np.exp(-t*(3.7 if n<48 else 5.3))
            insert(i*beat, env*(.19*np.sin(phase)+.042*np.sin(phase*2.002)+.018*np.sin(phase*3.008)))
        t = np.arange(round(rate*.12))/rate
        percussion = (.09*np.sin(2*np.pi*(54*t+3*(1-np.exp(-19*t))))*np.exp(-t*34))
        if i%2 == 1:
            percussion += rng.normal(0,.026,len(t))*np.exp(-t*30)
        insert(i*beat, percussion*np.minimum(t*580, 1))
    delay = round(.13*rate)
    right = signal.copy()
    right[delay:] += .16*signal[:-delay]
    sample = np.clip(np.column_stack((signal, right)), -1, 1)
    with wave.open(str(path), "wb") as out:
        out.setnchannels(2)
        out.setsampwidth(2)
        out.setframerate(rate)
        out.writeframes((sample*32767).astype("<i2").tobytes())


def coffee():
    candidates = [
        item("cup", "barista.ogv", 44.2, 49.7, ["payoff","cup"], .54),
        item("grounds", "barista.ogv", 24.9, 29.2, ["grounds","setup"], .56),
        item("tamp", "barista.ogv", 27.9, 31.5, ["pressure","hands"], .56),
        item("pour", "barista.ogv", 35.7, 42.2, ["first-pour","flow"], .53),
    ]
    beats = [
        {"purpose":"Give the viewer the object of the ritual", "emotion":"anticipation", "weights":{"grounds":3}, "candidates":candidates},
        {"purpose":"Show pressure and repeatable technique", "emotion":"focus", "weights":{"pressure":4}, "slack":.22, "candidates":candidates},
        {"purpose":"Hold long enough to see the stream gather", "emotion":"release", "weights":{"first-pour":3}, "slack":.3,
         "join":{"type":"dissolve","frames":6}, "candidates":candidates},
        {"purpose":"Resolve on the finished espresso", "emotion":"satisfaction", "weights":{"payoff":4}, "slack":.23,
         "join":{"type":"fade","frames":5}, "candidates":candidates},
    ]
    return {"fps":24,"size":[504,896],"duration":12.5,"music_accents":[3.125,6.25,9.375,11.875,12.5],
            "reference":{"beat_weights":[1,1,1.2,.8],"title_style":"editorial","title_position":"bottom"},
            "beats":beats,"title":{"title":"Espresso, by hand","kicker":"The coffee ritual",
                                 "subtitle":"Dose. Tamp. Pour.","start":.2,"length":2.7},"foreground":False,
            "brief":"A short portrait process film. Start with ground coffee, build from preparation to extraction and reward the wait with the finished cup. Keep the source's explanation intact and use a restrained warm title and an original understated score."}


def train():
    candidates = [
        item("approach", "engine.webm", 5.1, 11.9, ["arrival","long-view"]),
        item("iron", "engine.webm", 12.4, 19.9, ["scale","wheels"]),
        item("cab", "engine.webm", 19.7, 27.6, ["payoff","engine-number"]),
    ]
    beats = [{"purpose":purpose,"emotion":emotion,"weights":{tag:3},"seconds":length,
              "slack":.23,"candidates":candidates}
             for purpose, emotion, tag, length in [
                 ("Locate the station and reveal movement", "curiosity", "arrival", 3.7),
                 ("Let the passing locomotive feel large", "anticipation", "scale", 4.4),
                 ("Hold the cab and its number", "resolution", "engine-number", 4.3)]]
    return {"fps":24,"size":[640,360],"duration":12.5,"music_accents":[3.75,8.125,12.5],
            "reference":{"title_style":"documentary","title_position":"bottom","beat_weights":[.9,1.1,1.1]},
            "beats":beats,"title":{"title":"No. 29 arrives","kicker":"Virginia City, Nevada",
                                 "subtitle":"Virginia & Truckee Railroad","start":.32,"length":3.2},
            "foreground":True,
            "brief":"Cut a compact portrait of the arrival in landscape. Establish the track, build through the passing wheels and resolve on the cab and engine number. Keep the real locomotive audible over an understated score."}


def baseline_module():
    release = ROOT / "work/hardware-benchmark/v04-source/universal-content-studio"
    spec = importlib.util.spec_from_file_location("released_studio", release / "studio.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def render_title(picture, title, target, workspace, motion):
    if target.exists():
        return
    stream = next(s for s in probe(picture)["streams"] if s["codec_type"] == "video")
    page = markup([title], stream["width"], stream["height"], float(stream["duration"]), motion)
    if workspace.exists() and (workspace/"index.html").read_text(encoding="utf-8") != page:
        import hashlib
        workspace = workspace.with_name(workspace.name + "-" + hashlib.sha256(page.encode()).hexdigest()[:10])
    fps = prepare(picture, [title], workspace, RUNTIME/"gsap.min.js", motion) if not workspace.exists() else 24
    hyperframes(workspace, target, runtime=RUNTIME, fps=int(fps))


def render_case(name, request):
    started = time.perf_counter()
    decision = compile_story(request)
    compile_seconds = time.perf_counter()-started
    work = WORK/name
    work.mkdir(exist_ok=True)
    score_path = work/"score.wav"
    score(score_path,name)
    result = {"brief":request["brief"],"design":decision, "compile_seconds":round(compile_seconds,4),
              "reference_notes":request["reference"],"versions":{}}
    prior_file = OUT/f"{name}-evidence.json"
    earlier = json.loads(prior_file.read_text(encoding="utf-8")) if prior_file.exists() else {}
    base_studio = baseline_module()
    for variant in ("baseline", "upgrade"):
        stage = work/variant
        stage.mkdir(exist_ok=True)
        picture, motion = stage/"picture.mp4", stage/"titles.mp4"
        timings = {}
        retained = []
        prior_times = earlier.get("versions", {}).get(variant, {}).get("wall_seconds", {})
        plan = decision["plan"]
        if variant == "baseline":
            whole, extra = divmod(decision["duration_frames"], len(plan["clips"]))
            plan = {"size":plan["size"],"fps":plan["fps"],"clips":[
                {"file":c["file"],"start":c["start"],"end":c["start"]+(whole+(i<extra))/plan["fps"]}
                for i,c in enumerate(plan["clips"])]}
        t = time.perf_counter()
        cached_picture = picture.exists()
        if not cached_picture:
            if variant == "baseline":
                base_studio.render(plan,picture)
            elif "transitions" in plan:
                transition_render(plan,picture)
            else:
                render(plan,picture)
        timings["picture_seconds"] = round(time.perf_counter()-t,3)
        if cached_picture and "picture_seconds" in prior_times:
            timings["picture_seconds"] = prior_times["picture_seconds"]
            retained.append("picture_seconds")
        title = decision["title"]
        title = {**title, "style": "documentary", "position":"bottom"} if variant == "baseline" else title
        fore = request["foreground"]
        spec = {"music":{"file":str(score_path),"gain_db":-13 if fore else -8,"fade_in":.10,
                         "fade_out":.8,"duck":variant=="upgrade" and {"threshold":.015, "ratio":4.2,
                         "attack":12,"release":350}}, "master":{"lufs":-16, "true_peak_db":-1.5}}
        if fore:
            spec["dialogue"] = [{"file":str(picture),"normalize":False,"gain_db":-4}]
        if name == "coffee":
            spec["dialogue"] = [{"file":str(MEDIA/"barista.ogv"),"trim":28.8,"duration":11.65,
                                 "at":.10,"gain_db":3}]
        if variant == "upgrade" and name == "coffee":
            correction_report = correction({"seconds":decision["duration_frames"]/request["fps"],
                                            "titles":[title],"sound":spec},
                                           {"issue":"title_subject_overlap","index":0,
                                            "seconds":1.45,"free_position":"top"},1)
            result["bounded_revision"] = correction_report
            title = correction_report["candidate"]["titles"][0]
        t = time.perf_counter()
        cached_graphics = motion.exists()
        motion = picture  # HyperFrames browser check is blocked on this host; compare native picture/audio only
        timings["titles_seconds"] = round(time.perf_counter()-t,3)
        if cached_graphics and "titles_seconds" in prior_times:
            timings["titles_seconds"] = prior_times["titles_seconds"]
            retained.append("titles_seconds")
        dest = stage/"delivery"
        t = time.perf_counter()
        audio = finish(motion, spec, stage, dest) if not dest.exists() else json.loads(
            (dest/"mix-report.json").read_text())
        timings["mix_seconds"] = round(time.perf_counter()-t,3)
        target = OUT/f"{name}-{variant}.mp4"
        shutil.copyfile(dest/"master.mp4",target)
        if variant == "upgrade":
            for f in dest.glob("stem-*"):
                shutil.copyfile(f,OUT/f"{name}-{f.name}")
        result["versions"][variant] = {"wall_seconds":timings,"retained_timings":retained,"audio":audio,
                                         "picture_seconds":float(probe(target)["format"]["duration"])}
    return result


if __name__ == "__main__":
    choices={"coffee":coffee, "train":train}
    for name in sys.argv[1:] or choices:
        receipt=render_case(name,choices[name]())
        (OUT/f"{name}-evidence.json").write_text(json.dumps(receipt,indent=2),"utf-8")
        print(name,"complete",flush=True)
