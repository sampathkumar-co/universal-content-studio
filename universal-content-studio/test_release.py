from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from intelligence import inspect_media
from platform_insights import get_json
from studio import local_input, run


class ReleaseTests(unittest.TestCase):
    def test_inspection_cache_reuses_bytes_and_invalidates_after_edit(self):
        with tempfile.TemporaryDirectory() as folder:
            directory = Path(folder)
            source = directory / "video.mp4"
            cache = directory / "analysis.db"
            run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=black:s=160x120:r=25:d=1",
                 "-c:v", "libx264", str(source)])
            cold = inspect_media(source, cache)
            renamed = source.rename(directory / "renamed.mp4")
            with patch("intelligence.measure_media", side_effect=AssertionError("should use cache")):
                self.assertEqual(inspect_media(renamed, cache), cold)
            run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=white:s=160x120:r=25:d=1",
                 "-c:v", "libx264", str(renamed)])
            changed = inspect_media(renamed, cache)
            self.assertNotEqual(changed["sha256"], cold["sha256"])
            self.assertFalse(changed["black_intervals"])

    def test_cache_rejects_source_path(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "untouched.mp4"
            source.write_bytes(b"sentinel")
            with self.assertRaisesRegex(ValueError, "separate"):
                inspect_media(source, source)
            self.assertEqual(source.read_bytes(), b"sentinel")

    def test_local_media_arguments_limit_protocols(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "video file.mp4"
            source.touch()
            self.assertEqual(local_input(source), [
                "-protocol_whitelist", "file", "-i", str(source.resolve())
            ])
            with self.assertRaisesRegex(ValueError, "regular local"):
                local_input(folder)

    def test_analytics_rejects_unrecognized_destinations_before_sending(self):
        with patch("platform_insights.build_opener", side_effect=AssertionError("no network expected")):
            with self.assertRaisesRegex(ValueError, "Unrecognized"):
                get_json("https://example.invalid/report", {}, "test-token")
