#!/bin/sh
# CI build. Run as root in a privileged Debian container with a tty (sbuild
# needs user namespaces and /dev/console), from a scratch checkout of the
# repository; see "CI and releases" in manual/building.md:
#
#   docker run --rm -t --privileged -v "$PWD":/src -w /src \
#       -e DIST=trixie debian:trixie sh ci/build.sh
#
# Settings (environment), as in ci/targets.json:
#   DIST          release to build for (default: the container's
#                 VERSION_CODENAME); the package scripts support trixie only
#   KERNEL_SUITE  unused: this project has no kernel modules
#
#  1. Run the unit tests.
#  2. Fetch the locked inputs and build the three source packages with
#     sbuild (scripts/build.sh), as an ordinary user, into out/ (binaries)
#     and out/source/ (source packages, logs).
set -eu

export DEBIAN_FRONTEND=noninteractive
. /etc/os-release
DIST=${DIST:-$VERSION_CODENAME}

group() { echo "::group::$*"; }
endgroup() { echo "::endgroup::"; }
as_builder() { runuser -u builder -- env HOME=/home/builder "$@"; }

if [ "$DIST" != trixie ]; then
	echo "::error::the package scripts build for trixie only, not $DIST" >&2
	exit 1
fi

group "Install build tools"
apt-get update -q
apt-get install -y -q --no-install-recommends \
	ca-certificates git python3 curl dpkg-dev devscripts debhelper sbuild \
	mmdebstrap uidmap iproute2 zstd lintian
endgroup

VERSION=$(dpkg-parsechangelog -l packaging/pb16250-fingerprint/debian/changelog -SVersion)
echo "pb16250-fingerprint $VERSION for $DIST ($PRETTY_NAME)"

# The package scripts build as an ordinary user; sbuild runs unprivileged in
# user namespaces.
id builder > /dev/null 2>&1 || useradd -m builder
grep -q '^builder:' /etc/subuid ||
	usermod --add-subuids 100000-165535 --add-subgids 100000-165535 builder
chown -R builder: .

group "Unit tests"
as_builder python3 -m unittest discover -s tests -v
endgroup

group "Fetch the locked inputs and build with sbuild"
as_builder env JOBS="$(nproc)" bash scripts/build.sh build/release
endgroup

mkdir -p out/source
cp build/release/repo/*.deb out/
for f in build/release/*/*; do
	case $f in
	build/release/repo/*) ;;
	*:*) ;; # sbuild's timestamped log; the .build symlink is copied instead
	*.dsc | *.tar.* | *.changes | *.buildinfo | *.build) cp "$f" out/source/ ;;
	esac
done
ls -l out out/source

# release notes: the newest pb16250-fingerprint changelog entry, and where
# the Broadcom package (not attached to releases) comes from
{
	sed -n '3,/^ -- /p' packaging/pb16250-fingerprint/debian/changelog | sed '$d'
	cat <<'EOT'

`pb16250-fingerprint-broadcom` is not attached: it contains Broadcom's
proprietary driver payload, whose license has not been reviewed for
redistribution. Build it yourself with `bash scripts/build.sh NEW_DIR` (see
manual/building.md); the script downloads the vendor package from Dell's
archive, http://dell.archive.canonical.com/updates/pool/public/libf/libfprint-2-tod1-broadcom-cv3plus/,
and checks it against the SHA-256 in sources.lock.json.
EOT
} > out/release-notes.md
