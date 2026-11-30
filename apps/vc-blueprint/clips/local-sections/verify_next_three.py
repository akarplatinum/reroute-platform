"""Check visual story states and genuine within-shot motion for the next local clips."""
import importlib.util,unittest
from pathlib import Path
from PIL import ImageChops
R=Path(__file__).parent
class NextThreeTest(unittest.TestCase):
 def test_story_and_motion(self):
  sp=importlib.util.spec_from_file_location('next',R/'next_three.py');m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m)
  for section in [3,4,5]:
   for t in [1.5,7.5,13.5,20.5,23.5]:
    im=m.frame(section,t);self.assertEqual(im.size,(1280,720));self.assertGreater(len(im.resize((160,90)).getcolors(14400) or []),25)
    self.assertIsNotNone(ImageChops.difference(im.crop((0,0,1280,660)),m.frame(section,t+.37).crop((0,0,1280,660))).getbbox())
  self.assertEqual(m.seller_count(6),1);self.assertEqual(m.seller_count(16),4)
  self.assertEqual(m.reseller_proceeds(35,20,10),5)
  self.assertEqual(m.direct_uplift(20,35,11),(.2,4))
if __name__=='__main__':unittest.main()
