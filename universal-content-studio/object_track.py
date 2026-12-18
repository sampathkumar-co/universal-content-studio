"""Track a selected object and render an editable track, a mask, or a following crop."""
import argparse
import json
from pathlib import Path
import tempfile

from studio import local_input, probe, run


def modules():
    try:
        import cv2
        import numpy as np
    except ImportError:
        raise RuntimeError("Use the optional pinned OpenCV and NumPy environment") from None
    if not hasattr(cv2, "VideoCapture"):
        raise RuntimeError("OpenCV native runtime is unavailable in this process")
    return cv2, np


def seed_points(gray, box):
    cv2, np = modules()
    mask = np.zeros(gray.shape, np.uint8)
    x, y, width, height = box
    mask[y:y + height, x:x + width] = 255
    return cv2.goodFeaturesToTrack(gray, maxCorners=120, qualityLevel=0.015,
                                   minDistance=4, mask=mask, blockSize=5)


def track_step(before, current, points, box):
    cv2, np = modules()
    if points is None or len(points) < 6:
        return None, 0
    after, status, _ = cv2.calcOpticalFlowPyrLK(before, current, points, None, winSize=(23, 23), maxLevel=3)
    if after is None:
        return None, 0
    returned, back_status, _ = cv2.calcOpticalFlowPyrLK(current, before, after, None,
                                                     winSize=(23, 23), maxLevel=3)
    if returned is None:
        return None, 0
    good = ((status[:, 0] == 1) & (back_status[:, 0] == 1) &
            (np.linalg.norm(returned - points, axis=2)[:, 0] <= 1.5))
    if good.sum() < 6:
        return None, int(good.sum())
    transform, inliers = cv2.estimateAffinePartial2D(points[good], after[good],
                                                       method=cv2.RANSAC, ransacReprojThreshold=2)
    if transform is None or inliers is None or inliers.sum() < 6:
        return None, 0
    scale = float(np.hypot(transform[0, 0], transform[1, 0]))
    if not 0.80 <= scale <= 1.25 or abs(transform[1, 0]) > 0.30:
        return None, 0
    x, y, width, height = box
    center = transform @ np.array([x + width / 2, y + height / 2, 1.0])
    width, height = max(8, round(width * scale)), max(8, round(height * scale))
    x, y = round(center[0] - width / 2), round(center[1] - height / 2)
    rows, cols = current.shape
    if x < -width // 4 or y < -height // 4 or x + width > cols + width // 4 or y + height > rows + height // 4:
        return None, int(inliers.sum())
    x, y = max(0, x), max(0, y)
    width, height = min(width, cols - x), min(height, rows - y)
    if min(width, height) < 8:
        return None, int(inliers.sum())
    return (x, y, width, height), int(inliers.sum())


def object_mask(frame, box, previous=None):
    cv2, np = modules()
    labels = np.zeros(frame.shape[:2], np.uint8)
    x, y, width, height = box
    if previous is None:
        flags = cv2.GC_INIT_WITH_RECT
    else:
        old_matte, old_box = previous
        ox, oy, ow, oh = old_box
        moved = cv2.resize(old_matte[oy:oy+oh, ox:ox+ow], (width, height), interpolation=cv2.INTER_NEAREST)
        labels[y:y+height, x:x+width] = np.where(moved > 0, cv2.GC_PR_FGD, cv2.GC_PR_BGD)
        if moved.any():
            flags = cv2.GC_INIT_WITH_MASK
        else:
            flags = cv2.GC_INIT_WITH_RECT
    try:
        cv2.grabCut(frame, labels, box, np.zeros((1, 65), np.float64),
                    np.zeros((1, 65), np.float64), 2, flags)
    except cv2.error:
        return np.zeros_like(labels)
    matte = np.uint8((labels == cv2.GC_FGD) | (labels == cv2.GC_PR_FGD)) * 255
    return cv2.morphologyEx(matte, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))


