#!/usr/bin/env python3
"""Expose successful local builds as relative links. No network publishing."""
import hashlib, os, sys
from pathlib import Path
root = Path(__file__).resolve().parents[1]
repo = Path(sys.argv[1]).resolve()
for kind in ['runtime', 'debug']:
    out = root / 'packages' / kind
    out.mkdir(parents=True, exist_ok=True)
    for link in out.glob('*.deb'):
        if not link.is_symlink():
            raise SystemExit('Refusing to replace non-symlink: ' + str(link))
        link.unlink()
    for deb in sorted(repo.glob('*.deb')):
        if ('-dbgsym_' in deb.name) != (kind == 'debug'):
            continue
        (out / deb.name).symlink_to(os.path.relpath(deb, out))
    (out / 'SHA256SUMS').write_text(''.join(hashlib.sha256(p.read_bytes()).hexdigest()
        + '  ' + p.name + '\n' for p in sorted(out.glob('*.deb'))))
(root / 'packages/README.md').write_text('Install runtime/*.deb; debug/ is optional.\n'
    'These are relative symlinks into build/. Use cp -aL when copying elsewhere.\n')
