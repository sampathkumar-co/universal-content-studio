"""Research-only full-frame-sequence portrait evaluation. Run from workspace root."""
import csv
import importlib.util
import json
import subprocess
import sys
import time
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "real-footage"))
from compare_footage import TEMP, file_sha
spec = importlib.util.spec_from_file_location("previous_reframe", HERE.parent / "real-footage/compare-reframing.py")
previous_reframe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(previous_reframe)
contain = previous_reframe.contain
crop = previous_reframe.crop
make_detector = previous_reframe.make_detector

WIDTH, HEIGHT, CROP = 960, 540, 304
EXTENT = CROP / WIDTH
MIDDLE = (1 - EXTENT) / 2
NAMES = ("center", "full_frame_or_fit", "fixed_tiles_or_fit", "generic_tiles_or_fit",
         "generic_tiles_hold_5", "fit")


def generic_detector():
    model = cv2.FaceDetectorYN.create(str(TEMP / "yunet.onnx"), "", (320, 320),
                                      score_threshold=.65)
    regions = [(0, 0, WIDTH, HEIGHT)] + [
        (left, top, left + 384, top + 384)
        for left in (0, 288, 576) for top in (0, 156)
    ]

    def detect(frame):
        detections = []
        for left, top, right, bottom in regions:
            image = cv2.resize(frame[top:bottom, left:right], (320, 320))
            _, faces = model.detect(image)
            if faces is not None:
                for x, y, w, h, *landmarks, score in faces:
                    a = (left + x * (right - left) / 320) / WIDTH
                    b = (left + (x + w) * (right - left) / 320) / WIDTH
                    detections.append((float(a), float(b), float(score)))
        return detections
    return detect


def choose(boxes, target, radius):
    near = [box for box in boxes if abs((box[0] + box[1]) / 2 - target) <= radius]
    return min(near, key=lambda box: abs((box[0] + box[1]) / 2 - target),
               default=None)


def camera_step(state, box, hold):
    position, missing = state
    if box is not None:
        center = (box[0] + box[1]) / 2
        position = center if position is None else .25 * center + .75 * position
        missing = 0
    else:
        missing += 1
    if position is None or missing > hold:
        return (position, missing), (MIDDLE, True)
    return (position, missing), (max(0, min(1 - EXTENT, position - EXTENT / 2)), False)


def truth_at(frame, marks):
    for chapter in marks:
        points = chapter["anchors"]
        if points[0][0] <= frame <= points[-1][0]:
            coordinates = [round(float(np.interp(frame, [a[0] for a in points],
                                                 [a[k] for a in points])) / 320, 6)
                           for k in range(1, len(points[0]))]
            return coordinates[:2], coordinates[2:] or None
    return None, None


def decode(source):
    frame_bytes = WIDTH * HEIGHT * 3
    command = ["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-i", str(source), "-map",
               "0:v:0", "-vf", f"scale={WIDTH}:{HEIGHT}", "-fps_mode", "passthrough",
               "-f", "rawvideo", "-pix_fmt", "bgr24", "-"]
    with subprocess.Popen(command, stdout=subprocess.PIPE) as child:
        while pixels := child.stdout.read(frame_bytes):
            if len(pixels) != frame_bytes:
                raise RuntimeError("Partial decoded frame")
            yield np.frombuffer(pixels, np.uint8).reshape(HEIGHT, WIDTH, 3)
        if child.wait():
            raise RuntimeError(f"Full-source decode failed for {source}")


def strip_writer(path, fps):
    return subprocess.Popen(["ffmpeg", "-nostdin", "-y", "-v", "error", "-f", "rawvideo",
                             "-pix_fmt", "bgr24", "-s", "760x270", "-framerate", str(fps),
                             "-i", "-", "-c:v", "libx264", "-crf", "22", "-pix_fmt", "yuv420p",
                             str(path)], stdin=subprocess.PIPE)


