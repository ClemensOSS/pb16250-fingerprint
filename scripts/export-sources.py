#!/usr/bin/env python3
"""Export three independent source packages with preserved upstream inputs."""
import hashlib, json, shutil, subprocess, sys, tarfile
from pathlib import Path
root = Path(__file__).resolve().parents[1]
if len(sys.argv) != 2:
    raise SystemExit('Usage: scripts/export-sources.py NEW_OUTPUT_DIRECTORY')
out = Path(sys.argv[1]).resolve()
if out.exists():
    raise SystemExit('Choose a new output directory: ' + str(out))
for item in json.loads((root / 'sources.lock.json').read_text()):
    p = root / 'downloads' / item['file']
    if hashlib.sha256(p.read_bytes()).hexdigest() != item['sha256']:
        raise SystemExit('Checksum mismatch: ' + str(p))
# Check that the original source archives match Ubuntu source metadata, too.
dsc = next((root / 'downloads').glob('*.dsc')).read_text()
for item in json.loads((root / 'sources.lock.json').read_text()):
    if item['file'].endswith(('.tar.bz2', '.debian.tar.xz')):
        if not any(item['sha256'] in line and item['file'] in line for line in dsc.splitlines()):
            raise SystemExit('Ubuntu source metadata checksum mismatch')
out.mkdir(parents=True)
versions = [('pb16250-libfprint-tod', '1.94.7+tod1-1'),
            ('pb16250-broadcom-cv3plus', '6.4.372+fw6.4.062-1'),
            ('pb16250-fingerprint', subprocess.check_output(
                ['dpkg-parsechangelog', '-SVersion', '-l',
                 str(root / 'packaging/pb16250-fingerprint/debian/changelog')],
                text=True).strip())]
for source, version in versions:
    parent = out / source
    parent.mkdir()
    upstream = version.rsplit('-', 1)[0] if '-' in version else version
    tree = parent / (source + '-' + upstream)
    if source == 'pb16250-libfprint-tod':
        archive = root / 'downloads/libfprint_1.94.7+tod1.orig.tar.bz2'
        with tarfile.open(archive) as tar:
            tar.extractall(parent, filter='data')
        dirs = [p for p in parent.iterdir() if p.is_dir()]
        assert len(dirs) == 1
        dirs[0].rename(tree)
        shutil.copy2(archive, parent / (source + '_' + upstream + '.orig.tar.bz2'))
    elif source == 'pb16250-broadcom-cv3plus':
        tree.mkdir()
        shutil.copy2(next((root / 'downloads').glob('*.deb')), tree / 'vendor.deb')
        with tarfile.open(parent / (source + '_' + upstream + '.orig.tar.xz'), 'w:xz') as tar:
            tar.add(tree, arcname=tree.name)
    else:
        tree.mkdir()
        for name in ['scripts', 'config', 'manual', 'tests']:
            shutil.copytree(root / name, tree / name, ignore=shutil.ignore_patterns('__pycache__'))
    shutil.copytree(root / 'packaging' / source / 'debian', tree / 'debian')
    subprocess.run(['dpkg-source', '-b', str(tree)], cwd=parent, check=True)
(out / 'build-order.tsv').write_text(''.join(f'{s}\t{v}\n' for s, v in versions))
