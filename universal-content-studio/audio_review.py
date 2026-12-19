"""Independent audio transcript check with the pinned local Whisper.cpp CPU build."""
import argparse
import hashlib
import json
from pathlib import Path
import tempfile

from media_cache import inspect_cached
from studio import local_input,run

BINARY_SHA="5d6dfed3346283b7deda6059540903c9fcffb438bdb9691dbbef8703215e74ab"
# OpenAI Whisper base, converted into GGML by whisper.cpp.
MODEL_SHA="60ed5bc3dd14eea856493d334349b405782ddcaf0028d4b5df4088345fba2efe"


def verify(path, digest):
    with path.open("rb") as data:
        if hashlib.file_digest(data,"sha256").hexdigest()!=digest:
            raise ValueError(f"Unrecognized audio-review dependency: {path.name}")


def review(source, binary, model, output, language, cache=None):
    binary, model=(Path(x).resolve(strict=True) for x in (binary,model))
    output=Path(output).resolve()
    if language not in ("te","en") or output.exists() or output.suffix.lower()!=".json":
        raise ValueError("Choose Telugu or English and a new JSON report")
    verify(binary,BINARY_SHA)
    verify(model,MODEL_SHA)
    source=Path(source).resolve(strict=True)

    def transcribe(path, _digest):
        with tempfile.TemporaryDirectory() as folder:
            wave=Path(folder)/"review.wav"
            prefix=Path(folder)/"transcript"
            run(["ffmpeg","-v","error","-nostdin",*local_input(path),"-map","0:a:0",
                 "-ac","1","-ar","16000","-c:a","pcm_s16le",str(wave)])
            run([str(binary),"-m",str(model),"-f",str(wave),"-l",language,"-t","3","-ng","-oj","-of",str(prefix)],
                encoding="utf-8",errors="replace")
            result=json.loads(prefix.with_suffix(".json").read_text(encoding="utf-8"))
        report=dict(language=language,segments=result["transcription"],model="Whisper base",
                    limitation="A transcript is an independent ASR check. It cannot certify pronunciation or identify what a listener hears.")
        return report

    if cache is None:
        report = transcribe(source,None)
    else:
        from media_cache import signature
        pins = [signature(binary),signature(model)]
        report = inspect_cached(source,cache,transcribe,scope=["whisper-review-v1",language,BINARY_SHA,MODEL_SHA])
        if [signature(binary),signature(model)] != pins:
            raise ValueError("ASR files changed during the review")
    with output.open("x",encoding="utf-8") as f:
        json.dump(report,f,indent=2,ensure_ascii=False)
    return report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source")
    parser.add_argument("binary")
    parser.add_argument("model")
    parser.add_argument("output")
    parser.add_argument("--language",choices=["te","en"],required=True)
    parser.add_argument("--cache",type=Path,help="Private project SQLite cache")
    args=parser.parse_args()
    print(json.dumps(review(args.source,args.binary,args.model,args.output,args.language,args.cache),indent=2))


if __name__=="__main__":
    main()
