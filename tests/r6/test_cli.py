from contextlib import redirect_stdout
import io
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import sys

import review
from pilot_r6.__main__ import main
from pilot_r6.store import ManagedStore


class CLITests(unittest.TestCase):
    def test_cli_bootstrap_reissue_and_serve(self):
        with TemporaryDirectory() as tmp:
            state=Path(tmp)/'state'
            def run(*args):
                with patch.object(sys,'argv',['pilot_r6','--state',str(state),*args]),redirect_stdout(io.StringIO()) as buf:
                    main()
                    return buf.getvalue()
            self.assertIn('PASS_R6_ISOLATED',run('init'))
            admin=run('bootstrap-admin','--fixture','admin-fixture').splitlines()[-1]
            store=ManagedStore(state,review.verify_source())
            raw=store.sign_in(admin,'admin')
            self.assertEqual(store.principal(raw).identity,('pilot-admin','admin','none'))
            student=run('ticket','--fixture','student-fixture').splitlines()[-1]
            self.assertIsNone(store.principal(store.sign_in(student,'student')).identity)
            with patch('pilot_r6.__main__.ManagedServer') as server:
                server.return_value.__enter__.return_value.server_port=12345
                server.return_value.__enter__.return_value.serve_forever.side_effect=KeyboardInterrupt
                self.assertIn('JP_R6_PREVIEW_STOPPED',run('serve'))
