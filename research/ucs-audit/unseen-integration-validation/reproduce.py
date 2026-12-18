"""Reproduce the five paired v0.4/upgraded renders from attributed fixture downloads."""
import importlib.util
import json
from pathlib import Path
import sys
import time

ROOT = Path.cwd()
BASE = ROOT / "work/release-v04-verify/universal-content-studio"
EDITED = ROOT / "work/ucs-creative-integration/universal-content-studio"
MEDIA = ROOT / "work/ucs-new-footage"
OUT = ROOT / "outputs/ucs-upgrade-validation"
MODEL = ROOT / "work/ucs-audit/continuation/yunet.onnx"
sys.path.insert(0, str(EDITED))
import studio
from edit_assist import frame_job, quality, sample, shortlist
from grade_assist import qualify
from intelligence import inspect_media
from media_cache import file_digest

spec = importlib.util.spec_from_file_location("baseline_studio", BASE / "studio.py")
baseline = importlib.util.module_from_spec(spec)
spec.loader.exec_module(baseline)


def build(name, bounds, tags, framing=None):
    return {"id": name, "file": str(MEDIA / f"{name.split('-')[0]}.webm"),
            "start": bounds[0], "end": bounds[1], "tags": tags, **(framing or {})}


def anchor(value, coverage=None):
    framing = {"mode": "region", "anchor": value}
    if coverage is not None:
        framing["coverage"] = coverage
    return {"framing": framing}


def face(value, scan=False, coverage=None):
    framing = {"mode": "face", "hint": value, "scan_cuts": scan}
    if coverage is not None:
        framing["coverage"] = coverage
    return {"framing": framing}


def fit():
    return {"framing": {"mode": "fit"}}


CASES = {
    "jewellery": {
        "brief": "Make a nine-second vertical craft advertisement. Open on the work, establish the maker, then return to detail. Use natural workshop sound.",
        "candidates": [
            build("jewellery-workshop", [3, 6], ["maker", "context"], fit()),
            build("jewellery-hands", [12, 15], ["handwork", "polishing"], anchor(.83)),
            build("jewellery-detail", [15.2, 18.2], ["polishing", "detail"], anchor(.79)),
        ],
        "beats": [{"handwork": 2}, {"maker": 2}, {"detail": 2}],
        "baseline": [0, 1, 2],
    },
    "product": {
        "brief": "Profile a camera motion rig in a nine-second vertical showcase. Reveal the apparatus, demonstrate motion, then show its components together.",
        "candidates": [
            build("product-rig", [16, 19], ["apparatus", "component", "spotlight"], anchor(.46, .5)),
            build("product-motion", [5.8, 8.8], ["motion", "camera"], anchor(.48, .55)),
            build("product-context", [23, 26], ["camera", "apparatus", "context"], fit()),
        ],
        "beats": [{"spotlight": 2}, {"motion": 2}, {"context": 2}],
        "baseline": [1, 0, 2],
    },
    "cinematic": {
        "brief": "Cut a nine-second portrait study of surf. Establish the shore, build with an incoming wave, then resolve on blue water. Avoid overlay titles in source.",
        "candidates": [
            build("waves-establish", [17, 20], ["shore", "context"], anchor(.52)),
            build("waves-incoming", [23, 26], ["motion", "wave"], anchor(.53)),
            build("waves-resolve", [31, 34], ["water", "resolution"], anchor(.48)),
        ],
        "beats": [{"shore": 2}, {"motion": 2}, {"resolution": 2}],
        "baseline": [0, 1, 2],
    },
    "talking-head": {
        "brief": "Make a continuous vertical excerpt introducing a farmer and the market. Preserve existing identity text and all speech, and keep context shots legible.",
        "candidates": [
            build("interview-intro", [6.2, 11.2], ["speaker", "embedded-title"], fit()),
            build("interview-market", [11.2, 20], ["speaker-audio", "market", "b-roll"], face(.48, True)),
        ],
        "beats": [{"speaker": 2}, {"b-roll": 2}],
        "baseline": [0, 1],
    },
    "documentary": {
        "brief": "Make a short portrait documentary excerpt about the frog conservation interview. Preserve a complete speech window and keep natural gestures visible.",
        "candidates": [
            build("documentary-interview", [2.16, 7.62], ["speaker", "gestures"], face(.66, coverage=.48)),
            build("documentary-detail", [10, 13.44], ["speaker", "later-detail"], face(.66)),
        ],
        "beats": [{"gestures": 2}],
        "baseline": [0],
    },
}


def analyze_audio(path):
    output = studio.run(["ffmpeg", "-nostdin", "-hide_banner", *studio.local_input(path), "-vn",
                         "-af", "ebur128=peak=true", "-f", "null", "-"])
    return output.stderr.rsplit("Summary:", 1)[-1].strip()


def use_grade(case, clips):
    if case not in {"cinematic", "product"}:
        return None
    target = clips[1]
    reference = clips[0]
    frames = [sample(item["file"], item["start"], item["end"], 4, 320, 180)
              for item in (target, reference)]
    subject = [.28, .23, .68, .68] if case == "product" else [.37, .32, .65, .66]
    evidence, lut = qualify(*frames, [.1, .18, .9, .78], [.1, .18, .9, .78], [subject])
    if lut is not None:
        lut_file = OUT / f"{case}-grade.json"
        lut_file.write_text(json.dumps(lut), encoding="utf-8")
        target["grade_lut"] = str(lut_file)
    return evidence


