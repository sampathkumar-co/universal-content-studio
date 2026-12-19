"""Compact, deterministic delivery checks shared by the render review workflow."""
import math
import re
import subprocess

from audio_finish import loudness
from studio import local_input, probe, run


def issues_for_luma(samples):
    issues = []
    for (before_t, before), (at, value), (after_t, after) in zip(samples, samples[1:], samples[2:]):
        if after_t-before_t <= .25 and abs(before-after) <= 12 and abs(value-(before+after)/2) >= 55:
            issues.append({"code": "luma_flash_candidate", "severity": "review", "at": at})
    return issues


def stem_levels(path):
    """Read half-second peak/RMS windows from an explicitly supplied timeline stem."""
    result = run(["ffmpeg","-v","info","-nostdin","-hide_banner",*local_input(path),
                  "-map","0:a:0","-vn","-af",
                  "aresample=48000,asetnsamples=n=24000:p=0,"
                  "astats=metadata=1:reset=1,ametadata=print:key=lavfi.astats.Overall.RMS_level",
                  "-f","null","-"]).stderr
    return {round(float(t)*2): float(level) for t,level in re.findall(
        r"pts_time:([\d.]+)\s*\n[^\n]*lavfi.astats.Overall.RMS_level=(-?inf|-?[\d.]+)",result)}


def masking_candidates(dialogue, music):
    """A relative stem-level candidate is corroboration, not an intelligibility rating."""
    voice, bed = stem_levels(dialogue), stem_levels(music)
    return [{"code":"speech_masking_candidate","severity":"review","at":at/2,
             "music_minus_dialogue_db":round(bed[at]-level,1)}
            for at,level in voice.items() if at in bed and level > -42 and bed[at] >= level - 5][:30]


