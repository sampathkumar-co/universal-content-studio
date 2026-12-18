"""Research-only held-out ranking and grade comparisons, with no tuning on new labels."""
import json
import sys
from collections import defaultdict
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
ASSETS = Path("work/ucs-audit/heldout")
sys.path.insert(0, str(HERE.parent / "real-footage"))
from compare_footage import (color_match, crop_content, fields, file_sha, frame_eq, frames,
                             ndcg, ordering, rank_metrics, v04_controls)


def rank(jobs):
    results = []
    aggregate = defaultdict(list)
    feature_cache = {}
    for job in jobs:
        source = ASSETS / job["source"]
        key = (source, tuple(map(tuple, job["windows"])))
        if key not in feature_cache:
            feature_cache[key] = [rank_metrics(frames(source, a, b, rate=6), 6)
                                  for a, b in job["windows"]]
        features = feature_cache[key]
        scores = {}
        for name, order in ordering(features).items():
            grades = job["grades"]
            scores[name] = {"order_zero_based": order, "ndcg_at_3": ndcg(order, grades),
                            "best_first": grades[order[0]] == max(grades),
                            "best_in_top_2": max(grades[i] for i in order[:2]) == max(grades)}
            aggregate[name].append(scores[name])
        results.append({**job, "sha256": file_sha(source), "scores": scores, "features": features})
    return {"cases": results, "aggregate": {
        name: {"avg_ndcg_at_3": round(float(np.mean([r["ndcg_at_3"] for r in rows])), 4),
               "best_first": sum(r["best_first"] for r in rows),
               "best_in_top_2": sum(r["best_in_top_2"] for r in rows), "briefs": len(rows)}
        for name, rows in aggregate.items()}}


def candidate_grades(calibration_source, calibration_reference, evaluation):
    source = [crop_content(image) for image in calibration_source]
    reference = [crop_content(image) for image in calibration_reference]
    lgg, sat, curves = color_match.match(source, reference)["_tables"]
    eq = v04_controls(source, reference)
    return {"identity": evaluation,
            "v04_eq": [frame_eq(image, **eq) for image in evaluation],
            "openkatana_lgg": [color_match.apply(image, lgg, sat) for image in evaluation],
            "openkatana_curves": [color_match.apply(image, curves) for image in evaluation]}


def center_patch(image):
    h, w = image.shape[:2]
    return image[h//4:3*h//4, w//4:3*w//4].astype(float)


def restore(jobs):
    results = []
    sheets = []
    for job in jobs:
        source = ASSETS / job["source"]
        original = frames(source, *job["range"], rate=4)
        disturbed = [frame_eq(image, *job["distort"]) for image in original]
        calibration = list(range(3))
        held_out = list(range(4, len(original)))
        variants = candidate_grades([disturbed[i] for i in calibration],
                                    [original[i] for i in calibration],
                                    [disturbed[i] for i in held_out])
        scores = {}
        for algorithm, images in variants.items():
            distances = [float(np.mean(np.abs(center_patch(expected)-center_patch(image))))
                         for expected, image in zip(original[held_out], images)]
            scores[algorithm] = {"center_rgb_mae": round(float(np.mean(distances)), 4),
                                 "per_frame": distances}
        shown = len(held_out) // 2
        sheets.append([original[held_out[shown]], *[images[shown] for images in variants.values()]])
        results.append({**job, "sha256": file_sha(source), "calibration": calibration,
                        "held_out": held_out, "scores": scores})
    write_sheet("heldout-recovery.jpg", sheets, ["Original", "Distorted", "v0.4 EQ", "LGG", "Curves"])
    return results


def inset_diagnostic(job):
    # Post-hoc control measured inside the visible interview tile to exclude rounded corners.
    source = frames(ASSETS / job["source"], *job["range"], rate=4)
    disturbed = [frame_eq(image, *job["distort"]) for image in source]
    region = (slice(83, 127), slice(92, 228))
    clean = [image[region].copy() for image in source]
    observed = [image[region].copy() for image in disturbed]
    full = candidate_grades(disturbed[:3], source[:3], disturbed[4:])
    inset = candidate_grades(observed[:3], clean[:3], observed[4:])
    def mae(images):
        return round(float(np.mean([np.mean(np.abs(expected.astype(float) - actual))
                                    for expected, actual in zip(clean[4:], images)])), 4)
    return {"source": job["source"], "region_xyxy": [92, 83, 228, 127],
            "scope": "Post-hoc. Both columns score the same manually isolated inset pixels.",
            "full_calibration_inset_score": {name: mae([image[region] for image in images])
                                              for name, images in full.items()},
            "inset_calibration_inset_score": {name: mae(images) for name, images in inset.items()}}


def patch(frame, roi):
    a, b, c, d = roi
    inner = frame[30:210]  # 320x180 content centred on the 320x240 ranking image
    h, w = inner.shape[:2]
    return inner[round(b*h):round(d*h), round(a*w):round(c*w)]


def transfer(jobs):
    results = []
    sheets = []
    for job in jobs:
        source_path = ASSETS / job["source"]
        ref_path = ASSETS / job["reference"]
        source = frames(source_path, *job["source_range"], rate=4)
        ref = frames(ref_path, *job["reference_range"], rate=4)
        variants = candidate_grades(source[:3], ref[:3], source[4:])
        target = np.array(fields(ref[4:]))
        scores = {}
        for algorithm, images in variants.items():
            global_delta = np.abs(np.array(fields(images)) - target)
            subject_delta = [float(np.mean(np.abs(patch(a, job["roi"]).astype(float) -
                                                  patch(b, job["roi"]).astype(float))))
                             for a, b in zip(images, source[4:])]
            scores[algorithm] = {"gap_luma": round(float(global_delta[0]), 5),
                                 "gap_luma_std": round(float(global_delta[1]), 5),
                                 "gap_saturation": round(float(global_delta[2]), 5),
                                 "source_subject_rgb_drift": round(float(np.mean(subject_delta)), 3)}
        sheets.append([ref[4], *[images[0] for images in variants.values()]])
        results.append({**job, "source_sha256": file_sha(source_path), "reference_sha256": file_sha(ref_path),
                        "calibration_indices": [0, 1, 2], "scored_indices_start": 4, "scores": scores})
    write_sheet("heldout-transfer.jpg", sheets, ["Reference", "Source", "v0.4 EQ", "LGG", "Curves"])
    return results


def write_sheet(filename, rows, names):
    output = []
    for row in rows:
        panels = []
        for image, name in zip(row, names):
            panel = cv2.cvtColor(image, cv2.COLOR_RGB2BGR)
            cv2.rectangle(panel, (0, 0), (320, 24), (0, 0, 0), -1)
            cv2.putText(panel, name, (6, 17), 0, .52, (255, 255, 255), 1)
            panels.append(panel)
        output.append(np.concatenate(panels, axis=1))
    cv2.imwrite(str(HERE / filename), np.concatenate(output, axis=0))


if __name__ == "__main__":
    design = json.loads((HERE / "labels.json").read_text(encoding="utf-8-sig"))
    out = {
        "heldout_ranking": rank(design["ranking"]),
        "same_shot_recovery": restore(design["grade_holdout"]),
        "inset_diagnostic": inset_diagnostic(next(job for job in design["grade_holdout"]
                                                   if job["source"] == "jimmy.webm")),
        "cross_production_transfer": transfer(design["transfer"]),
    }
    (HERE / "heldout-ranking-reference.json").write_text(json.dumps(out, indent=2, allow_nan=False),
                                                         encoding="utf-8")
