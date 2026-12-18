import unittest

from edit_assist import choose_crop, plan_framing, shortlist
from studio import segment_filters


class EditingDecisionsTests(unittest.TestCase):
    def test_changed_brief_changes_order_without_technical_override(self):
        candidates = [{"id": "wide", "tags": ["context"]}, {"id": "detail", "tags": ["craft"]}]
        for label, expected in (("craft", "detail"), ("context", "wide")):
            result = shortlist(candidates, {label: 4}, measure=lambda item: {"focus": 0})
            self.assertEqual(result["candidates"][0]["id"], expected)

    def test_reframe_resets_and_falls_back_at_cut(self):
        plan = {"fps": 25, "clips": [{"file": "test.mp4", "start": 0, "end": 4,
                                      "framing": {"mode": "face", "hint": .7, "scan_cuts": True}}]}
        def track(file, start, end, hint):
            good = [(hint - .02, hint + .02, .9)]
            return choose_crop([good] * 10 if start == 0 else [[]] * 10, hint, .32, 12)
        report = plan_framing(plan, track, lambda file: [2])
        self.assertEqual([row["layout"] for row in report["framing"]], ["crop", "fit"])
        self.assertEqual(report["plan"]["clips"][1]["start"], 2)
        self.assertNotIn("crop_anchor", report["plan"]["clips"][1])

    def test_brief_prior_rejects_large_crop_excursion(self):
        observations = [[(.45, .49, .9)]] * 9 + [[(.62, .72, .9)]] * 3
        self.assertIsNone(choose_crop(observations, .55, .24, 12)[0])

    def test_renderer_enforces_numeric_crop_anchor(self):
        with self.assertRaises(ValueError):
            segment_filters({"crop_anchor": "0;test"}, 0, 1, 320, 568, 25, False)
        _, filters, _ = segment_filters({"crop_anchor": .7}, 0, 1, 320, 568, 25, False)
        self.assertIn("crop=320:568:(iw-ow)*0.7", filters)

    def test_grade_cannot_colour_the_generated_padding(self):
        _, filters, _ = segment_filters({}, 0, 1, 320, 568, 25, False, "grade-0.cube")
        self.assertLess(filters.index("lut3d"), filters.index("pad="))


if __name__ == "__main__":
    unittest.main()
