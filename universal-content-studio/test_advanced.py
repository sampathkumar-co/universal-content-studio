import copy
from fractions import Fraction
from pathlib import Path
import tempfile
import unittest
from unittest.mock import MagicMock, patch
import xml.etree.ElementTree as ET

from growth_evidence import evaluate
from studio import run
from telugu_voice import validate_lines
from timeline import export, resolve_import, time_value
from transitions import transition_render
from upstream import beat_check


class AdvancedTests(unittest.TestCase):
    @patch("timeline.probe")
    def test_editable_timeline_keeps_original_media_and_exact_offsets(self, probe):
        probe.return_value={"streams":[{"codec_type":"video","width":1920,"height":1080,
                                         "avg_frame_rate":"30/1","duration":"6"}],
                            "format":{"duration":"6","start_time":"0"}}
        with tempfile.TemporaryDirectory() as scratch:
            project=Path(scratch).resolve()
            clip=project/"a & b.mp4"
            clip.touch()
            output=project/"edit.fcpxml"
            plan={"size":[1920,1080],"fps":30,"clips":[{"file":clip,"start":1,"end":2},
                                                       {"file":clip,"start":3,"end":5}]}
            summary=export(plan,output)
            doc=ET.parse(output)
            self.assertEqual(summary["duration"],"3s")
            self.assertEqual(doc.find(".//media-rep").attrib["src"],clip.as_uri())
            self.assertEqual([c.attrib["offset"] for c in doc.findall(".//asset-clip")],["0s","1s"])
            self.assertEqual(len(doc.findall(".//asset")),1)
            self.assertEqual(time_value(Fraction(1,30)),"1/30s")

    def test_resolve_import_requires_matching_project(self):
        with tempfile.TemporaryDirectory() as scratch:
            xml=Path(scratch).resolve()/"local.fcpxml"
            xml.touch()
            resolve=MagicMock()
            project=resolve.GetProjectManager().GetCurrentProject()
            project.GetName.return_value="Disposable edit"
            project.GetTimelineCount.return_value=0
            with self.assertRaisesRegex(RuntimeError,"expected"):
                resolve_import(xml,"Different project",resolve=resolve)
            project.GetMediaPool.assert_not_called()
            pool=project.GetMediaPool.return_value
            pool.ImportTimelineFromFile.return_value.GetName.return_value="local"
            pool.ImportTimelineFromFile.return_value.GetTrackCount.return_value=1
            result=resolve_import(xml,"Disposable edit",resolve=resolve)
            self.assertEqual(result["video_tracks"],1)
            pool.ImportTimelineFromFile.assert_called_once_with(str(xml),
                {"timelineName":"local","importSourceClips":True})

    def test_unsupported_timeline_effects_require_explicit_choice(self):
        plan={"clips":[{"file":"missing","start":0,"end":1,"speed":1.25}]}
        with tempfile.TemporaryDirectory() as scratch:
            with self.assertRaisesRegex(ValueError,"omit: clip 1 speed"):
                export(plan,Path(scratch)/"edit.fcpxml")

    def test_real_transition_frames_and_audio_crossfade(self):
        with tempfile.TemporaryDirectory() as scratch:
            root=Path(scratch)
            clips=[]
            for color in ("red","blue"):
                source=root/f"{color}.mp4"
                run(["ffmpeg","-v","error","-f","lavfi","-i",f"color={color}:s=160x120:r=30:d=1",
                     "-c:v","libx264",str(source)])
                clips.append(dict(file=str(source),start=0,end=1))
            plan=dict(size=[160,120],fps=30,clips=clips,
                      transitions=[{"type":"dissolve","frames":12}])
            result=transition_render(plan,root/"transition.mp4")
            self.assertEqual(result["frames"],48)

    def test_growth_separates_public_peers_and_deduplicates_owned(self):
        target=dict(id="owned",platform="youtube",format="short",view_definition="engaged",
                    distribution="organic",window="48h",funnel_definition="version1",
                    duration_seconds=15,published_at="2026-12-01T01:00:00+00:00",
                    observed_at="2026-12-03T01:00:00+00:00",
                    impressions=300,views=120,qualified_starts=100,completed_views=20)
        baseline=dict(target, id="baseline",impressions=1000,qualified_starts=360,completed_views=180)
        historical=[dict(baseline,id=f"baseline{i}") for i in range(5)]
        public_peer=dict(baseline,id="peer",likes=7,comments=1,views=70)
        result=evaluate(dict(first_party=target,prior_posts=[*historical,*copy.deepcopy(historical),
                                                            dict(baseline,id="paid",distribution="paid")],
                             public_target=target,public_competitors=[public_peer,public_peer]))
        self.assertEqual(result["matched_posts"],5)
        self.assertEqual([h["finding"] for h in result["hypotheses"]],
                         ["Distribution is below the matched median.",
                          "Completions per qualified start are below the matched median."])
        self.assertEqual(len(result["public_peers"]),1)
        self.assertNotIn("impressions",result["public_peers"][0])

    def test_voice_input_preserves_telugu_and_rejects_unbounded_pause(self):
        cue=dict(text="నమస్కారం!",pause_after=0.45,speed=0.92)
        self.assertEqual(validate_lines({"lines":[cue]})[0]["text"],cue["text"])
        with self.assertRaises(ValueError):
            validate_lines({"lines":[{**cue,"pause_after":10}]})

    @patch("upstream.checked")
    def test_beat_gate_refuses_unsupported_telugu_normalization(self, checked):
        with tempfile.TemporaryDirectory() as scratch:
            p=Path(scratch)
            checked.return_value=p
            (p/"index.html").write_text('<div data-composition-src="beat.html"></div>',encoding="utf-8")
            (p/"beat.html").write_text('<div data-anchor="నమస్కారం"></div>',encoding="utf-8")
            with self.assertRaisesRegex(ValueError,"ASCII"):
                beat_check(p,p,p/"report.json")
