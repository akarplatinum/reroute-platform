import unittest
from PIL import ImageChops
import render as p
class NativeTest(unittest.TestCase):
 def test_native_vector_and_text_rendering(self):
  p.install_all()
  for n,t in [(1,21),(4,23),(5,8),(7,4),(8,8),(9,5)]:
   im=p.picture(n,t);self.assertEqual(im.size,(1920,1080));self.assertGreater(len(im.resize((160,90)).getcolors(14400) or []),30)
  self.assertGreater(p.AUDIT['native_svg_calls'],0)
  self.assertGreater(p.AUDIT['native_text_calls'],0)
  self.assertIsNotNone(ImageChops.difference(p.picture(8,1.1),p.picture(8,1.5)).getbbox())
if __name__=='__main__':unittest.main()
