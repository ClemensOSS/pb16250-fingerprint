# Build and script manual

## Requirements

Build on Debian 13 amd64 as your ordinary user, with sbuild's unshare backend:

```sh
sudo apt install sbuild mmdebstrap uidmap debhelper devscripts dpkg-dev python3 curl
```

The user must have subordinate UID/GID mappings suitable for unshare. Build
against official Debian trixie. The script creates a dedicated buildd image
from `https://deb.debian.org/debian`; it never uses the default sbuild image or
company repositories. Preserve the log of the initial image creation.

```sh
bash scripts/build.sh build/release-1
```

Choose a new output directory each time. `SBUILD_CHROOT=/absolute/path/to/trixie-amd64.tar.zst`
can reuse a known official-trixie image; `JOBS=8` changes parallel compilation.
The initial local build reused the official-trixie image from the camera project.

## Scripts and side effects

| Script | What it does |
| --- | --- |
| `fetch.py` | Downloads locked inputs to `downloads/`, verifies every SHA-256; never installs |
| `export-sources.py NEW_DIR` | Validates checksums and Ubuntu DSC hashes, exports the two source packages; refuses existing output |
| `build.sh NEW_DIR` | Fetches, exports, creates/reuses the dedicated chroot, builds both sources in order using sbuild; checks payloads and exposes results |
| `check-packages.py REPO` | Extracts into a temporary folder and checks private paths, that no package contains Broadcom files, that the installer unpacks the pinned driver byte for byte, and absence of PAM/system-library replacement |
| `get-broadcom` | Installed as `pb16250-fingerprint-get-broadcom`: downloads the pinned Broadcom `.deb` (or takes `--deb FILE`), checks its SHA-256 and unpacks it into `/usr/lib/pb16250-fingerprint/vendor`; `--remove` deletes it |
| `publish-local.py REPO` | Creates relative `.deb` links and SHA256SUMS under `packages/runtime` and `packages/debug`; does not publish online |
| `prepare-fprintd` | Installed service helper: when firmware version changes, clears the transient Broadcom check marker and records the new version; never touches fingerprints |

Run `python3 -m unittest discover -s tests -v` to check firmware-marker behavior.
The integration source runs this during sbuild. The runtime source also runs
upstream's enabled tests through Meson. Tests without hardware do not substitute
for enrollment and verification after installation.

## Source boundaries

1. `pb16250-libfprint-tod`: Ubuntu's 1.94.7+tod1 source archive plus the exact
   24.04.9 quilt patch series, rebuilt with trixie libraries. Only runtime shared
   libraries are installed, under a private directory. Headers, GIR files and
   global udev/hwdb rules are intentionally omitted. No global shlibs or ldconfig
   registration can cause unrelated applications to select this runtime.
2. `pb16250-fingerprint`: local native source containing service integration,
   the Broadcom installer, tests and manuals. It builds `pb16250-fingerprint`
   and `pb16250-fingerprint-broadcom-installer`. The installer carries only the
   Broadcom pin from `sources.lock.json`; on the target it downloads the
   original vendor `.deb` and extracts its data payload under a private prefix
   without modifying binaries, firmware or license text. Ubuntu maintainer
   scripts are not executed. Dependencies pin the tested private runtime.

`packaging/<source>/debian` contains the maintained packaging. `downloads/`,
`build/` and `packages/` are disposable generated outputs and ignored by git.
No GitHub publication or repository naming choice is required to build locally.

## Sources and provenance

Inputs and hashes are recorded in `sources.lock.json`. libfprint sources are
retrieved over HTTPS from Ubuntu's archive and checked against its DSC hashes.
The vendor archive's working endpoint is HTTP; the lock file provides repeatable
input checking, not independently authenticated vendor signatures. The original
trial used the same vendor bytes. Do not silently refresh version pins.

Primary source locations:

- https://archive.ubuntu.com/ubuntu/pool/main/libf/libfprint/
- http://dell.archive.canonical.com/updates/pool/public/libf/libfprint-2-tod1-broadcom-cv3plus/
- https://salsa.debian.org/ubuntu-dev-team/libfprint/-/tree/noble

The Broadcom driver is never redistributed by this project: no source or
binary package contains it, and each machine downloads it from Dell's
archive. The unpacked payload keeps the supplied files and license intact.

## Outputs and verification

`build/RELEASE/repo/` collects successful binaries. Per-source directories keep
DSC/orig/debian archives, buildinfo, changes and sbuild logs. `packages/` provides
relative links; copy with `cp -aL packages DESTINATION` to dereference them.
SHA256SUMS are integrity checks, not a signed apt repository.

Record hardware acceptance separately: enrollment, match verification, reboot,
suspend/resume and removal/rollback. Do not mark these passed based on a build.

## CI and releases

CI runs this build for every push; see
[CI and releases](../README.md#ci-and-releases) in the README.
