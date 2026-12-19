"""Compile observed story beats, reference design notes and approved music markers."""
import argparse
from copy import deepcopy
import json
from pathlib import Path

from audio_finish import setting
from edit_assist import shortlist
from transitions import TRANSITIONS

TITLES = ("editorial", "documentary", "product")
RUBRIC = ("story", "rhythm", "typography", "framing", "colour", "audio")


def join(entry, fps, role):
    authored = entry.get("join", {"type": "cut", "frames": 0})
    name, frames = authored["type"], authored["frames"]
    if type(frames) is not int or not ((name == "cut" and frames == 0) or
                                      (name in TRANSITIONS and 2 <= frames <= fps)):
        raise ValueError("Use a cut or a short approved overlap")
    if role == "speech" and frames:
        raise ValueError("Avoid overlapping intelligible speech; specify a hard cut or prepare a J/L cut separately")
    return authored


def compile_story(job):
    fps = job.get("fps", 30)
    if type(fps) is not int or fps not in (24, 25, 30, 60):
        raise ValueError("Unsupported integer frame rate")
    if not 1 <= len(job["beats"]) <= 12:
        raise ValueError("Provide 1–12 ordered narrative beats")
    music = sorted({round(setting(s, 0, 600, "music accent seconds") * fps)
                    for s in job.get("music_accents", [])})
    ref = job.get("reference", {})
    pacing = ref.get("pacing_profile", {})
    timing = ref.get("beat_weights", pacing.get("shot_seconds", []) if ref.get("match_cadence") else [])
    if ref.get("match_cadence") and not timing:
        raise ValueError("Cadence requires an inspected reference profile or explicit beat weights")
    if timing and len(timing) != len(job["beats"]):
        raise ValueError("Reference beat weights need one value per beat")
    design = ref.get("title_style", "editorial")
    if design not in TITLES:
        raise ValueError("Unknown title family")
    ratios = [setting(x, .1, 20, "reference beat weight") for x in timing]
    budget = setting(job.get("duration", 12), 1, 300, "story target length")
    selected, overlaps, evidence = [], [], []
    timeline = 0
    for index, beat in enumerate(job["beats"]):
        by_id = {c["id"]: c for c in beat["candidates"]}
        required = beat.get("required_tags", [])
        if not isinstance(required, list) or any(not isinstance(tag, str) for tag in required):
            raise ValueError("required_tags must be a list of observed tags")
        ordered = [item for item in beat["candidates"] if set(required).issubset(item["tags"])]
        if beat.get('exclude_rejected', True):
            ordered = [item for item in ordered if item.get('triage') != 'reject' or item.get('protected')]
        if not ordered:
            raise ValueError(f"No qualified candidate for {beat['purpose']}; inspect triage or protect an intentional shot.")
        ordered = sorted(ordered, key=lambda item: item.get('triage') == 'review')
        if selected:
            # At equal relevance, prefer a distinct angle over a repeat of the exact source range.
            def repeats_previous(item):
                previous = selected[-1]
                return (item["file"] == previous["file"]
                        and item["start"] < previous["end"] and item["end"] > previous["start"])
            ordered = sorted(ordered, key=lambda item: (item.get('triage') == 'review', repeats_previous(item)))
        result = shortlist(ordered, beat["weights"])
        winner = result["candidates"][0]
        if not winner["matched"]:
            raise ValueError(f"No observed evidence matches beat {beat['purpose']}")
        candidate = by_id[winner["id"]]
        role = beat.get("role", "picture")
        boundary = join(beat, fps, role)
        if not index and boundary["frames"]:
            raise ValueError("The first beat has no preceding clip")
        tail = join(job["beats"][index+1], fps, job["beats"][index+1].get("role", "picture"))["frames"] if index+1 < len(job["beats"]) else 0
        if index and boundary["frames"] and job["beats"][index-1].get("role") == "speech":
            raise ValueError("A picture overlap cannot cut the previous speech beat")
        start = setting(candidate["start"], 0, 14400, "source in")
        available = math_floor_frames(setting(candidate["end"] - start, .08, 300, "source span"), fps)
        default_seconds = budget * ratios[index] / sum(ratios) if ratios else available / fps
        desired = round(setting(beat.get("seconds", default_seconds), .08, 300, "beat seconds") * fps)
        slack = 0 if role == "speech" else round(setting(beat.get("slack", .15), 0, .5, "beat slack") * fps)
        length = available if role == "speech" else min(available, max(1, desired))
        first_frame = timeline - boundary["frames"]
        intended_end = first_frame + length
        valid_marks = [mark for mark in music if abs(mark - intended_end) <= slack
                       and boundary["frames"] + tail < mark - first_frame <= available]
        accent = min(valid_marks, key=lambda t: (abs(t - intended_end), t), default=None)
        if accent is not None:
            length = accent - first_frame
        if length <= boundary["frames"] + tail:
            raise ValueError("A source beat is too short for its approved overlaps")
        timeline = first_frame + length
        part = {"file": candidate["file"], "start": start, "end": round(start + length/fps, 8)}
        anchor = candidate.get("crop_anchor", ref.get("crop_anchor"))
        if "protected_region" in candidate:
            part["protected_region"] = candidate["protected_region"]
            for key in ("crop_coverage", "region_margin"):
                if key in candidate:
                    part[key] = candidate[key]
        elif candidate.get("native_fit"):
            part["native_fit"] = True
        elif anchor is not None:
            part["crop_anchor"] = setting(anchor, 0, 1, "composition anchor")
            if "crop_coverage" in candidate:
                part["crop_coverage"] = setting(candidate["crop_coverage"], .25, 1, "composition coverage")
        if "motion" in candidate:
            part["motion"] = candidate["motion"]
        if "speed" in candidate:
            speed = setting(candidate["speed"], .5, 2, "shot speed")
            if speed != 1 and role == "speech":
                raise ValueError("Keep intelligible speech at natural speed")
            if start + length * speed / fps > candidate["end"] + 1e-7:
                raise ValueError("Retime needs more source frames for the selected beat")
            part["speed"] = speed
            part["end"] = round(start + length * speed / fps, 8)
        selected.append(part)
        if index:
            overlaps.append(boundary)
        evidence.append({"purpose": beat["purpose"], "emotion": beat.get("emotion"),
                         "source_id": winner["id"], "evidence_tags": winner["matched"],
                         "first_frame": first_frame, "end_frame": timeline, "music_mark": accent,
                         "unsnapped_end_frame": intended_end, "join": boundary["type"]})
    plan = {"size": job.get("size", [1080, 1920]), "fps": fps, "clips": selected}
    if "encoder" in job:
        plan["encoder"] = job["encoder"]
    if any(boundary["frames"] for boundary in overlaps):
        plan["transitions"] = overlaps
    title = {**job.get("title", {}), "style": design}
    if "title_position" in ref:
        title.setdefault("position", ref["title_position"])
    return {"plan": plan, "beats": evidence, "duration_frames": timeline, "title": title,
            "reference_axes": {key: ref[key] for key in ("beat_weights", "title_style", "title_position", "crop_anchor")
                               if key in ref}}


