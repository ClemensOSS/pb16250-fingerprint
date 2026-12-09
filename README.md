# pb16250-fingerprint

[![build](https://github.com/ClemensOSS/pb16250-fingerprint/actions/workflows/build.yml/badge.svg)](https://github.com/ClemensOSS/pb16250-fingerprint/actions/workflows/build.yml)

Debian packages for the fingerprint reader of the **Dell Pro 16 Plus PB16250**:
Broadcom ControlVault 3 Plus, USB `0a5c:5865`.

Debian's libfprint cannot load Broadcom's proprietary driver: that needs
libfprint's TOD (Touch OEM Drivers) variant, which only Ubuntu ships. This
project combines:

- Ubuntu's libfprint 1.94.7+tod1 source with Ubuntu's patch series, rebuilt
  for Debian 13 and installed privately under `/usr/lib/pb16250-fingerprint`,
  so Debian's own libfprint stays in place for everything else;
- Broadcom's driver and reader firmware, unmodified, from Dell's Ubuntu
  archive;
- a small integration package: a fprintd drop-in that selects the private
  libraries and driver, and a helper that lets the driver re-check the
  firmware after a driver update.

| Package | Contents |
|---|---|
| `pb16250-fingerprint-runtime` | private TOD libfprint |
| `pb16250-fingerprint-broadcom` | Broadcom driver, firmware and license, unmodified |
| `pb16250-fingerprint` | fprintd drop-in, firmware-check helper, dependencies |

No kernel module, DKMS or Secure Boot key is involved, and PAM is left alone
until you enable fingerprint login.

## Supported systems

| System | Status |
|---|---|
| Debian 13 (trixie) amd64 | maintained, built in CI |
| Debian testing / unstable | not built: the packages pin trixie's fprintd |
| other distributions | not packaged; Ubuntu ships the TOD libfprint and Broadcom driver itself |

Works with Debian's stock and backports kernels alike. CI builds on every
push and once a week, so a trixie update that breaks the build shows up even
without a new commit.

## Install

Short version; the [install guide](manual/packages.md) covers firmware
updates, enrollment, login and troubleshooting.

1. Download `pb16250-fingerprint-runtime` and `pb16250-fingerprint` from the
   [releases](https://github.com/ClemensOSS/pb16250-fingerprint/releases).
2. Build `pb16250-fingerprint-broadcom` yourself. It is not attached to
   releases: Broadcom's license has not been reviewed for redistribution.
   This builds all three packages (see [building](manual/building.md) for the
   one-time sbuild setup):

   ```sh
   sudo apt install sbuild mmdebstrap uidmap debhelper devscripts dpkg-dev python3 curl
   git clone https://github.com/ClemensOSS/pb16250-fingerprint.git
   cd pb16250-fingerprint
   bash scripts/build.sh build/release   # packages in build/release/repo/
   ```

   The script downloads the vendor package from Dell's archive,
   `http://dell.archive.canonical.com/updates/pool/public/libf/libfprint-2-tod1-broadcom-cv3plus/`,
   and checks it against the SHA-256 in `sources.lock.json`.
3. Install the three packages together and enroll a finger:

   ```sh
   sudo apt install ./pb16250-fingerprint*.deb
   fprintd-enroll -f right-index-finger
   fprintd-verify -f right-index-finger
   ```

   If an earlier manual fingerprint setup was running, reboot first. The
   first start may update the reader's firmware; let it finish.
4. Enable fingerprint login with `sudo pam-auth-update`.

Remove with
`sudo apt purge pb16250-fingerprint pb16250-fingerprint-broadcom pb16250-fingerprint-runtime`.

## Status

Tested on a PB16250 (see [VALIDATION.md](VALIDATION.md)): enrollment and
verification worked with the same libfprint, driver and firmware in a manual
setup. The packages build and pass their checks; enrollment with the
installed packages, reboot, suspend/resume and removal still need testing.

## Patches and upstream status

There are no local patches. The runtime is Ubuntu's libfprint source with
Ubuntu's own patch series (`packaging/pb16250-libfprint-tod/debian/patches/`,
copied from Ubuntu 24.04's 1.94.7+tod1-0ubuntu5~24.04.9); the Broadcom
payload is unchanged.

## Development

### Layout

| Path | What |
|---|---|
| `sources.lock.json` | the four downloads (Ubuntu libfprint source, Broadcom package) with SHA-256 |
| `packaging/<source>/debian/` | packaging of the three source packages |
| `config/` | fprintd drop-in |
| `scripts/` | `fetch.py`, `export-sources.py`, `build.sh`, package checks; see [building](manual/building.md) |
| `tests/` | unit tests: `python3 -m unittest discover -s tests -v` |
| `ci/`, `.github/workflows/` | CI: build targets (`ci/targets.json`) and the build script |
| `downloads/`, `build/`, `packages/` | generated, ignored by Git |

### Updating

To move to a newer Ubuntu libfprint or Broadcom driver, update the file name,
URL and SHA-256 in `sources.lock.json`, the matching version in
`scripts/export-sources.py` and the package's `debian/changelog`, then build
and test on the hardware. Don't refresh the pins without that test.

### CI and releases

`.github/workflows/build.yml` runs `ci/build.sh` in a Debian container for
each target in `ci/targets.json`, on every push and pull request, and
weekly:

| Target | Container | Kernel headers |
|---|---|---|
| Debian stable | `debian:trixie` | none (no kernel modules) |

Each build:

1. Runs the unit tests.
2. Runs `bash scripts/build.sh` as an ordinary user: downloads and checks the
   locked inputs, builds the three source packages with sbuild in clean
   trixie chroots (with lintian), and checks the package contents.

All three packages are kept as a workflow artifact, private to the
repository.

To release, add a `pb16250-fingerprint` changelog entry
(`packaging/pb16250-fingerprint/debian/changelog`), commit, then tag and push:

```sh
git tag -a v<version> -m "pb16250-fingerprint <version>" && git push origin v<version>
```

CI then creates the GitHub release from that changelog entry and attaches
`pb16250-fingerprint` and `pb16250-fingerprint-runtime`, not the Broadcom
package; the release notes say where that one comes from. The tag must match
the `pb16250-fingerprint` version.

To run the CI build locally, use a fresh clone (the container works on it as
root); sbuild needs a privileged container:

```sh
git clone https://github.com/ClemensOSS/pb16250-fingerprint.git /tmp/pb16250-fingerprint-ci
cd /tmp/pb16250-fingerprint-ci
docker run --rm -t --privileged -v "$PWD":/src -w /src \
    -e DIST=trixie debian:trixie sh ci/build.sh
```

## Licenses

The scripts and integration packaging are GPL-2.0-or-later (`LICENSE`); the
Debian packaging inside the Broadcom vendor package keeps its GPL-3 terms.
libfprint keeps its upstream licenses and Broadcom's payload its proprietary
license: this repository's license grants no rights over the vendor code.

## Contributing

Contributions are welcome: fixes, packaging for other distributions, and
support for other laptops with Broadcom ControlVault 3 Plus readers. I only
actively maintain the Debian packages for Debian 13, so packaging for other
systems needs someone to keep it working.

## AI usage

Everything authored in this repository (scripts, packaging, CI and
documentation) was made with an AI coding assistant (Claude, by Anthropic,
in Claude Code), directed by the maintainer, who tests it on a PB16250.
Third-party sources (Ubuntu's libfprint and its patches, Broadcom's payload)
are not AI-written. The model used for the initial import is not recorded;
later commits name the model in their `Co-Authored-By:` trailer.

## Known gaps

- Enrollment and verification are tested only in the manual setup, not yet
  with the installed packages (see Status).
- Only the `0a5c:5865` reader is tested; the driver also lists 5864, 5866
  and 5867.
- The Broadcom package can't be downloaded from releases until its license
  has been reviewed.
- The vendor download is plain HTTP; the SHA-256 in `sources.lock.json`
  makes it reproducible but does not authenticate Broadcom as the source.
