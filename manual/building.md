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
| `export-sources.py NEW_DIR` | Validates checksums and Ubuntu DSC hashes, exports three source packages; refuses existing output |
| `build.sh NEW_DIR` | Fetches, exports, creates/reuses the dedicated chroot, builds three sources in order using sbuild; checks payloads and exposes results |
| `check-packages.py REPO` | Extracts into a temporary folder and checks private paths, unchanged vendor payload bytes and absence of PAM/system-library replacement |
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
2. `pb16250-broadcom-cv3plus`: the complete original vendor `.deb` is the upstream
   artifact inside the source archive. Its entire data payload is extracted under
   a private prefix without modifying binaries, firmware or license text. Ubuntu
   maintainer scripts are not executed; system integration belongs to source 3.
3. `pb16250-fingerprint`: local native source containing service integration,
   tests and manuals. Dependencies pin the tested private runtime/vendor versions.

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

Review the Broadcom license shipped with the complete vendor artifact before
redistributing it. The private payload keeps the supplied files and license
intact. Public redistribution has not been performed by this project.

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
