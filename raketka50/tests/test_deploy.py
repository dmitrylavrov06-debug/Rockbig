"""Exercise update and rollback in temporary directories without touching systemd."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from scripts import deploy


class Deployment(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        app = self.folder/'app'
        app.mkdir()
        self.backup = self.folder/'backup'
        self.backup.mkdir()
        self.app = app
        self.orig = dict(deploy.BASE)
        for name in self.orig:
            (app/name).write_text('old')
            self.orig[name] = deploy.hashlib.sha256(b'old').hexdigest()
        for mock in [patch.object(deploy,'APP',app), patch.object(deploy,'BASE',self.orig),
                     patch.object(deploy.tempfile,'mkdtemp',return_value=str(self.backup)),
                     patch.object(deploy.subprocess,'run')]:
            mock.start()
            self.addCleanup(mock.stop)

    def test_upgrade(self):
        with patch.object(deploy,'check'), patch.object(deploy,'restart') as restart:
            deploy.update()
            deploy.update()
            restart.assert_called_once()
        for name in self.orig:
            self.assertEqual((self.backup/name).read_text(),'old')
        for name in [*self.orig, *deploy.ART]:
            self.assertEqual((self.app/name).read_bytes(),(deploy.SRC/name).read_bytes())

    def test_abort_on_local_changes(self):
        (self.app/'partner.py').write_text('custom')
        with self.assertRaises(RuntimeError):
            deploy.update()
        self.assertEqual((self.app/'partner.py').read_text(),'custom')
        self.assertFalse((self.app/'assets').exists())

    def test_rollback(self):
        with patch.object(deploy,'check',side_effect=RuntimeError), patch.object(deploy,'restart') as restart:
            with self.assertRaises(RuntimeError):
                deploy.update()
            self.assertEqual(restart.call_count,2)
        for name in self.orig:
            self.assertEqual((self.app/name).read_text(),'old')
        for name in deploy.ART:
            self.assertFalse((self.app/name).exists())
