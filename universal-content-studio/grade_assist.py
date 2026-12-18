"""Qualify an OpenKatana grade against held-out frames and protected subject regions."""
import argparse
import json
from pathlib import Path

from edit_assist import sample, scalar
from object_track import modules


def region(frames, bounds):
    _, np = modules()
    left, top, right, bottom = [scalar(value, 0, 1) for value in bounds]
    if right - left < .06 or bottom - top < .06:
        raise ValueError("Region is too small")
    h, w = frames.shape[1:3]
    return np.ascontiguousarray(frames[:, round(h*top):round(h*bottom), round(w*left):round(w*right)])


def distribution(frames, np):
    pixels = np.asarray(frames).reshape(-1, 3).astype(np.float64) / 255
    luma = pixels @ [.2126, .7152, .0722]
    return np.quantile(luma, [.10, .25, .50, .75, .90])


def protect(before, after, np):
    delta = (after.astype(np.float32) - before) / 255
    chromatic = delta - delta.mean(axis=-1, keepdims=True)
    original = ((before <= 2) | (before >= 253)).mean()
    modified = ((after <= 2) | (after >= 253)).mean()
    frame_shift = np.abs(chromatic.mean(axis=(1, 2))).max()
    return {
        "chroma_shift": float(frame_shift),
        "local_chroma_shift_p95": float(np.quantile(np.abs(chromatic), .95)),
        "added_clipping": float(modified - original),
        "luma_shift": float(np.abs(delta.mean(axis=(1, 2, 3))).max()),
    }


def qualify(source, reference, source_region, reference_region, protected):
    from _editing_algorithms import color_match
    _, np = modules()
    if min(len(source), len(reference)) < 7:
        raise ValueError("Grade qualification needs at least seven samples per window")
    if not protected:
        raise ValueError("Mark at least one protected skin, object or neutral region")
    before = region(source[4:], source_region)
    target = distribution(region(reference[4:], reference_region), np)
    initial = float(np.mean(np.abs(distribution(before, np) - target)))
    tables, saturation, _ = color_match.match(region(source[:3], source_region),
                                              region(reference[:3], reference_region))["_tables"]
    trials = []
    for strength in (1.0, .5, .25):
        identity = np.linspace(0, 1, 256)
        mixed = [np.asarray(table) * strength + identity * (1 - strength) for table in tables]
        sat = 1 + (saturation - 1) * strength
        adjusted = color_match.apply(source[4:], mixed, sat)
        area = region(adjusted, source_region)
        distance = float(np.mean(np.abs(distribution(area, np) - target)))
        guards = [protect(region(source[4:], box), region(adjusted, box), np) for box in protected]
        safe = all(row["chroma_shift"] <= .035 and row["local_chroma_shift_p95"] <= .08
                   and row["added_clipping"] <= .02 and row["luma_shift"] <= .09 for row in guards)
        improves = initial - distance >= max(.005, .08 * initial)
        trials.append({"strength": strength, "distance": distance, "protected": guards,
                       "safe": safe, "improves": improves})
        if safe and improves:
            return {"decision": "candidate", "initial_distance": initial, "trials": trials}, {
                "tables": [table.tolist() for table in mixed], "saturation": sat}
    return {"decision": "identity", "initial_distance": initial, "trials": trials}, None


def write_cube(source, destination):
    if source.stat().st_size > 40000:
        raise ValueError("Oversized grade sidecar")
    data = json.loads(source.read_text(encoding="utf-8-sig"))
    tables = data["tables"]
    if len(tables) != 3 or any(len(table) != 256 for table in tables):
        raise ValueError("Expected three 256-entry grade tables")
    tables = [[scalar(value, 0, 16) for value in table] for table in tables]
    sat = scalar(data["saturation"], 0, 4)
    size = 33
    positions = [round(i * 255 / (size - 1)) for i in range(size)]
    with destination.open("x", encoding="ascii", newline="\n") as output:
        output.write(f"LUT_3D_SIZE {size}\n")
        for blue in positions:
            for green in positions:
                for red in positions:
                    rgb = (tables[0][red], tables[1][green], tables[2][blue])
                    luma = sum(c * weight for c, weight in zip(rgb, (.2126, .7152, .0722)))
                    rendered = [min(1, max(0, luma + (channel - luma) * sat)) for channel in rgb]
                    output.write(" ".join(f"{value:.7f}" for value in rendered) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("job", type=Path)
    parser.add_argument("report", type=Path)
    parser.add_argument("lut", type=Path)
    args = parser.parse_args()
    if args.report.resolve() == args.lut.resolve() or args.report.exists() or args.lut.exists():
        parser.error("Use two distinct new output paths")
    job = json.loads(args.job.read_text(encoding="utf-8-sig"))
    frames = [sample(job[key]["file"], job[key]["start"], job[key]["end"], 4, 320, 180)
              for key in ("source", "reference")]
    evidence, lut = qualify(*frames, job["source"]["region"], job["reference"]["region"], job["protected"])
    if lut is not None:
        with args.lut.open("x", encoding="utf-8") as f:
            json.dump(lut, f, allow_nan=False)
    with args.report.open("x", encoding="utf-8") as f:
        json.dump(evidence, f, indent=2, allow_nan=False)


if __name__ == "__main__":
    main()
