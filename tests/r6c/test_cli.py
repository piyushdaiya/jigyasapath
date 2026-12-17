"""CLI configuration, fresh state and operator bootstrap isolation."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from pilot_r6c.__main__ import main
from pilot_r6c.store import HostedStore
from pilot_r6c.access import AccessConfig
from test_access import CONFIG, sign, cache
import review

class CLITests(unittest.TestCase):
    def test_init_bootstrap_and_serve_dispatch(self):
        with tempfile.TemporaryDirectory(dir=str(Path('/tmp').resolve()),prefix='jpc-') as root:
            path=Path(root)/'state'
            argv=['pilot_r6c','--state',str(path),'--issuer',CONFIG.issuer,'--audience',CONFIG.audience]
            with patch('sys.argv',argv+['init']):
                main()
            with patch('sys.argv',argv+['bootstrap']),patch('sys.stdin.isatty',return_value=False):
                with self.assertRaises(ValueError):main()
            with patch('sys.argv',argv+['bootstrap']),patch('sys.stdin.isatty',return_value=True),patch('pilot_r6c.__main__.getpass',return_value=sign('operator')),patch('pilot_r6c.__main__.KeyCache',return_value=cache()):
                main()
            store=HostedStore(path,review.verify_source(),CONFIG)
            with store.tx() as db:
                self.assertEqual(db.execute('SELECT role,status FROM account').fetchall(),[('admin','active')])
            with patch('sys.argv',argv+['serve']),patch('pilot_r6c.__main__.HostedServer') as srv:
                main()
                srv.return_value.__enter__.return_value.serve_forever.assert_called_once()
            with patch('sys.argv',argv+['bootstrap']),patch('sys.stdin.isatty',return_value=True),patch('pilot_r6c.__main__.getpass',return_value=sign('second')),patch('pilot_r6c.__main__.KeyCache',return_value=cache()):
                with self.assertRaises(ValueError):main()
