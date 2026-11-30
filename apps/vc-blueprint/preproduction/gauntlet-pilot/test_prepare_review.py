import importlib.util
import json
from pathlib import Path
import tempfile
import unittest


class ReviewPackageTests(unittest.TestCase):
    def setUp(self):
        spec = importlib.util.spec_from_file_location('prepare_review', Path(__file__).with_name('prepare_review.py'))
        self.module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.module)
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.ref = self.root / 'famous-reference.jpg'
        self.candidate = self.root / 'our-candidate.jpg'
        # The packager copies bytes; it does not decode or judge images.
        self.ref.write_bytes(b'reference bytes')
        self.candidate.write_bytes(b'candidate bytes')

    def test_identical_content_cannot_be_its_own_benchmark(self):
        self.candidate.write_bytes(self.ref.read_bytes())
        with self.assertRaises(ValueError):
            self.module.prepare(self.ref, self.candidate, self.root / 'review', 'still')
        self.assertFalse((self.root / 'review').exists())

    def test_existing_review_is_never_overwritten(self):
        out = self.root / 'review'
        out.mkdir()
        marker = out / 'keep.txt'
        marker.write_text('preserve')
        with self.assertRaises(FileExistsError):
            self.module.prepare(self.ref, self.candidate, out, 'still')
        self.assertEqual(marker.read_text(), 'preserve')

    def test_package_preserves_bytes_without_disclosing_roles_to_critic(self):
        out = self.root / 'review'
        self.module.prepare(self.ref, self.candidate, out, 'still')
        private = json.loads((out / 'private-map.json').read_text())
        critic = out / 'critic'
        self.assertEqual({p.name for p in critic.iterdir()}, {'A.jpg', 'B.jpg', 'INSTRUCTIONS.md'})
        for label, item in private['labels'].items():
            self.assertEqual((critic / (label + '.jpg')).read_bytes(), Path(item['path']).read_bytes())
            self.assertEqual(item['sha256'], self.module.sha256(Path(item['path'])))
        instructions = (critic / 'INSTRUCTIONS.md').read_text()
        self.assertNotIn(str(self.ref), instructions)
        self.assertNotIn(str(self.candidate), instructions)
        self.assertFalse(private['creative_approval'])
        self.assertEqual(private['evidence_scope'], 'still')

    def test_mismatched_media_and_empty_files_are_rejected(self):
        with self.assertRaises(ValueError):
            self.module.prepare(self.ref, self.candidate, self.root / 'review', 'video')
        self.candidate.write_bytes(b'')
        with self.assertRaises(ValueError):
            self.module.prepare(self.ref, self.candidate, self.root / 'review', 'still')


if __name__ == '__main__':
    unittest.main()
