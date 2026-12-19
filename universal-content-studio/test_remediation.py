"""Targeted regression checks for the audit remediation paths."""
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

from ass_titles import ass_document, overlay
from creative_plan import compile_story
from delivery_checks import delivery_checks, issues_for_luma, masking_candidates
from reference_style import pacing_profile
from review_render import review
from studio import local_input, media_capabilities, probe, render, run
from triage import luma_metrics, recommendations


class RemediationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def media(self, name, source, seconds=2):
        output=self.root/name
        run(["ffmpeg","-v","error","-f","lavfi","-i",source,"-t",str(seconds),
             "-c:v","libx264","-pix_fmt","yuv420p",str(output)])
        return output

    def test_motion_and_local_title_keep_frame_count(self):
        picture=self.media("source.mp4","testsrc2=s=320x240:r=24")
        plan={"size":[240,320],"fps":24,
              "clips":[{"file":str(picture),"start":0,"end":2,
                        "motion":{"type":"push_in","from":1,"to":1.12}}]}
        moved=self.root/"motion.mp4"
        stream=render(plan,moved)["streams"][0]
        self.assertEqual(int(stream["nb_frames"]),48)
        def still(source, at):
            return run(["ffmpeg","-v","error","-ss",at,*local_input(source),
                        "-frames:v","1","-f","md5","-"]).stdout
        flat=self.root/"flat.mp4"
        del plan["clips"][0]["motion"]
        render(plan,flat)
        self.assertNotEqual(still(moved,"1.5"),still(flat,"1.5"))
        out=self.root/"title.mp4"
        evidence=overlay(moved,out,[{"start":.25,"end":1.8,"text":"Workshop","style":"Title"}])
        self.assertEqual(evidence["caption_bounds"]["status"],"sampled_safe")
        self.assertEqual(int(probe(out)["streams"][0]["nb_frames"]),48)
        self.assertNotEqual(still(out,"1"),still(moved,"1"))
        with self.assertRaises(ValueError):
            ass_document([{"start":0,"end":1,"text":r"{\pos(0,0)}"}],240,320,2,"Arial")

    def test_expected_geometry_frames_and_missing_audio_in_one_report(self):
        picture=self.media("dark.mp4","color=black:s=320x240:r=24")
        checks=delivery_checks(picture,size=[240,320],frames=40,expect_audio=True)
        codes={i["code"] for i in checks["issues"]}
        self.assertTrue(checks["decode_verified"])
        self.assertEqual(checks["decoded_video_frames"],48)
        self.assertTrue({"unexpected_canvas","unexpected_frame_count","missing_audio",
                         "black_interval","frozen_interval"} <= codes,codes)
        self.assertEqual(issues_for_luma([(0,20),(.04,180),(.08,20)])[0]["at"],.04)
        result=review(picture,self.root/"review")
        self.assertLessEqual(len(result["frames"]),12)
        self.assertTrue((self.root/"review"/result["contact_sheet"]).is_file())

    def test_triage_respects_duplicate_protection_and_intent(self):
        frames=[bytes([12])*160*90]*4
        metrics=luma_metrics(frames)
        common={"duration":2,**metrics}
        shots=recommendations([{"id":"a",**common},{"id":"b",**common},{"id":"c",**common,"protected":True}])
        self.assertEqual([s["recommendation"] for s in shots],["review","reject","keep"])
        self.assertIn("underexposure_candidate",shots[0]["reasons"])
        self.assertIn("duplicate_sample",shots[1]["reasons"])
        self.assertEqual(recommendations([{"id":"intent",**common,"intent":["dark"]}])[0]["recommendation"],"keep")

    def test_required_evidence_and_triage_both_gate_story_selection(self):
        def cand(name,tags,triage):
            return {"id":name,"file":name,"start":0,"end":3,"tags":tags,"triage":triage}
        beat={"purpose":"show engraving","seconds":2,"weights":{"detail":5},"required_tags":["engraving"],
              "candidates":[cand("bad",["detail","engraving"],"reject"),
                            cand("irrelevant",["detail"],"keep"),
                            cand("use",["detail","engraving"],"review")]}
        result=compile_story({"beats":[beat]})
        self.assertEqual(result["beats"][0]["source_id"],"use")

    def test_reference_profile_accepts_timestamped_observation(self):
        picture=self.media("source.mp4","testsrc2=s=320x240:r=24")
        refs=pacing_profile(picture,observations={"composition":[{"at":.5,"note":"context wide"}]})
        self.assertEqual(refs["shot_seconds"],[2])
        self.assertEqual(refs["observations"]["composition"][0]["at"],.5)
        with self.assertRaises(ValueError):
            pacing_profile(picture,observations={"typography":[{"at":3,"note":"late"}]})

    def test_aligned_stems_report_masking_candidate(self):
        speech = self.root/"speech.wav"
        music = self.root/"music.wav"
        for target, frequency in ((speech,700),(music,400)):
            run(["ffmpeg","-v","error","-f","lavfi","-i",f"sine=f={frequency}:r=48000:d=1",
                 "-c:a","pcm_s16le",str(target)])
        self.assertEqual(masking_candidates(speech,music)[0]["at"],0)

    def test_build_without_libass_has_an_explicit_diagnostic(self):
        picture=self.root/"source.mp4"
        picture.touch()
        with patch("ass_titles.media_capabilities",return_value={"filters":{"ass":False}}):
            with self.assertRaisesRegex(RuntimeError,"with libass"):
                overlay(picture,self.root/"new.mp4",[])

    def test_filter_listing_handles_both_ffmpeg_flag_widths(self):
        from subprocess import CompletedProcess
        for flags in ("..","..."):
            version=CompletedProcess([],0,stdout="ffmpeg version test")
            filters=CompletedProcess([],0,stdout=f" {flags} ass V->V\n")
            with patch("studio.executable",return_value="ffmpeg"), patch("studio.run",side_effect=[version,filters]):
                self.assertTrue(media_capabilities()["filters"]["ass"])
