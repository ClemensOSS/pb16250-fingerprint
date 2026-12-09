#!/usr/bin/env python3
"""Check payload isolation and preservation of every vendor payload byte."""
import hashlib, subprocess, sys, tempfile
from pathlib import Path
repo = Path(sys.argv[1]).resolve()
root = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as tmp:
    dest = Path(tmp) / 'combined'
    for deb in repo.glob('*.deb'):
        if '-dbgsym_' in deb.name:
            continue
        subprocess.run(['dpkg-deb', '-x', str(deb), str(dest)], check=True)
    vendor = Path(tmp) / 'vendor'
    subprocess.run(['dpkg-deb', '-x', str(next((root / 'downloads').glob('*.deb'))), str(vendor)], check=True)
    for f in vendor.rglob('*'):
        if f.is_file():
            p = dest / 'usr/lib/pb16250-fingerprint/vendor' / f.relative_to(vendor)
            assert p.read_bytes() == f.read_bytes(), p
    assert not (dest / 'usr/lib/x86_64-linux-gnu/libfprint-2.so.2').exists()
    assert not (dest / 'etc/pam.d').exists()
    assert (dest / 'usr/lib/pb16250-fingerprint/lib/libfprint-2.so.2').exists()
    assert (dest / 'usr/lib/systemd/system/fprintd.service.d/60-pb16250-fingerprint.conf').exists()
print('PASS: private payload, vendor bytes intact, no system library or PAM replacement')