def math_floor_frames(seconds, fps):
    return int(seconds * fps + 1e-7)


def review_pair(before, after, attempts):
    """Decide whether to adopt a candidate scored independently under the same brief."""
    if type(attempts) is not int or not 1 <= attempts <= 2:
        raise ValueError("An edit may have at most two review corrections")
    if before["brief_id"] != after["brief_id"] or before["candidate_id"] == after["candidate_id"]:
        raise ValueError("Use distinct candidates scored against the same brief")
    missing = [key for key in RUBRIC if any(data["scores"].get(key) is None for data in (before, after))]
    changes = {key: setting(after["scores"][key], 1, 5, key) -
               setting(before["scores"][key], 1, 5, key) for key in RUBRIC if key not in missing}
    for data in (before, after):
        if not data.get("evidence") or type(data.get("delivery_pass")) is not bool:
            raise ValueError("Provide time-coded evidence and an explicit delivery check")
    accepted = not missing and after["delivery_pass"] and min(changes.values()) >= 0 and sum(changes.values()) >= 1
    return {"decision": "review_pending" if missing else "adopt" if accepted else "retain",
            "rubric_change": changes, "unrated": missing,
            "remaining_attempts": 2 - attempts}


def correction(delivery, finding, attempt):
    if type(attempt) is not int or not 1 <= attempt <= 2:
        raise ValueError("At most two independently checked revisions")
    candidate = deepcopy(delivery)
    duration = setting(candidate["seconds"], 1, 3600, "delivery length")
    timestamp = setting(finding["seconds"], 0, duration, "evidence timestamp")
    issue = finding["issue"]
    if issue == "title_subject_overlap":
        title = candidate["titles"][finding["index"]]
        start = title.get("start", 0)
        if not start <= timestamp < start + title["length"]:
            raise ValueError("The marked title is absent at the evidence timestamp")
        available = finding["free_position"]
        if available not in ("top", "bottom") or available == title.get("position", "bottom"):
            raise ValueError("Mark the other safe title region")
        title["position"] = available
    elif issue == "music_masks_dialogue":
        music = candidate["sound"]["music"]
        music["gain_db"] = max(-30, setting(music.get("gain_db", -13), -30, 8, "music gain") - 3)
    else:
        raise ValueError("Unsupported correction. Keep the original and review manually.")
    return {"candidate": candidate, "finding": finding, "attempt": attempt,
            "remaining_attempts": 2-attempt, "requires_independent_review": True}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["compile", "review", "correct"])
    parser.add_argument("job", type=Path)
    parser.add_argument("report", type=Path)
    args = parser.parse_args()
    values = json.loads(args.job.read_text(encoding="utf-8-sig"))
    if args.command == "compile":
        result = compile_story(values)
    elif args.command == "review":
        result = review_pair(values["before"], values["after"], values["attempt"])
    else:
        result = correction(values["delivery"], values["finding"], values["attempt"])
    with args.report.open("x", encoding="utf-8") as handle:
        json.dump(result, handle, indent=2, ensure_ascii=False)


if __name__ == "__main__":
    main()
