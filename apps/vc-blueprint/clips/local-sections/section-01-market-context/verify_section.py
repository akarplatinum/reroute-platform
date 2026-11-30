"""Real renderer smoke check: frame validity, motion, scene coverage and no blank plates."""
import importlib.util
from pathlib import Path
import xml.etree.ElementTree as ET
import io
import unittest
import cairosvg
from PIL import Image, ImageChops

R=Path(__file__).parent
class SectionTest(unittest.TestCase):
 def test_scene_frames_and_actual_motion(self):
  spec=importlib.util.spec_from_file_location('section01',R/'render.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
  for t in [0,2.8,3.5,7.5,8.5,13.5,14.5,18.5,24.5,29.5,31.5,33.9]:
   svg=m.frame_svg(t);root=ET.fromstring(svg);self.assertEqual(root.attrib['viewBox'],'0 0 1280 720')
   im=Image.open(io.BytesIO(cairosvg.svg2png(bytestring=svg.encode(),output_width=320,output_height=180))).convert('RGB')
   self.assertGreater(len(im.getcolors(320*180) or []),20,'Blank or nearly blank frame')
  self.assertIn('17.1%',m.frame_svg(21))
  self.assertNotIn('8%',m.frame_svg(21))
  def plate(t):return Image.open(io.BytesIO(cairosvg.svg2png(bytestring=m.frame_svg(t).encode(),output_width=320,output_height=180))).convert('RGB')
  for t in [0.4,4.5,9.5,16,22,31.5]:self.assertIsNotNone(ImageChops.difference(plate(t),plate(t+.4)).getbbox(),'Static section')
if __name__=='__main__':unittest.main()
