"""Geometry and integration checks; no full-film encoding."""
import importlib.util
from pathlib import Path
import unittest
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent

class CharacterTests(unittest.TestCase):
    def test_character_contract(self):
        self.assertTrue((ROOT / 'kurzgesagt_characters.py').exists(), 'shared character module missing')
        import kurzgesagt_characters as k
        for role in ('founder', 'corporate', 'helper', 'student', 'worker'):
            c = k.Character(role)
            self.assertAlmostEqual(c.body_diameter / c.height, .66)
            self.assertAlmostEqual(c.head_diameter / c.body_diameter, 1/3)
            svg = c.svg(look=-1, glare=1)
            root = ET.fromstring('<svg>'+svg+'</svg>')
            self.assertEqual(len(root.findall('.//*[@data-part="eye"]')), 2)
            self.assertEqual(len(root.findall('.//*[@data-part="limb"]')), 4)
            self.assertNotIn('gradient', svg.lower())
            self.assertNotIn('url(', svg)

    def test_all_scenes_and_import(self):
        spec = importlib.util.spec_from_file_location('founder_redesign', ROOT / 'render.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        for i, beat in enumerate(module.BEATS):
            with self.subTest(scene=i):
                image = module.frame(i, (beat['end'] - beat['start']) * .65)
                self.assertEqual(image.size, (1920, 1080))

if __name__ == '__main__':
    unittest.main()