def render_pair(name, job):
    candidates = job["candidates"]
    metadata = {item["id"]: item for item in candidates}
    measured = {item["id"]: quality(sample(item["file"], item["start"], item["end"], 6, 320, 180))
                for item in candidates}
    options = {"size": [360, 640], "fps": 25}
    rankings = [shortlist(candidates, beat, measure=lambda item: measured[item["id"]])
                for beat in job["beats"]]
    selected = [metadata[rank["candidates"][0]["id"]] for rank in rankings]
    base_clips = [dict(candidates[index]) for index in job["baseline"]]
    base_plan = {**options, "clips": [{k: v for k, v in item.items() if k != "framing"}
                                    for item in base_clips]}
    start = time.perf_counter()
    framed = frame_job({**options, "clips": selected}, MODEL, ROOT / "work/ucs-new-footage/cache.db")
    grade = use_grade(name, framed["plan"]["clips"])
    analysis_seconds = round(time.perf_counter()-start, 3)
    evidence = {
        "case": name,
        "brief": job["brief"],
        "candidate_labels": candidates,
        "rankings": rankings,
        "baseline_order": [item["id"] for item in base_clips],
        "upgrade_order": [item["id"] for item in selected],
        "reframe": framed["framing"],
        "grade": grade,
        "analysis_seconds": analysis_seconds,
        "deterministic_model_calls": 0,
        "rank_payload_bytes": len(json.dumps(rankings, separators=(",", ":")).encode()),
    }
    for label, module, plan in (("baseline", baseline, base_plan), ("upgrade", studio, framed["plan"])):
        path = OUT / f"{name}-{label}.mp4"
        start = time.perf_counter()
        info = module.render(plan, path)
        evidence[label] = {"render_seconds": round(time.perf_counter()-start, 3),
                           "seconds": float(info["format"]["duration"]),
                           "integrated_summary": analyze_audio(path)}
    return evidence


def measure_cut_clip(media, start, end, hint):
    from edit_assist import face_detector, choose_crop
    from object_track import modules
    cv2, _ = modules()
    cuts = inspect_media(media, cache=ROOT / "work/ucs-new-footage/cache.db")["scene_candidates"]
    detector = face_detector(MODEL, 640, 360)
    hz = 12
    all_frames = sample(media, start, end, hz)
    boxes = [detector(cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)) for frame in all_frames]
    boundaries = [start, *(t for t in cuts if start+.28 < t < end-.28), end]
    results = []
    for left, right in zip(boundaries, boundaries[1:]):
        a, b = round((left-start)*hz), round((right-start)*hz)
        anchor, evidence = choose_crop(boxes[a:b], hint, .316, hz)
        results.append({"window": [left, right], "crop_anchor": anchor, **evidence})
    anchor, evidence = choose_crop(boxes, hint, .316, hz)
    return {"source_sha256": file_digest(media), "sampling_hz": hz,
            "window": [start, end], "automatic_cuts": [t for t in cuts if start <= t <= end],
            "single_pass": {"crop_anchor": anchor, **evidence}, "per_cut": results}


def cut_experiment():
    assembled = MEDIA / "new-cut-control.mp4"
    if not assembled.exists():
        clips = [build("product-slate", [16, 18], []), build("documentary-speaker", [2.2, 5.2], []),
                 build("waves-slate", [17, 19], [])]
        baseline.render({"size": [640, 360], "fps": 25, "clips": clips}, assembled)
    native = measure_cut_clip(MEDIA / "interview.webm", 6.2, 20., .45)
    control = measure_cut_clip(assembled, 0., 7., .66)
    control["planned_cut_seconds"] = [2., 5.]
    return {"native_interview_montage": native, "known_cuts_on_assembled_real_footage": control}


def rank_experiment():
    cases = [CASES["product"], CASES["jewellery"]]
    reports = []
    for case in cases:
        candidates = case["candidates"]
        measurements = {row["id"]: quality(sample(row["file"], row["start"], row["end"], 6, 320, 180))
                        for row in candidates}
        for weights in (case["beats"][0], case["beats"][-1]):
            ranked = shortlist(candidates, weights, 3, measure=lambda row: measurements[row["id"]])
            technical = min(measurements, key=lambda id: measurements[id]["roughness"])
            reports.append({"weights": weights, "observed_tags": {r["id"]: r["tags"] for r in candidates},
                            "brief_top": ranked["candidates"][0]["id"], "steadiness_top": technical,
                            "ranking": ranked})
    return reports


def grade_guard_experiment():
    source = sample(MEDIA / "documentary.webm", 2.2, 6.2, 4, 320, 180)
    reference = sample(MEDIA / "waves.webm", 23, 27, 4, 320, 180)
    receipt, _ = qualify(source, reference, [.52, .16, .79, .66], [.10, .20, .80, .80],
                         [[.57, .22, .75, .58]])
    return {"case": "interview-skin-versus-ocean-reference", **receipt}


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "research":
        probe = {"brief_ranking": rank_experiment(), "cut_reframe": cut_experiment(),
                 "colour_guard": grade_guard_experiment()}
        (OUT / "new-footage-research.json").write_text(json.dumps(probe, indent=2), encoding="utf-8")
    else:
        for name, case in CASES.items():
            output = OUT / f"{name}-comparison.json"
            if not output.exists():
                result = render_pair(name, case)
                output.write_text(json.dumps(result, indent=2), encoding="utf-8")
                print(name, result["baseline"]["render_seconds"], result["upgrade"]["render_seconds"], flush=True)
