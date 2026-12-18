"""Find existing tools without installing them or changing the user's PATH."""
import os
from pathlib import Path
import shutil
import sys


def executable(name):
    override = os.environ.get("UCS_" + name.upper())
    if override:
        path = Path(override)
        if path.is_absolute() and path.is_file():
            return str(path)
        raise ValueError(f"UCS_{name.upper()} must point to an existing absolute executable")
    if name == "python":
        return sys.executable
    found = shutil.which(name)
    if found:
        return found
    if os.name == "nt":
        program_dirs = [Path(os.environ[k]) for k in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA")
                        if os.environ.get(k)]
        suffixes = {
            "chrome": ("Google/Chrome/Application/chrome.exe", "Chromium/Application/chrome.exe"),
            "node": ("nodejs/node.exe",),
            "ffmpeg": ("ffmpeg/bin/ffmpeg.exe",),
            "ffprobe": ("ffmpeg/bin/ffprobe.exe",),
        }
        roots = program_dirs + [Path(Path(sys.executable).anchor)]
        candidates = [root / suffix for root in roots for suffix in suffixes.get(name, ())]
        if name in {"ffmpeg", "ffprobe"} and os.environ.get("LOCALAPPDATA"):
            candidates.append(Path(os.environ["LOCALAPPDATA"]) / "Microsoft/WinGet/Links" / (name + ".exe"))
    else:
        if name == "chrome":
            return (shutil.which("google-chrome") or shutil.which("chromium") or shutil.which("chromium-browser")
                    or next((str(p) for p in [Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")]
                             if p.is_file()), None))
        candidates = [Path("/opt/homebrew/bin") / name, Path("/usr/local/bin") / name]
    return next((str(p) for p in candidates if p.is_file()), None)