def delivery_checks(source, *, size=None, frames=None, expect_audio=False, allow_padding=False,
                    target_lufs=None, max_true_peak=-1.0, dialogue_stem=None, music_stem=None):
    if target_lufs is not None and not math.isfinite(target_lufs):
        raise ValueError("Invalid loudness target")
    if not math.isfinite(max_true_peak):
        raise ValueError("Invalid true-peak limit")
    result = {"issues": [], "checks_unavailable": [], "decode_verified": False}
    issues = result["issues"]
    try:
        meta = probe(source)
    except subprocess.CalledProcessError:
        issues.append({"code":"probe_failed", "severity":"error"})
        return result
    video = next((s for s in meta["streams"] if s["codec_type"] == "video"), None)
    audio = next((s for s in meta["streams"] if s["codec_type"] == "audio"), None)
    if video is None:
        issues.append({"code":"missing_video", "severity":"error"})
    else:
        result["size"] = [video["width"],video["height"]]
        if size is not None and result["size"] != list(size):
            issues.append({"code":"unexpected_canvas", "severity":"error", "expected":list(size)})
    if audio is None and expect_audio:
        issues.append({"code":"missing_audio", "severity":"error"})
    if video is not None:
        try:
            scan = run(["ffmpeg","-v","info","-nostdin","-hide_banner","-xerror","-filter_threads","1",
                        *local_input(source),"-map","0:v:0","-map","0:a:0?",
                        "-vf","scale=160:-2,blackdetect=d=0.001:pix_th=0.10,"
                              "freezedetect=n=-60dB:d=0.45,signalstats,"
                              "metadata=print:key=lavfi.signalstats.YAVG",
                        "-stats","-f","null","-"]).stderr
            result["decode_verified"] = True
            stats = re.findall(r"frame=\s*(\d+)",scan)
            if stats:
                result["decoded_video_frames"] = int(stats[-1])
                if frames is not None and int(stats[-1]) != frames:
                    issues.append({"code":"unexpected_frame_count","severity":"error","expected":frames})
            else:
                result["checks_unavailable"].append("decoded_frame_count")
            for start,end in re.findall(r"black_start:([\d.]+) black_end:([\d.]+)",scan)[:60]:
                issues.append({"code":"black_interval","severity":"review","at":float(start),"end":float(end)})
            for start in re.findall(r"lavfi\.freezedetect\.freeze_start:\s*([\d.]+)",scan)[:60]:
                issues.append({"code":"frozen_interval","severity":"review","at":float(start)})
            samples = [(float(t),float(v)) for t,v in
                       re.findall(r"pts_time:([\d.]+)\s*\n[^\n]*lavfi.signalstats.YAVG=([\d.]+)",scan)]
            issues.extend(issues_for_luma(samples)[:60])
        except (subprocess.CalledProcessError,subprocess.TimeoutExpired):
            # A missing diagnostic filter must not be mistaken for a damaged file.
            try:
                run(["ffmpeg","-v","error","-nostdin","-xerror",*local_input(source),"-f","null","-"])
                result["decode_verified"] = True
                result["checks_unavailable"].extend(["decoded_frame_count","black","freeze","flash"])
            except (subprocess.CalledProcessError,subprocess.TimeoutExpired):
                issues.append({"code":"decode_failed","severity":"error"})
        if not allow_padding:
            try:
                crop = run(["ffmpeg","-v","info","-nostdin","-hide_banner",*local_input(source),
                            "-map","0:v:0","-vf","fps=2,scale=320:-2,cropdetect=round=2:reset=1",
                            "-an","-f","null","-"]).stderr
                areas = [(int(w),int(h),int(x),int(y),float(t)) for t,w,h,x,y in
                         re.findall(r"\bt:([\d.]+)[^\n]*?crop=(\d+):(\d+):(\d+):(\d+)",crop)]
                canvas_height = round(320*video["height"]/video["width"]/2)*2
                bars = [row for row in areas if ((row[2]>=6 and abs(row[0]+2*row[2]-320)<=5)
                                                 or (row[3]>=6 and abs(row[1]+2*row[3]-canvas_height)<=5))]
                if areas and len(bars)/len(areas) >= .2:
                    issues.append({"code":"symmetric_dark_border_candidate","severity":"review",
                                   "at":bars[0][4],"sample_fraction":round(len(bars)/len(areas),3)})
            except (subprocess.CalledProcessError,subprocess.TimeoutExpired):
                result["checks_unavailable"].append("dark_borders")
    if audio is not None:
        try:
            result["audio"] = loudness(source)
            peak = result["audio"]["true_peak_db"]
            if peak is not None and peak > max_true_peak:
                issues.append({"code":"true_peak_above_limit","severity":"review","limit":max_true_peak})
            actual = result["audio"]["lufs"]
            if target_lufs is not None and abs(actual-target_lufs) > 1:
                issues.append({"code":"loudness_outside_target","severity":"review","target":target_lufs})
            silence = run(["ffmpeg","-v","info","-nostdin","-hide_banner",*local_input(source),
                           "-map","0:a:0","-af","silencedetect=noise=-50dB:d=0.35","-f","null","-"]).stderr
            for start in re.findall(r"silence_start:\s*([\d.]+)",silence)[:30]:
                issues.append({"code":"silence_candidate","severity":"review","at":float(start)})
        except (subprocess.CalledProcessError,subprocess.TimeoutExpired,ValueError):
            result["checks_unavailable"].append("audio_measurements")
    if dialogue_stem is not None and music_stem is not None:
        try:
            issues.extend(masking_candidates(dialogue_stem,music_stem))
        except (subprocess.CalledProcessError,subprocess.TimeoutExpired,ValueError,OSError):
            result["checks_unavailable"].append("speech_music_stems")
    else:
        result["checks_unavailable"].append("speech_music_stems")
    result["creative_review"] = ["Typography and caption placement", "Product colour and crop",
                                 "Speech masking and mix", "Repeated shot intent and pacing"]
    return result
