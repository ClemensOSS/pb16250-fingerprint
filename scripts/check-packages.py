#!/usr/bin/env python3
"""Check payload isolation, and that the installer unpacks every vendor byte."""
import json, subprocess, sys, tempfile
from pathlib import Path
repo = Path(sys.argv[1]).resolve()
root = Path(__file__).resolve().parents[1]
vendor_deb = next((root / 'downloads').glob('*broadcom*.deb'))
with tempfile.TemporaryDirectory() as tmp:
    dest = Path(tmp) / 'combined'
    for deb in repo.glob('*.deb'):
        if '-dbgsym_' in deb.name:
            continue
        subprocess.run(['dpkg-deb', '-x', str(deb), str(dest)], check=True)
    # No package may contain Broadcom's files: they are not redistributable.
    assert not (dest / 'usr/lib/pb16250-fingerprint/vendor').exists()
    assert not list(dest.rglob('*broadcom-cv3plus.so')), 'vendor library packaged'
    # The installer's pin is the one in sources.lock.json ...
    lock = dest / 'usr/share/pb16250-fingerprint/broadcom.json'
    pinned = next(i for i in json.loads((root / 'sources.lock.json').read_text())
                  if 'broadcom' in i['file'])
    assert json.loads(lock.read_text()) == pinned
    # ... and its helper unpacks the vendor package byte for byte.
    target = Path(tmp) / 'target'
    subprocess.run([str(dest / 'usr/sbin/pb16250-fingerprint-get-broadcom'),
                    '--root', str(target), '--lock', str(lock), '--deb', str(vendor_deb)], check=True)
    vendor = Path(tmp) / 'vendor'
    subprocess.run(['dpkg-deb', '-x', str(vendor_deb), str(vendor)], check=True)
    for f in vendor.rglob('*'):
        if f.is_file():
            p = target / 'usr/lib/pb16250-fingerprint/vendor' / f.relative_to(vendor)
            assert p.read_bytes() == f.read_bytes(), p
    assert not (dest / 'usr/lib/x86_64-linux-gnu/libfprint-2.so.2').exists()
    assert not (dest / 'etc/pam.d').exists()
    assert (dest / 'usr/lib/pb16250-fingerprint/lib/libfprint-2.so.2').exists()
    assert (dest / 'usr/lib/systemd/system/fprintd.service.d/60-pb16250-fingerprint.conf').exists()
print('PASS: no vendor payload packaged, installer unpacks vendor bytes intact, '
      'no system library or PAM replacement')
