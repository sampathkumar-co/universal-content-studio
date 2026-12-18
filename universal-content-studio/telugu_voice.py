"""Generate a local Telugu voice track from a directed performance script."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys
import wave

MODEL_LOCK = Path(__file__).with_name("voice_model.lock.json")


def model_instance(folder):
    folder = Path(folder).resolve(strict=True)
    lock = json.loads(MODEL_LOCK.read_text(encoding="utf-8"))
    for name, digest in lock["files"].items():
        path = folder / name
        if not path.is_file() or not path.resolve().is_relative_to(folder):
            raise ValueError(f"Missing pinned Telugu model file: {name}")
        with path.open("rb") as f:
            if hashlib.file_digest(f,"sha256").hexdigest() != digest:
                raise ValueError(f"Model snapshot differs at {name}")
    for package in (folder / "indic_tiny_tts", folder / "onnx"):
        extras = [path for path in package.rglob("*") if path.is_file()
                  and path.relative_to(folder).as_posix() not in lock["files"]]
        if extras:
            raise ValueError("Model snapshot contains unexpected runtime files")
    if "indic_tiny_tts" in sys.modules:
        raise RuntimeError("Start a new process with the approved model snapshot")
    sys.path.insert(0, str(folder))
    sys.dont_write_bytecode = True
    try:
        from indic_tiny_tts import TinyTTSOnnx
    except ImportError:
        raise RuntimeError("Use the optional pinned NumPy and ONNX Runtime environment") from None
    return TinyTTSOnnx.from_pretrained(folder, threads=2)


def validate_lines(payload):
    lines = payload["lines"]
    if not 1 <= len(lines) <= 30:
        raise ValueError("Use 1 to 30 cue lines")
    clean = []
    for line in lines:
        text = line["text"].strip()
        if not 1 <= len(text) <= 200 or not any("\u0c00" <= char <= "\u0c7f" for char in text):
            raise ValueError("Each cue needs Telugu script and at most 200 characters")
        speed = float(line.get("speed", 1.0))
        pause = float(line.get("pause_after", 0.2))
        gain = float(line.get("gain_db", 0.0))
        voice = line.get("voice", "female")
        if voice not in ("female","male") or not 0.75 <= speed <= 1.35 or not 0 <= pause <= 3 or not -12 <= gain <= 6:
            raise ValueError("Invalid voice, speed, pause, or clip gain")
        clean.append(dict(text=text, voice=voice, speed=speed, pause_after=pause, gain_db=gain))
    return clean


def timestamp(seconds):
    ms = round(seconds * 1000)
    hr, ms = divmod(ms, 3600000)
    minute, ms = divmod(ms, 60000)
    sec, ms = divmod(ms, 1000)
    return f"{hr:02}:{minute:02}:{sec:02},{ms:03}"


def produce(payload, model_folder, output):
    output = Path(output).resolve()
    cues = validate_lines(payload)
    model = model_instance(model_folder)
    import numpy as np
    rate = 24000
    chunks, timing = [], []
    samples = 0
    for index, cue in enumerate(cues, 1):
        speech = np.asarray(model.synthesize(cue["text"], voice=cue["voice"], speed=cue["speed"], seed=index),
                            dtype=np.float32).ravel()
        if not len(speech) or len(speech) > rate*90 or not np.isfinite(speech).all():
            raise ValueError(f"Invalid waveform at cue {index}")
        speech *= math.pow(10, cue["gain_db"]/20)
        peak = float(np.abs(speech).max())
        if peak < 0.001:
            raise ValueError(f"Model returned near silence at cue {index}")
        if peak > 0.89:
            speech *= 0.89 / peak
        begin, end = samples, samples + len(speech)
        timing.append(dict(cue, start=begin/rate, end=end/rate))
        pause = np.zeros(round(cue["pause_after"]*rate), dtype=np.float32)
        chunks.extend([speech, pause])
        samples = end + len(pause)
    output.mkdir()
    with wave.open(str(output/"voice.wav"), "wb") as file:
        file.setparams((1,2,rate,0,"NONE","not compressed"))
        file.writeframes((np.concatenate(chunks)*32767).astype("<i2").tobytes())
    subtitles = "\n\n".join(
        f'{index}\n{timestamp(cue["start"])} --> {timestamp(cue["end"])}\n{cue["text"]}'
        for index, cue in enumerate(timing,1))
    (output/"voice.srt").write_text(subtitles+"\n",encoding="utf-8")
    report = dict(seconds=samples/rate, sample_rate=rate, model="Indic Tiny TTS Telugu",
                  performance="Direction uses native punctuation, voice, speaking rate, pauses and gain. The model's learned voice is a calm read.",
                  cues=timing)
    (output/"voice.json").write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf-8")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("script",type=Path)
    parser.add_argument("model",type=Path)
    parser.add_argument("new_folder",type=Path)
    args = parser.parse_args()
    if args.new_folder.exists():
        parser.error("Output folder must be new")
    result = produce(json.loads(args.script.read_text(encoding="utf-8-sig")),args.model,args.new_folder)
    print(json.dumps(result,ensure_ascii=True,indent=2))


if __name__ == "__main__":
    main()
