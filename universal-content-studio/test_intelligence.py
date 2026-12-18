import unittest,tempfile,pathlib,json
from intelligence import inspect_media,compare,import_rows
from studio import run
class Tests(unittest.TestCase):
 def test_media(self):
  with tempfile.TemporaryDirectory() as d:
   p=pathlib.Path(d)/'black.mp4';run(['ffmpeg','-v','error','-f','lavfi','-i','color=black:s=160x120:r=25:d=1','-c:v','libx264',str(p)])
   r=inspect_media(p);self.assertAlmostEqual(r['duration'],1,places=1);self.assertTrue(r['black_intervals']);self.assertEqual(len(r['sha256']),64)
 def test_import(self):
  with tempfile.TemporaryDirectory() as d:
   p=pathlib.Path(d)/'rows.json';db=str(pathlib.Path(d)/'data.db');r=dict(platform='youtube',post_id='a',observed_at='2026-12-18T00:00:00Z',concept='luxury',views=100,shares=5,duration_seconds=10,avg_watch_seconds=8)
   p.write_text(json.dumps([r]));import_rows(db,p);import_rows(db,p);g=compare(db)['groups'][0];self.assertEqual(g['posts'],1);self.assertEqual(g['metrics']['watch_fraction']['median'],.8)
   r['views']=-1;p.write_text(json.dumps([r]));self.assertRaises(ValueError,import_rows,db,p)
if __name__=='__main__': unittest.main()
