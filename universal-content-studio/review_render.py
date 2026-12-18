"""Generate visual and audio review evidence for a local render."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import shutil
import tempfile

from intelligence import inspect_media
from studio import local_input, probe, render, run


def review(source, directory, cache=None):
    source = Path(source).resolve(strict=True)
    directory = Path(directory).resolve()
    info = inspect_media(source, cache=cache)
    run(['ffmpeg', '-v', 'error', '-nostdin', '-xerror', *local_input(source), '-f', 'null', '-'])
    directory.mkdir()
    duration = info['duration']
    # Sample at regular intervals plus both sides of detected cuts.
    timestamps = {round(duration * i / 12, 3) for i in range(12)}
    for cut in info['scene_candidates'][:24]:
        timestamps.update(round(max(0, cut + offset), 3) for offset in (-0.12, 0.12))
    frames = []
    for seconds in sorted(t for t in timestamps if t < duration - 0.10 or t == 0):
        name = f'frame-{len(frames):02d}.jpg'
        run(['ffmpeg', '-v', 'error', '-nostdin', '-ss', str(seconds), *local_input(source),
             '-map', '0:v:0', '-frames:v', '1', '-vf', 'scale=640:-2', '-q:v', '3',
             str(directory / name)])
        if (directory / name).is_file():
            frames.append(dict(seconds=seconds, file=name))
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
    args = parser.parse_args()
    if args.correct_peak_to:
        if args.cache is not None:
            parser.error('--cache applies only to review of an existing render')
        plan = json.loads(Path(args.source).read_text(encoding='utf-8-sig'))
        result = render_with_peak_correction(plan, args.correct_peak_to, args.new_directory)
    else:
        result = review(args.source, args.new_directory, cache=args.cache)
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
