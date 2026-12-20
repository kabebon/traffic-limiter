import importlib.util
import pathlib
import unittest
from unittest.mock import patch
import tempfile
import stat
import contextlib
import io
import hashlib
import hmac
import urllib.error

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('preflight', ROOT / 'scripts/preflight.py')
p = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)


class PreflightTests(unittest.TestCase):
    def test_networks(self):
        panel = {'NetworkSettings': {'Networks': {
            'bridge': {'Aliases': ['remnawave']}, 'wrong': {'Aliases': ['other']},
            'custom': {'Aliases': None, 'DNSNames': ['remnawave']},
            'panel-network': {'Aliases': ['remnawave']}}}}
        self.assertEqual(p.network_options(panel), ['custom', 'panel-network'])

    def test_value_validation(self):
        self.assertTrue(p.safe_value('token.ABC_123-xy'))
        for v in ('REPLACE_API_TOKEN', '$(whoami)', 'a\nb', 'abc$xyz', '', None):
            self.assertFalse(p.safe_value(v))
        self.assertTrue(p.valid_uuid('11111111-0000-0000-0000-000000000001'))
        self.assertFalse(p.valid_uuid('00000000-0000-0000-0000-000000000000'))
        self.assertFalse(p.valid_uuid('bad'))

    def test_setup_private_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            path = pathlib.Path(d) / '.env'
            panel = {'Config': {'Env': ['WEBHOOK_SECRET_HEADER=' + 'a'*64]},
                     'NetworkSettings': {'Networks': {'custom': {'Aliases': ['remnawave']}}}}
            with patch.object(p, 'ENV', path), patch('builtins.input', side_effect=[
                '11111111-0000-0000-0000-000000000001', '22222222-0000-0000-0000-000000000002']), patch.object(p.getpass, 'getpass', return_value='fake-test-token'), contextlib.redirect_stdout(io.StringIO()):
                p.setup(panel)
                self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
                original = path.read_text()
                self.assertIn('REMNAWAVE_NETWORK=custom', original)
                self.assertIn('REMNAWAVE_API_TOKEN=fake-test-token', original)
                with self.assertRaises(SystemExit):
                    p.setup(panel)
                self.assertEqual(path.read_text(), original)

    def test_signed_probe(self):
        secret = 'a' * 64
        def reply(req, **_):
            self.assertEqual(req.data, b'{}')
            sig = req.get_header('X-remnawave-signature')
            if sig is None:
                code, msg = 401, b'missing signature'
            else:
                self.assertEqual(sig, hmac.new(secret.encode(), b'{}', hashlib.sha256).hexdigest())
                code, msg = 400, b'missing event type'
            raise urllib.error.HTTPError(req.full_url, code, '', {}, io.BytesIO(msg))
        with patch.object(p, 'config', return_value=({'WEBHOOK_SECRET_VALUE': secret}, 'custom')), patch.object(p.urllib.request, 'urlopen', side_effect=reply), contextlib.redirect_stdout(io.StringIO()):
            p.verify_webhook()


if __name__ == '__main__':
    unittest.main()
