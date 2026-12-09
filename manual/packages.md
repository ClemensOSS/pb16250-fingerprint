# Install the fingerprint packages: Debian 13 amd64

For the Dell Pro 16 Plus PB16250 with the Broadcom ControlVault 3 Plus reader
(USB `0a5c:5865`). The vendor also lists 5864, 5866 and 5867; they have not
been tested. The 584x family needs a different driver.

## 1. Install

You need all three packages, from the same version:

| Package | Purpose | Where from |
| --- | --- | --- |
| `pb16250-fingerprint-runtime` | Source-built private libfprint with TOD support | [releases](https://github.com/ClemensOSS/pb16250-fingerprint/releases) |
| `pb16250-fingerprint` | Dependencies, fprintd drop-in and firmware-check helper | [releases](https://github.com/ClemensOSS/pb16250-fingerprint/releases) |
| `pb16250-fingerprint-broadcom` | Unmodified Broadcom plugin, firmware and vendor payload | build it yourself, see below |

The Broadcom package is not attached to releases: it contains Broadcom's
proprietary driver, whose license has not been reviewed for redistribution.
`bash scripts/build.sh` builds all three (see [building](building.md)); it
downloads the vendor package from Dell's archive and checks it against
`sources.lock.json`. Put the three `.deb` files in one folder and install
them together:

```sh
sudo apt install ./pb16250-fingerprint*.deb
```

The packages do not replace Debian's libfprint or change PAM. fprintd starts
on demand; nothing needs enabling. If an earlier manual fingerprint setup was
running, reboot once so fprintd starts cleanly with the packaged drivers.

## 2. First start and firmware

Keep the laptop on, preferably on AC. On its first start the Broadcom driver
may update the reader's firmware; don't interrupt that or reboot meanwhile.
The update stays on the reader even if you uninstall the packages.

```sh
fprintd-list "$USER"
```

To watch progress, run `journalctl -fu fprintd` in a second terminal. After a
firmware update the driver may report a probe error once; then run
`sudo systemctl restart fprintd` and `fprintd-list "$USER"` again.

## 3. Enroll and verify

As your desktop user, without sudo, with GNOME's fingerprint dialog closed:

```sh
fprintd-enroll -f right-index-finger
fprintd-verify -f right-index-finger
```

Lift your finger completely between touches and vary the angle slightly.
Enrollment ends with `enroll-completed` (about ten touches); verification must
report `verify-match`. After that, GNOME Settings can enroll fingers too.

## 4. Login authentication

Once verification works, enable fingerprint login with:

```sh
sudo pam-auth-update
```

Keep password authentication enabled. A fingerprint does not unlock disk
encryption and generally cannot unlock GNOME Keyring. Check `fprintd-verify`
again after a reboot and after suspend/resume before relying on it.

## 5. Troubleshooting

```sh
lsusb -d 0a5c:
systemctl cat fprintd
journalctl -u fprintd -b -n 100 --no-pager
```

- `No devices available`: check the probe error in the journal and that
  `systemctl cat fprintd` shows the drop-in selecting
  `/usr/lib/pb16250-fingerprint`. Reboot if fprintd was started by an older
  manual setup.
- `failed to map segment`: the libraries are on a `noexec` mount such as
  `/run`; the packaged ones are in `/usr/lib`.
- `SPDM connection failed`: secure initialization failed, typically after a
  stale firmware check. The packaged helper resets that check when the
  firmware changes. Don't force a flash, delete fingerprints or reset the
  reader repeatedly.
- `enroll-remove-and-retry`: lift your finger fully before touching again.
- `enroll-unknown-error`: retry once in the terminal; if it repeats, keep the
  error from the journal.
- Reader busy: close other enrollment or verification applications.

For debug output, temporarily add `Environment=G_MESSAGES_DEBUG=all` with
`sudo systemctl edit --runtime fprintd`, restart fprintd, and remove it
afterwards. Don't share the biometric storage files.

## 6. Updates and removal

Close applications using the reader, install all three new packages
together, and let a firmware update finish.

To return to Debian's standard stack:

```sh
sudo apt purge pb16250-fingerprint pb16250-fingerprint-broadcom pb16250-fingerprint-runtime
```

This stops fprintd and removes its drop-in. Fingerprints and the reader
firmware are not erased; to erase your fingerprints, run
`fprintd-delete "$USER"` before removing the packages.
