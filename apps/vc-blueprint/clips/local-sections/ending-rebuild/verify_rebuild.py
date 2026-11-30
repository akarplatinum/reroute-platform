import unittest
from PIL import ImageChops
import render as r
class RebuildTest(unittest.TestCase):
 def test_character_articulation_and_story(self):
  a=r.character(1,True,-1);b=r.character(7,True,-1)
  self.assertEqual(a.size,b.size);self.assertIsNotNone(ImageChops.difference(a,b).getbbox())
  for t in [1,6,11,16,21,26,31,36,41,46,49]:
   p=r.frame(t);self.assertEqual(p.size,(1920,1080));self.assertGreater(len(p.resize((160,90)).getcolors(14400) or []),35)
  self.assertEqual(r.state(24)['document'],'Sent · demo')
  self.assertEqual(r.state(28)['planned'],180)
if __name__=='__main__':unittest.main()