def preview(frame, states, index):
    panels = []
    for label, name in zip(("Center", "Full face", "Fixed tiles", "Generic tiles", "Hold 5"),
                           NAMES):
        left, fit = states[name]
        panel = cv2.resize(crop(frame, left, fit), (152, 270))
        cv2.rectangle(panel, (0, 0), (152, 23), (0, 0, 0), -1)
        cv2.putText(panel, f"{label} {index}", (3, 15), 0, .42, (255, 255, 255), 1)
        panels.append(panel)
    return np.concatenate(panels, axis=1)


def measure(samples, fps):
    same_layout = [(previous, now) for previous, now in zip(samples, samples[1:])
                   if not (previous[2] or now[2])]
    crop_steps = [abs(now[1] - previous[1]) * fps for previous, now in same_layout]
    visible = [entry for entry in samples if entry[3] is not None]
    both = [entry for entry in visible if entry[4] is not None]
    missed_streak = current = 0
    for entry in samples:
        current = current + 1 if entry[3] is not None and entry[3] < .95 else 0
        missed_streak = max(missed_streak, current)
    return dict(frames=len(samples), labelled_frames=len(visible),
                hero95=sum(entry[3] >= .95 for entry in visible),
                both_labelled_frames=len(both),
                both95=sum(min(entry[3], entry[4]) >= .95 for entry in both),
                fallback_frames=sum(entry[2] for entry in samples),
                non_hero_fit_frames=sum(entry[2] for entry in samples if entry[3] is None),
                crop_only_hero95=sum(entry[3] >= .95 and not entry[2] for entry in visible),
                longest_hero_loss_frames=missed_streak,
                layout_switches=sum(a[2] != b[2] for a, b in zip(samples, samples[1:])),
                peak_pan_width_per_second=round(max(crop_steps, default=0), 4))


def run(job):
    source = Path(job["source"])
    full = make_detector(False)[1]
    fixed = make_detector(True)[1]
    generic = generic_detector()
    hypotheses = {name: (None, 0) for name in NAMES[1:-1]}
    rows = {name: [] for name in NAMES}
    video = strip_writer(HERE / f'{job["id"]}-reframe-preview.mp4', job["fps"])
    start = time.perf_counter()
    try:
        for index, frame in enumerate(decode(source)):
            hero, other = truth_at(index, job["chapters"])
            states = {"center": (MIDDLE, False), "fit": (MIDDLE, True)}
            full_boxes, fixed_boxes, generic_boxes = full(frame), fixed(frame), generic(frame)
            for name, boxes in zip(NAMES[1:-1], (full_boxes, fixed_boxes, generic_boxes, generic_boxes)):
                box = choose(boxes, job["brief_center"], job["search_radius"])
                hypotheses[name], states[name] = camera_step(
                    hypotheses[name], box, 5 if name.endswith("_5") else 0)
            for name, (left, fit) in states.items():
                rows[name].append((index, left, fit, contain(left, EXTENT, hero, fit) if hero else None,
                                   contain(left, EXTENT, other, fit) if other else None))
            video.stdin.write(preview(frame, states, index).tobytes())
    finally:
        video.stdin.close()
        if video.wait():
            raise RuntimeError("Reframe preview encode failed")
    with (HERE / f'{job["id"]}-frame-trace.csv').open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(("method", "decoded_frame", "crop_left", "fit", "hero_width", "other_width"))
        for name, samples in rows.items():
            writer.writerows((name, index, round(left, 6), fit,
                              "" if hero is None else round(hero, 5),
                              "" if other is None else round(other, 5))
                             for index, left, fit, hero, other in samples)
    if len(rows["fit"]) != job["expected_frames"]:
        raise RuntimeError(f'Frame count changed for {job["id"]}')
    return dict(id=job["id"], source_sha256=file_sha(source), fps=job["fps"],
                seconds=round(time.perf_counter()-start, 2),
                methods={name: measure(samples, job["fps"]) for name, samples in rows.items()})


if __name__ == "__main__":
    design = json.loads((HERE / "labels.json").read_text(encoding="utf-8-sig"))
    results = [run(job) for job in design["reframe"]]
    (HERE / "full-clip-reframe.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
