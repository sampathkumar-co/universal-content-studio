import subprocess
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

from encoding import CPU
from media_cache import inspect_cached
from studio import render, run, segment_filters


class OptimizationTests(unittest.TestCase):
    def test_hardware_error_retries_once_on_cpu(self):
        def staged(plan, out, mode, evidence):
            if mode == "auto":
                evidence["selected"] = "h264_qsv"
                raise subprocess.CalledProcessError(1, ["ffmpeg"])
            self.assertEqual(mode, "cpu")
            return {"streams": []}

        with patch("studio._render", side_effect=staged) as renderer:
            result = render({}, "out.mp4")
        self.assertEqual(result["encoding"]["selected"], CPU[1])
        self.assertIn("fallback", result["encoding"])
        self.assertEqual(renderer.call_count, 2)

    def test_cpu_error_is_not_retried(self):
        with patch("studio._render", side_effect=subprocess.CalledProcessError(1, ["ffmpeg"])) as renderer:
            with self.assertRaises(subprocess.CalledProcessError):
                render({"encoder": "cpu"}, "out.mp4")
        self.assertEqual(renderer.call_count, 1)

    def test_region_keeps_wide_context_and_never_upscales(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "before.mp4"
            output = Path(folder) / "after.mp4"
            run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=160x80:r=24:d=1",
                 "-c:v", "libx264", str(source)])
            clip = {"file": str(source), "start": 0, "end": 1, "protected_region": [.02, .97]}
            result = render({"size": [160, 240], "fps": 24, "clips": [clip]}, output)
            stream = next(s for s in result["streams"] if s["codec_type"] == "video")
            self.assertEqual((stream["width"], stream["height"], int(stream["nb_frames"])),
                             (160, 240, 24))
            with self.assertRaises(ValueError):
                segment_filters({"protected_region": [.8, .2]}, 0, 1, 160, 240, 24, False)

    def test_cache_scopes_separate_reference_windows(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "source"
            source.write_bytes(b"test")
            db = Path(folder) / "cache.sqlite"
            def inspect(path, digest):
                return {"result": digest}
            first = inspect_cached(source, db, inspect, scope=["ref", 0, 2])
            with patch(__name__ + ".segment_filters", side_effect=AssertionError) as unused:
                self.assertEqual(first, inspect_cached(source, db, unused, scope=["ref", 0, 2]))
                with self.assertRaises(AssertionError):
                    inspect_cached(source, db, unused, scope=["ref", 0, 3])
