"""Generate visual and audio review evidence for a local render."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import shutil
import tempfile

from delivery_checks import delivery_checks
from intelligence import inspect_media
from studio import local_input, probe, render, run


def review(source, directory, cache=None, *, expected=None):
    source = Path(source).resolve(strict=True)
    directory = Path(directory).resolve()
    checks = delivery_checks(source, **(expected or {}))
    directory.mkdir()
    if not checks["decode_verified"]:
        (directory / 'review.json').write_text(json.dumps(checks, indent=2), encoding='utf-8')
        return checks
    info = inspect_media(source, cache=cache)
    info["quality"] = checks
    duration = info['duration']
    # Give both sides of flagged boundaries priority, then fill with even samples.
    marks = [item["at"] for item in checks["issues"] if "at" in item]
    marks.extend(info["scene_candidates"])
    timestamps = [duration/2, 0]
    for cut in marks:
        timestamps += [cut-.12, cut+.12]
    timestamps += [duration * i / 12 for i in range(1,12)]
    selected = list(dict.fromkeys(round(t,3) for t in timestamps if 0 <= t < max(.001,duration-.10)))[:12]
    frames = []
    for seconds in sorted(selected):
        name = f'frame-{len(frames):02d}.jpg'
        run(['ffmpeg', '-v', 'error', '-nostdin', '-ss', str(seconds), *local_input(source),
             '-map', '0:v:0', '-frames:v', '1', '-vf', 'scale=640:-2', '-q:v', '3',
             str(directory / name)])
        if (directory / name).is_file():
            frames.append(dict(seconds=seconds, file=name))
    if frames:
        run(['ffmpeg','-v','error','-nostdin','-framerate','1','-i','frame-%02d.jpg',
             '-vf',f'scale=240:-2,tile=4x3:nb_frames={len(frames)}:margin=2:padding=2',
             '-frames:v','1','-threads','1','contact-sheet.jpg'],cwd=directory)
        info['contact_sheet'] = 'contact-sheet.jpg'
    streams = probe(source)['streams']
    if any(stream['codec_type'] == 'audio' for stream in streams):
        run(['ffmpeg', '-v', 'error', '-nostdin', *local_input(source),
             '-map', '0:a:0', '-c:a', 'pcm_s16le', str(directory / 'audio.wav')])
        info['audio_preview'] = 'audio.wav'
    info['decode_verified'] = True
    info['frames'] = frames
    (directory / 'review.json').write_text(json.dumps(info, indent=2), encoding='utf-8')
    return info


def render_with_peak_correction(plan, output, evidence):
    """Apply at most two uniform gain corrections to a near-full-scale preview."""
    output = Path(output).resolve()
    if output.exists() or output.suffix.lower() != '.mp4':
        raise ValueError('output must be a new MP4')
    evidence = Path(evidence).resolve()
    evidence.mkdir()
    adjusted = deepcopy(plan)
    history = []
    with tempfile.TemporaryDirectory() as scratch:
        for attempt in range(3):
            candidate = Path(scratch) / f'candidate-{attempt}.mp4'
            render(adjusted, candidate)
            analysis = inspect_media(candidate)
            peak = float(analysis['audio']['max_volume'].split()[0])
            history.append(dict(peak_dbfs=peak,
                                clip_gains=[clip.get('gain_db', 0) for clip in adjusted['clips']]))
            if (attempt == 0 and peak < -0.1) or (attempt > 0 and peak <= -10):
                break
            reduction = peak + 12
            for clip in adjusted['clips']:
                clip['gain_db'] = max(-60, clip.get('gain_db', 0) - reduction)
        (evidence / 'gain-history.json').write_text(json.dumps(history, indent=2), encoding='utf-8')
        if len(history) > 1 and peak > -10:
            raise ValueError('Peak correction did not reach its target within two passes')
        review(candidate, evidence / 'final')
        with candidate.open('rb') as source, output.open('xb') as target:
            shutil.copyfileobj(source, target)
    return history


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source')
    parser.add_argument('new_directory')
    parser.add_argument('--correct-peak-to', type=Path, metavar='NEW_MP4',
                        help='Treat source as a render plan and correct near-full-scale audio')
    parser.add_argument('--cache', type=Path, help='Project-local SQLite cache for review')
    parser.add_argument('--expected', type=Path, help='JSON with delivery constraints such as size, frames, expect_audio')
    args = parser.parse_args()
    if args.correct_peak_to:
        if args.cache is not None:
            parser.error('--cache applies only to review of an existing render')
        plan = json.loads(Path(args.source).read_text(encoding='utf-8-sig'))
        result = render_with_peak_correction(plan, args.correct_peak_to, args.new_directory)
    else:
        expected = json.loads(args.expected.read_text(encoding='utf-8-sig')) if args.expected else None
        result = review(args.source, args.new_directory, cache=args.cache, expected=expected)
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
