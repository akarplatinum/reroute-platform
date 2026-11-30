from pathlib import Path
import importlib.util,io,unittest,xml.etree.ElementTree as ET
import cairosvg
from PIL import Image,ImageChops
r=Path(__file__).parent
class AnimationTest(unittest.TestCase):
 def test_motion_story_and_frames(self):
  sp=importlib.util.spec_from_file_location('s',r/'render.py');m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m)
  def plate(t):
   svg=m.frame_svg(t);ET.fromstring(svg)
   return Image.open(io.BytesIO(cairosvg.svg2png(bytestring=svg.encode(),output_width=320,output_height=180))).convert('RGB').crop((0,0,320,165))
  for t in [1.5,6.5,11.5,16.5,21.5]:
   im=plate(t);self.assertGreater(len(im.getcolors(52800) or []),20);self.assertIsNotNone(ImageChops.difference(im,plate(t+.4)).getbbox())
  self.assertIn('SOLD BY: THE HELPFUL QUAIL',m.frame_svg(8))
  self.assertIn('SIGN UP FOR MY CLASS',m.frame_svg(18))
  self.assertNotIn('8%',m.frame_svg(18))
if __name__=='__main__':unittest.main()
