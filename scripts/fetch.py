#!/usr/bin/env python3
"""Download exactly the locked inputs. Never install software."""
import hashlib, json, subprocess
from pathlib import Path
root = Path(__file__).resolve().parents[1]
out = root / 'downloads'
out.mkdir(exist_ok=True)
for item in json.loads((root / 'sources.lock.json').read_text()):
    path = out / item['file']
    if not path.exists():
        subprocess.run(['curl', '--fail', '--location', '--retry', '2',
                        '--output', str(path), item['url']], check=True)
    if hashlib.sha256(path.read_bytes()).hexdigest() != item['sha256']:
        raise SystemExit('Checksum mismatch: ' + str(path))
    print('Verified', path.name)
