import importlib.util,unittest
from pathlib import Path
from PIL import ImageChops
R=Path(__file__).parent
class FinalBatchTest(unittest.TestCase):
 def test_story_and_live_layers(self):
  sp=importlib.util.spec_from_file_location('final',R/'final_batch.py');m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m)
  for n in range(6,11):
   for t in [1.2,4.2,7.2,9.2]:
    im=m.frame(n,t);self.assertEqual(im.size,(1280,720));self.assertGreater(len(im.resize((160,90)).getcolors(14400) or []),25)
    if t==1.2:self.assertIsNotNone(ImageChops.difference(im.crop((0,0,1280,660)),m.frame(n,t+.4).crop((0,0,1280,660))).getbbox(),'Opening action must animate; later charts may hold for reading')
  self.assertEqual(m.replenishment(240,90,30),180)
  self.assertEqual(m.task_state(1),'Proposed');self.assertEqual(m.task_state(5),'Approved');self.assertEqual(m.task_state(9),'Prepared')
if __name__=='__main__':unittest.main()
