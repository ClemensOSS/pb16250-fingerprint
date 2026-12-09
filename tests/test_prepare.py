"""Test firmware-marker handling without touching host files or hardware."""
from pathlib import Path
import subprocess, tempfile, unittest
ROOT = Path(__file__).resolve().parents[1]
class FirmwareMarkerTests(unittest.TestCase):
    def test_only_changes_invalidate_marker(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            fw = base / 'firmware'; stamp = base / 'stamp'; marker = base / 'bcm_fw_status.txt'
            fw.write_text('6.4.062')
            text = (ROOT / 'scripts/prepare-fprintd').read_text()
            text = text.replace('/usr/lib/pb16250-fingerprint/vendor/var/lib/fprint/.broadcomCv3plusFW/bcm_cv_current_version.txt', str(fw))
            text = text.replace('/run/pb16250-fingerprint-firmware-version', str(stamp))
            text = text.replace('/run/bcm_fw_status.txt', str(marker))
            def run(): subprocess.run(['sh', '-eu'], input=text, text=True, check=True)
            marker.touch(); run()
            self.assertFalse(marker.exists())
            self.assertEqual(stamp.read_text(), fw.read_text())
            marker.touch(); run()
            self.assertTrue(marker.exists())
            fw.write_text('next version'); run()
            self.assertFalse(marker.exists())
