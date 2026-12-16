from pathlib import Path
import tempfile
import unittest
from check_build import check

class Build(unittest.TestCase):
    def test_synthetic_public_private_isolation(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);pub=root/'public';priv=root/'private'
            for p in (pub,priv):
                p.mkdir();(p/'index.html').write_text('synthetic')
            (priv/'student.js').write_text('/api/jp-poc/tutor')
            check(pub,priv)
            (pub/'leak.js').write_text('/api/jp-poc/examples')
            with self.assertRaises(ValueError):check(pub,priv)
            (pub/'leak.js').unlink()
            (priv/'review-data.json').write_text('{}')
            with self.assertRaises(ValueError):check(pub,priv)
