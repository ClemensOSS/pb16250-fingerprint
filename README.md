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
  archive. They are proprietary and not redistributed here: an installer
  package downloads them during installation;
- a small integration package: a fprintd drop-in that selects the private
  libraries and driver, and a helper that lets the driver re-check the
  firmware after a driver update.

| Package | Contents |
|---|---|
| `pb16250-fingerprint-runtime` | private TOD libfprint |
| `pb16250-fingerprint-broadcom-installer` | downloads Broadcom's driver and firmware from Dell's archive during installation, checks the pinned SHA-256 and unpacks them unmodified into `/usr/lib/pb16250-fingerprint/vendor` |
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

Add the [ClemensOSS Trixie repository](https://clemensoss.github.io/apt/)
with `main` and `contrib`. If your existing source lists only `main`, update
it using the same guide. Both stock and backports kernels work.

```sh
sudo apt install pb16250-fingerprint
```

The installer downloads the proprietary driver and firmware from Dell and
verifies the pinned SHA-256 checksum. If you previously configured the
reader manually, reboot before enrollment. The first use may update the
reader firmware. Let it finish.

Run these commands as the desktop user who will use the reader.

```sh
fprintd-enroll -f right-index-finger
fprintd-verify -f right-index-finger
```

After successful verification, optionally enable fingerprint login with
`sudo pam-auth-update`. See the [install guide](manual/packages.md) for
troubleshooting and the [build guide](manual/building.md) for local packages.

Without network access during installation, the driver is missing until you
run `sudo pb16250-fingerprint-get-broadcom` (or, with a copy of Dell's
`.deb` from elsewhere, `sudo pb16250-fingerprint-get-broadcom --deb FILE`).

APT upgrades the three packages together. To remove them, run

```sh
sudo apt purge pb16250-fingerprint pb16250-fingerprint-broadcom-installer pb16250-fingerprint-runtime
```

## Status

The packages are installed and working on the maintainer's PB16250; see
[VALIDATION.md](VALIDATION.md) for the checks.

## Patches and upstream status

There are no local patches. The runtime is Ubuntu's libfprint source with
Ubuntu's own patch series (`packaging/pb16250-libfprint-tod/debian/patches/`,
copied from Ubuntu 24.04's 1.94.7+tod1-0ubuntu5~24.04.9); the Broadcom
driver is unchanged.

## Development

### Layout

| Path | What |
|---|---|
| `sources.lock.json` | the downloads (Ubuntu libfprint source, Broadcom package) with SHA-256; the installer uses the Broadcom pin |
| `packaging/<source>/debian/` | packaging of the two source packages |
| `config/` | fprintd drop-in |
| `scripts/` | `fetch.py`, `export-sources.py`, `build.sh`, package checks, the installer's `get-broadcom`; see [building](manual/building.md) |
| `tests/` | unit tests: `python3 -m unittest discover -s tests -v` |
| `ci/`, `.github/workflows/` | CI: build targets (`ci/targets.json`) and the build script |
| `downloads/`, `build/`, `packages/` | generated, ignored by Git |

### Updating

To move to a newer Ubuntu libfprint or Broadcom driver, update the file name,
URL and SHA-256 in `sources.lock.json` (for libfprint also its version in
`scripts/export-sources.py` and its `debian/changelog`), add a
`pb16250-fingerprint` changelog entry, then build and test on the hardware.
Don't refresh the pins without that test.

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
   locked inputs, builds the two source packages with sbuild in clean
   trixie chroots (with lintian), and checks the package contents: no
   Broadcom file in any package, and the installer unpacks the pinned
   driver byte for byte.

The packages are kept as a workflow artifact.

To release, add a `pb16250-fingerprint` changelog entry
(`packaging/pb16250-fingerprint/debian/changelog`), commit, then tag and push:

```sh
git tag -a v<version> -m "pb16250-fingerprint <version>" && git push origin v<version>
```

CI then creates the GitHub release from that changelog entry and attaches
the three packages (not the `-dbgsym` one). The tag must match the
`pb16250-fingerprint` version.

Future tagged builds also attach `apt.tar` for the
[APT archive](https://github.com/ClemensOSS/apt#publish-another-package).
It preserves Debian filenames, source packages, binary packages and SHA-256
checksums. Debug symbols and build logs stay in CI.

To run the CI build locally, use a fresh clone (the container works on it as
root); sbuild needs a privileged container:

```sh
git clone https://github.com/ClemensOSS/pb16250-fingerprint.git /tmp/pb16250-fingerprint-ci
cd /tmp/pb16250-fingerprint-ci
docker run --rm -t --privileged -v "$PWD":/src -w /src \
    -e DIST=trixie debian:trixie sh ci/build.sh
```

## Licenses

The scripts and packaging are GPL-2.0-or-later (`LICENSE`); libfprint
keeps its upstream licenses. Broadcom's driver is proprietary and is not part
of this repository or its packages; the installer downloads it from Dell's
archive, with its license (installed under
`/usr/lib/pb16250-fingerprint/vendor/usr/share/doc/`).

## Contributing

Contributions are welcome: fixes, packaging for other distributions, and
support for other laptops with Broadcom ControlVault 3 Plus readers. I only
actively maintain the Debian packages for Debian 13, so packaging for other
systems needs someone to keep it working.

## AI usage

Everything authored in this repository (scripts, packaging, CI and
documentation) was made with an AI coding assistant (Claude, by Anthropic,
in Claude Code), directed by the maintainer, who tests it on a PB16250.
Third-party sources (Ubuntu's libfprint and its patches, Broadcom's driver)
are not AI-written. The model used for the initial import is not recorded;
later commits name the model in their `Co-Authored-By:` trailer.

## Known gaps

- Only the `0a5c:5865` reader is tested; the driver also lists 5864, 5866
  and 5867.
- Installation needs network access for the Broadcom driver, unless it is
  given as a file (see Install).
- The vendor download is plain HTTP; the SHA-256 in `sources.lock.json`
  makes it reproducible but does not authenticate Broadcom as the source.
