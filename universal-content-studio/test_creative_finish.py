import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from audio_finish import gain_expression, mix
from creative_plan import compile_story, correction, review_pair, RUBRIC
from creative_titles import markup
from growth_evidence import find_retention_intervention
from studio import probe, run


class CreativeFinishTests(unittest.TestCase):
    def test_beat_snap_and_protected_speech(self):
        common = {"file": "source.mp4", "start": 2, "end": 5, "id": "material", "tags": ["visible"]}
        first = {"purpose": "Set up", "weights": {"visible": 2}, "candidates": [common],
                 "seconds": 2, "slack": .25}
        after = {"purpose": "Explain", "role": "speech", "weights": {"visible": 2},
                 "candidates": [common], "seconds": 2}
        result = compile_story({"fps": 25, "music_accents": [2.12, 4.8], "beats": [first, after]})
        self.assertEqual(result["beats"][0]["music_mark"], 53)
        self.assertEqual(result["beats"][1]["end_frame"] - result["beats"][1]["first_frame"], 75)
        self.assertIsNone(result["beats"][1]["music_mark"])

    def test_review_rejects_regression_and_bounds_revisions(self):
        before = {"brief_id": "case", "candidate_id": "a", "scores": dict.fromkeys(RUBRIC, 3),
                  "evidence": [{"seconds": 1}], "delivery_pass": True}
        revised = {**before, "candidate_id": "b", "scores": {**before["scores"], "framing": 4}}
        self.assertEqual(review_pair(before, revised, 2)["decision"], "adopt")
        revised["scores"]["audio"] = 2
        self.assertEqual(review_pair(before, revised, 2)["decision"], "retain")
        with self.assertRaises(ValueError):
            review_pair(before, revised, 3)

    def test_correction_is_reversible_and_requires_matching_timestamp(self):
        delivery = {"seconds": 5, "titles": [{"start": 1, "length": 2, "position": "bottom"}]}
        finding = {"issue": "title_subject_overlap", "index": 0, "seconds": 1.5, "free_position": "top"}
        modified = correction(delivery, finding, 1)
        self.assertEqual(modified["candidate"]["titles"][0]["position"], "top")
        self.assertEqual(delivery["titles"][0]["position"], "bottom")
        with self.assertRaises(ValueError):
            correction(delivery, {**finding, "seconds": 4}, 1)

    def test_title_text_and_mixer_data_are_not_executable(self):
        html = markup([{"title": "<b>Not markup</b>", "length": 2}], 360, 640, 3, True)
        self.assertIn("&lt;b&gt;Not markup&lt;/b&gt;", html)
        self.assertNotIn("<b>Not markup</b>", html)
        with self.assertRaises(ValueError):
            gain_expression([[0, "1;test"]], 2)
        with self.assertRaises(ValueError):
            gain_expression([[1, 1], [1, .5]], 2)

    def test_reach_intervention_requires_comparable_retention_samples(self):
        model = {"duration_seconds": 10, "qualified_starts": 300, "retention_definition": "qualified",
                 "retention_source": "platform export", "retention": [
                     {"seconds": 2, "fraction": .8}, {"seconds": 4, "fraction": .72}]}
        target = {**model, "retention": [{"seconds": 2, "fraction": .8}, {"seconds": 4, "fraction": .54}]}
        self.assertIsNone(find_retention_intervention(target, [model]*4, []))
        out = find_retention_intervention(target, [model]*5, [{"start": 2, "end": 5, "purpose": "reveal"}])
        self.assertEqual(out["edit_beat"], "reveal")
        self.assertEqual(out["seconds"], [2, 4])

    def test_ducked_music_and_other_buses_keep_exact_pcm_span(self):
        with TemporaryDirectory() as folder:
            directory = Path(folder)
            for name, duration, hz in (("voice", .37, 380), ("bed", 1.25, 160), ("fx", .14, 780)):
                run(["ffmpeg", "-v", "error", "-nostdin", "-f", "lavfi", "-i",
                     f"sine=f={hz}:duration={duration}", str(directory / f"{name}.wav")])
            settings = {"dialogue": [{"file": "voice.wav", "normalize": False}],
                        "music": {"file": "bed.wav"}, "effects": [{"file": "fx.wav", "at": .1}]}
            result = mix(settings, directory, directory, .917)
            self.assertEqual(set(result), {"premix.wav", "stem-dialogue.wav", "stem-music.wav", "stem-effects.wav"})
            for name in result:
                self.assertEqual(int(probe(directory / name)["streams"][0]["duration_ts"]), 44016)


if __name__ == "__main__":
    unittest.main()
