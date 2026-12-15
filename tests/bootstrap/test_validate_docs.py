import tempfile
import unittest
from pathlib import Path

from tools.bootstrap.validate_docs import REQUIRED, validate


class DocumentationTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        for name, heading in REQUIRED.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(heading + '\n', encoding='utf-8')

    def test_valid_inventory(self):
        validate(self.root)

    def test_missing(self):
        (self.root / 'README.md').unlink()
        with self.assertRaisesRegex(ValueError, 'Missing or unsafe'):
            validate(self.root)

    def test_symlink(self):
        path = self.root / 'README.md'
        path.unlink()
        path.symlink_to(self.root / 'ROADMAP.md')
        with self.assertRaisesRegex(ValueError, 'Missing or unsafe'):
            validate(self.root)

    def test_heading(self):
        (self.root / 'README.md').write_text('# Incorrect\n', encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'Unexpected heading'):
            validate(self.root)

    def test_conflict(self):
        (self.root / 'README.md').write_text(REQUIRED['README.md'] + '\n<<<<<<< HEAD\n', encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'Unresolved conflict'):
            validate(self.root)
