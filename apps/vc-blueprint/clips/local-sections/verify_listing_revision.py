import importlib.util,unittest
from pathlib import Path
from PIL import ImageChops
R=Path(__file__).parent
class ListingRevisionTest(unittest.TestCase):
 def test_explicit_inventory_and_cinematic_standoff(self):
  sp=importlib.util.spec_from_file_location('s',R/'next_three.py');m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m)
  self.assertEqual(m.OFFER_SOURCES[3],'Stolen inventory')
  self.assertEqual(m.OFFER_SOURCES[4],'Counterfeit product')
  self.assertTrue(callable(m.standoff))
  self.assertIn('glare-eye',m.glare_svg(0))
  self.assertIn('glare-brow',m.glare_svg(3))
  # Actual eye-panel motion and a meaningful departure from the preceding wide shot.
  self.assertIsNotNone(ImageChops.difference(m.frame(4,21).crop((0,360,1280,660)),m.frame(4,21.4).crop((0,360,1280,660))).getbbox())
  self.assertNotEqual(m.frame(4,19.9).crop((0,360,1280,660)).tobytes(),m.frame(4,21).crop((0,360,1280,660)).tobytes())
if __name__=='__main__':unittest.main()
