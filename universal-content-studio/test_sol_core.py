import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from intelligence import import_rows
from learning import add, list_entries
from platform_insights import history, instagram, store, youtube
from studio import render, report, run


class CoreTests(unittest.TestCase):
    def test_batch_rolls_back_on_late_error(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            db, source = root / 'metrics.db', root / 'input.json'
            row = dict(platform='youtube', post_id='old', observed_at='2026-12-18T00:00:00Z',
                       views=100)
            source.write_text(json.dumps([row]), encoding='utf-8')
            import_rows(db, source)
            source.write_text(json.dumps([{**row, 'views': 200}, {**row, 'views': -1}]),
                              encoding='utf-8')
            with self.assertRaises(ValueError):
                import_rows(db, source)
            self.assertEqual(report(db)[0]['views'], 100)

    def test_youtube_retention_storage(self):
        fixture = {'columnHeaders': [{'name': 'elapsedVideoTimeRatio'},
                                     {'name': 'audienceWatchRatio'}], 'rows': [[0.5, 0.7]]}
        with patch('platform_insights.get_json', return_value=fixture) as request:
            result = youtube('123456789AB', '2026-08-01', '2026-08-31', 'secret', retention=True)
        self.assertEqual(request.call_args.args[1]['dimensions'], 'elapsedVideoTimeRatio')
        with tempfile.TemporaryDirectory() as folder:
            db = Path(folder) / 'insights.db'
            snapshot = store(db, result)
            self.assertEqual(history(db, 'youtube', '123456789AB'), [snapshot])
            self.assertNotIn('secret', json.dumps(snapshot))

    def test_instagram_keeps_values_and_excludes_paging(self):
        fixture = {'data': [{'name': 'reach', 'period': 'lifetime', 'values': [{'value': 0}]}],
                   'paging': {'next': 'token-bearing-url'}}
        with patch('platform_insights.get_json', return_value=fixture) as request:
            result = instagram('123', 'v24.0', 'secret', 'reach')
        self.assertEqual(request.call_args.args[0], 'https://graph.instagram.com/v24.0/123/insights')
        self.assertEqual(result['measurements'][0]['values'], [{'value': 0}])
        self.assertNotIn('token-bearing-url', json.dumps(result))

    def test_retimed_segment_with_audio(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / 'source.mp4'
            run(['ffmpeg','-v','error','-f','lavfi','-i','testsrc2=size=160x120:rate=30',
                 '-f','lavfi','-i','sine=frequency=440:sample_rate=48000',
                 '-t','2','-c:v','libx264','-c:a','aac',str(source)])
            captions = root / 'caps.srt'
            captions.write_text('1\n00:00:00,100 --> 00:00:00,800\nCaption\n', encoding='utf-8')
            result = render(dict(size=[160, 120], captions=str(captions), clips=[dict(file=str(source), start=0, end=2,
                            speed=2, saturation=0.8, fade_in=0.2, gain_db=-2)]), root / 'output.mp4')
            self.assertAlmostEqual(float(result['format']['duration']), 1, delta=0.09)
            self.assertEqual({s['codec_type'] for s in result['streams']}, {'video', 'audio', 'subtitle'})
            audio = next(s for s in result['streams'] if s['codec_type'] == 'audio')
            self.assertAlmostEqual(float(audio['duration']), 1, delta=0.04)

    def test_experiment_result_links_to_brand_plan(self):
        with tempfile.TemporaryDirectory() as folder:
            db = Path(folder) / 'study.db'
            plan = dict(kind='experiment_plan', variable='opening', control='wide',
                        variant='detail', metric='shares', window='7 days', assignment='random')
            plan_id = add(db, 'shop', plan)['id']
            result = dict(kind='experiment_result', plan_id=plan_id, sample_sizes=[20, 20],
                          effect=0, uncertainty='wide', decision='retest', source='export')
            with self.assertRaises(ValueError):
                add(db, 'another shop', result)
            add(db, 'shop', result)
            self.assertEqual([r['entry'] for r in list_entries(db, 'shop')], [plan, result])
