#!/usr/bin/env python3
"""Exercise the Broadcom download helper with a local stand-in package."""
import hashlib, json, subprocess, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HELPER = ROOT / 'scripts/get-broadcom'
VENDOR = 'usr/lib/pb16250-fingerprint/vendor'


class GetBroadcomTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        t = Path(self.tmp.name)
        pkg = t / 'pkg'
        (pkg / 'DEBIAN').mkdir(parents=True)
        (pkg / 'DEBIAN/control').write_text(
            'Package: fake-vendor\nVersion: 1\nArchitecture: all\n'
            'Maintainer: test <test@example.invalid>\nDescription: test\n')
        (pkg / 'var/lib/fprint/fw').mkdir(parents=True)
        (pkg / 'var/lib/fprint/fw/firmware.bin').write_bytes(b'\x00\x01firmware')
        self.deb = t / 'fake-vendor.deb'
        subprocess.run(['dpkg-deb', '--root-owner-group', '-b', str(pkg), str(self.deb)],
                       check=True, capture_output=True)
        self.lock = t / 'broadcom.json'
        self.write_lock(hashlib.sha256(self.deb.read_bytes()).hexdigest())
        self.root = t / 'root'

    def tearDown(self):
        self.tmp.cleanup()

    def write_lock(self, digest):
        self.lock.write_text(json.dumps({'file': 'fake-vendor.deb', 'sha256': digest,
                                         'url': 'http://example.invalid/fake-vendor.deb'}))

    def run_helper(self, *args):
        return subprocess.run([str(HELPER), '--root', str(self.root), '--lock', str(self.lock), *args],
                              capture_output=True, text=True)

    def test_unpacks_and_skips_when_installed(self):
        self.assertEqual(self.run_helper('--deb', str(self.deb)).returncode, 0)
        fw = self.root / VENDOR / 'var/lib/fprint/fw/firmware.bin'
        self.assertEqual(fw.read_bytes(), b'\x00\x01firmware')
        # Installed and cached: no download is attempted (the URL is invalid).
        result = self.run_helper()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('already installed', result.stdout)
        # --force unpacks again from the cache, still without downloading.
        self.assertEqual(self.run_helper('--force').returncode, 0)

    def test_rejects_checksum_mismatch(self):
        self.write_lock('0' * 64)
        result = self.run_helper('--deb', str(self.deb))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Checksum mismatch', result.stderr)
        self.assertFalse((self.root / VENDOR).exists())

    def test_remove(self):
        self.run_helper('--deb', str(self.deb))
        self.assertEqual(self.run_helper('--remove').returncode, 0)
        self.assertFalse((self.root / VENDOR).exists())
        self.assertFalse((self.root / 'var/cache/pb16250-fingerprint').exists())


if __name__ == '__main__':
    unittest.main()
