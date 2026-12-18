import unittest,tempfile,pathlib,studio
class Tests(unittest.TestCase):
 def test_pipeline(self):
  with tempfile.TemporaryDirectory() as d:
   p=pathlib.Path(d); src=p/'source.mp4'; out=p/'out.mp4'
   studio.run(['ffmpeg','-v','error','-f','lavfi','-i','testsrc2=size=160x120:rate=30','-t','2','-c:v','libx264',str(src)])
   plan={'size':[160,120],'clips':[{'file':str(src),'start':0,'end':1},{'file':str(src),'start':1,'end':2}]}
   m=studio.render(plan,out); self.assertAlmostEqual(float(m['format']['duration']),2,delta=.15)
   with self.assertRaises(ValueError): studio.render(plan,out)
   plan['clips'][0]['end']=99
   with self.assertRaises(ValueError): studio.render(plan,p/'bad.mp4')
 def test_db(self):
  with tempfile.TemporaryDirectory() as d:
   db=pathlib.Path(d)/'data.db'; row={'platform':'youtube','post_id':'a','observed_at':'2026-12-18','views':100,'avg_watch_seconds':2,'duration_seconds':10}
   studio.record(db,row); studio.record(db,row); r=studio.report(db); self.assertEqual(len(r),1); self.assertEqual(r[0]['watch_fraction'],.2); self.assertTrue(r[0]['hypotheses'])
   row['views']=-1
   with self.assertRaises(ValueError): studio.record(db,row)
if __name__=='__main__': unittest.main()