def follow_crop(frame, box, center):
    cv2, _ = modules()
    rows, cols = frame.shape[:2]
    width, height = max(2, (cols * 3 // 8) * 2), max(2, (rows * 3 // 8) * 2)
    x, y, w, h = box
    target = (x + w / 2, y + h / 2)
    center = target if center is None else tuple(0.15 * t + 0.85 * c for t, c in zip(target, center))
    left = max(0, min(cols - width, round(center[0] - width / 2)))
    top = max(0, min(rows - height, round(center[1] - height / 2)))
    return cv2.resize(frame[top:top+height, left:left+width], (cols, rows)), center


def process(source, output_dir, roi, *, start=0.0, duration=4.0, mode="matte", limit=720):
    cv2, np = modules()
    cv2.setNumThreads(2)
    source = Path(source).resolve(strict=True)
    output_dir = Path(output_dir).resolve()
    if mode not in ("matte", "follow", "outline") or not 0 < duration <= 20 or start < 0 or not 160 <= limit <= 1280:
        raise ValueError("Invalid mode, source window, or frame size")
    info = probe(source)
    if start + duration > float(info["format"]["duration"]) + 0.001:
        raise ValueError("Source window exceeds the duration")
    with tempfile.TemporaryDirectory() as scratch:
        # Normalize VFR, display rotation and decoder behavior before tracking.
        proxy = Path(scratch) / "proxy.mp4"
        fps = 24
        run(["ffmpeg", "-v", "error", "-nostdin", "-ss", str(start), *local_input(source),
             "-t", str(duration), "-map", "0:v:0", "-an", "-vf",
             f"scale={limit}:{limit}:force_original_aspect_ratio=decrease:force_divisible_by=2,fps={fps}",
             "-c:v", "libx264", "-threads", "2", "-pix_fmt", "yuv420p", str(proxy)])
        capture = cv2.VideoCapture(str(proxy))
        writer = None
        try:
            ok, frame = capture.read()
            if not ok:
                raise RuntimeError("No video frames decoded")
            rows, cols = frame.shape[:2]
            x, y, w, h = roi
            if not (all(np.isfinite(roi)) and x >= 0 and y >= 0 and w > 0 and h > 0 and x+w <= 1 and y+h <= 1):
                raise ValueError("ROI is normalized x,y,width,height within the first proxy frame")
            box = tuple(round(v) for v in (x*cols, y*rows, w*cols, h*rows))
            if min(box[2:]) < 8 or min(box[0], box[1], cols-box[0]-box[2], rows-box[1]-box[3]) < 1:
                raise ValueError("ROI must leave at least one pixel of background around the object")
            output_dir.mkdir()
            intermediate = Path(scratch) / "render.avi"
            writer = cv2.VideoWriter(str(intermediate), cv2.VideoWriter_fourcc(*"MJPG"), fps, (cols, rows))
            if not writer.isOpened():
                raise RuntimeError("Could not create review video")
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            track = []
            previous = None
            center = None
            for index in range(round(duration * fps)):
                if index:
                    ok, frame = capture.read()
                    if not ok:
                        break
                    current = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                    # A jump cut is outside an object track's continuity assumptions.
                    discontinuity = float(cv2.absdiff(current, gray).mean()) > 52
                    next_box, inliers = (None, 0) if discontinuity else track_step(gray, current, seed_points(gray, box), box)
                    if next_box is None:
                        track.append({"frame": index, "time": index / fps, "lost": True})
                        break
                    box, gray = next_box, current
                else:
                    points = seed_points(gray, box)
                    inliers = len(points) if points is not None else 0
                    if inliers < 6:
                        raise ValueError("The ROI contains too little texture for tracking")
                x, y, w, h = box
                entry = {"frame": index, "time": index / fps, "box": [x, y, w, h], "inliers": inliers}
                if mode == "matte":
                    matte = object_mask(frame, box, previous)
                    entry["mask_pixels"] = int(np.count_nonzero(matte))
                    if entry["mask_pixels"] < 12:
                        entry["lost"] = True
                        track.append(entry)
                        break
                    previous = matte, box
                    cv2.imwrite(str(output_dir / f"mask-{index:04d}.png"), matte)
                    # Preview preserves the segmentation boundary over a neutral background.
                    frame = np.where(matte[:, :, None] > 0, frame, np.uint8(28))
                elif mode == "follow":
                    frame, center = follow_crop(frame, box, center)
                else:
                    cv2.rectangle(frame, (x, y), (x+w, y+h), (55, 230, 170), 2)
                track.append(entry)
                writer.write(frame)
        finally:
            capture.release()
            if writer is not None:
                writer.release()
        valid = sum(not record.get("lost", False) for record in track)
        summary = {"source_window": [start, duration], "fps": fps, "width": cols, "height": rows,
                   "mode": mode, "frames_written": valid, "requested_frames": round(duration*fps),
                   "frames": track}
        (output_dir / "track.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
        if not valid:
            raise RuntimeError("No valid tracked frames. Adjust the ROI.")
        out = output_dir / "preview.mp4"
        run(["ffmpeg", "-v", "error", "-nostdin", "-n", *local_input(intermediate),
             "-ss", str(start), *local_input(source), "-t", str(valid / fps), "-map", "0:v:0",
             "-map", "1:a:0?", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-threads", "2",
             "-c:a", "aac", str(out)])
        run(["ffmpeg", "-v", "error", "-nostdin", "-xerror", *local_input(out), "-f", "null", "-"])
    return summary


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source")
    cli.add_argument("new_folder")
    cli.add_argument("--roi", nargs=4, type=float, metavar=("X", "Y", "W", "H"), required=True)
    cli.add_argument("--start", type=float, default=0.0)
    cli.add_argument("--duration", type=float, default=4.0)
    cli.add_argument("--mode", choices=["matte", "follow", "outline"], default="matte")
    args = cli.parse_args()
    result = process(args.source, args.new_folder, args.roi, start=args.start,
                     duration=args.duration, mode=args.mode)
    print(json.dumps({k:v for k,v in result.items() if k != "frames"}, indent=2))


if __name__ == "__main__":
    main()
