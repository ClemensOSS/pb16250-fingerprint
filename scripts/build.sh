#!/bin/bash
set -euo pipefail
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
[[ $# == 1 ]] || { echo 'Usage: scripts/build.sh NEW_OUTPUT_DIRECTORY'; exit 2; }
python3 "$root/scripts/fetch.py"
python3 "$root/scripts/export-sources.py" "$1"
out=$(realpath "$1")
chroot=${SBUILD_CHROOT:-"$root/build/sbuild/trixie-amd64.tar.zst"}
if [[ ! -s "$chroot" ]]; then
    mkdir -p "$(dirname "$chroot")"
    mmdebstrap --mode=unshare --variant=buildd --architectures=amd64 \
        --include=ca-certificates --skip=output/dev trixie "$chroot" https://deb.debian.org/debian
fi
mkdir -p "$out/repo"
while IFS=$'\t' read -r source version; do
    (
        cd "$out/$source"
        extra=()
        if compgen -G "$out/repo/*.deb" >/dev/null; then extra=(--extra-package="$out/repo"); fi
        sbuild --chroot-mode=unshare --chroot="$chroot" --dist=trixie --arch=amd64 \
            --arch-all --no-source --jobs="${JOBS:-4}" "${extra[@]}" "${source}_${version}.dsc"
        if grep -q '^E: ' "${source}_${version}_amd64.build"; then
            echo "Build or Lintian errors in $source" >&2
            exit 1
        fi
        cp ./*.deb "$out/repo/"
    )
done < "$out/build-order.tsv"
python3 "$root/scripts/check-packages.py" "$out/repo"
python3 "$root/scripts/publish-local.py" "$out/repo"
