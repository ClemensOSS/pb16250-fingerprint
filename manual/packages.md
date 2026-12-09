# Prebuilt fingerprint packages: Debian 13 amd64

## Tested hardware and status

Dell Pro 16 Plus PB16250, Broadcom `0a5c:5865` ControlVault 3 Plus.
The original trial enrolled a right index finger and verified a match on
2026-10-11. Packaged rebuilds must be checked after installation; successful
compilation alone does not establish hardware operation.

The vendor also advertises 5864, 5866 and 5867. They have not been tested here.
The 584x family requires a different driver.

## 1. Finish any enrollment and migrate the temporary trial

Close GNOME's fingerprint dialog. Do not stop fprintd while firmware is being
written. Check `journalctl -u fprintd -n 40 --no-pager` if an update is underway.

For the temporary `/opt/fingerprint-trial` setup from this project, run:

```sh
sudo systemctl stop fprintd
sudo rm -f /run/systemd/system/fprintd.service.d/90-broadcom-trial.conf
sudo systemctl daemon-reload
```

This removes only the temporary service override. The integration package
refuses installation if that override remains, since it would select the old
trial libraries instead of the packaged runtime. Existing fingerprints remain
in `/var/lib/fprint`; do not delete that directory or reset the reader.

After a successful package test, the old trial files may be deleted:

```sh
sudo rm -rf /opt/fingerprint-trial /run/fingerprint-trial
```

Old manually installed TOD libraries can remain unused during this test.
Do not delete files owned by Debian's libfprint package. The private runtime
explicitly selects its own library and plugin paths.

## 2. Install

From the project folder:

```sh
sudo apt install ./packages/runtime/*.deb
```

| Package | Purpose |
| --- | --- |
| `pb16250-fingerprint-runtime` | Source-built private libfprint and TOD library |
| `pb16250-fingerprint-broadcom` | Unmodified Broadcom plugin, firmware and vendor payload |
| `pb16250-fingerprint` | Dependencies, fprintd drop-in and firmware-check helper |

`packages/runtime/` is created by a local build (see
[building](building.md)). [GitHub releases](https://github.com/ClemensOSS/pb16250-fingerprint/releases)
carry the CI-built `pb16250-fingerprint-runtime` and `pb16250-fingerprint`,
but not `pb16250-fingerprint-broadcom`: it contains Broadcom's proprietary
driver payload, whose license has not been reviewed for redistribution. Build
that one yourself with `bash scripts/build.sh` (it downloads the vendor
package from Dell's archive and checks it against `sources.lock.json`), and
install all three from the same version.

The packages do not replace system libfprint or edit PAM configuration.
fprintd starts through D-Bus when requested. No service enable command is needed.
Use all three matching packages together. Ubuntu apt sources are unnecessary.

## 3. First initialization and firmware

Keep the laptop powered on, preferably connected to AC. The proprietary driver
can update the reader's firmware automatically on initialization. The update
persists across uninstalling these packages. Do not interrupt it or reboot while
it is flashing. A five-minute startup timeout accommodates the initial update.

```sh
fprintd-list "$USER"
```

In a second terminal, progress can be watched with:

```sh
journalctl -fu fprintd
```

After a confirmed successful firmware update, the vendor may report an initial
probe error. Restart once, then check detection again:

```sh
sudo systemctl restart fprintd
fprintd-list "$USER"
```

The private firmware directory is bound read-only at the path expected by the
vendor. Files left by old manual installations cannot select an older firmware.
On first start or a firmware package change, the helper clears only the vendor's
`/run/bcm_fw_status.txt` marker. The driver checks firmware versions again; this
is not a forced reflash. Later starts preserve that marker.

## 4. Enroll and verify

Run as your desktop user, without sudo. Close the GNOME enrollment dialog first
so it does not claim the reader at the same time.

```sh
fprintd-enroll -f right-index-finger
fprintd-verify -f right-index-finger
```

Lift your finger completely between touches, then touch at slightly different
angles. Continue until `enroll-completed`, then require `verify-match` from the
verification command. On the original trial the driver reported ten stages.
A GNOME attempt reached stage six and then errored; terminal enrollment and
verification subsequently succeeded. Detection by itself is not sufficient.
GNOME Settings can also enroll fingers, once the driver is working.

If you enrolled during the trial, first try verifying that existing finger.
No deletion or reenrollment should normally be required.

## 5. Login authentication

Only after verification works, enable Fingerprint authentication with:

```sh
sudo pam-auth-update
```

Keep Unix/password authentication enabled. On the original laptop fingerprint
PAM support was already enabled; no PAM edit was necessary. Test your desktop
lock screen. Fingerprint authentication does not replace your disk-encryption
passphrase and generally cannot supply a password to unlock GNOME Keyring.

The packages make the fprintd override persistent across reboot. After a reboot,
check `fprintd-verify` again. Also verify after suspend/resume before relying on it.

## 6. Troubleshooting

```sh
lsusb -d 0a5c:
systemctl cat fprintd
journalctl -u fprintd -b -n 100 --no-pager
```

- `failed to map segment`: the trial originally put libraries on `/run`, which
  is mounted `noexec`. Packaged libraries belong on `/usr/lib`, not `/run`.
- `No devices available`: inspect the probe error. Confirm the package drop-in
  selects `/usr/lib/pb16250-fingerprint` and no trial override remains.
- `SPDM connection failed`: secure initialization failed. In the trial, a stale
  firmware-check marker prevented updating from 6.3.40 to the matching 6.4.62.
  The packaged helper handles marker invalidation when the firmware changes.
  Do not repeatedly force flash, delete fingerprints, or reset the reader.
- `enroll-remove-and-retry`: fully lift your finger before touching again.
- `enroll-unknown-error`: retry once from the terminal and preserve the error
  status from the journal if it repeats. Do not call this a successful install.
- Reader busy: close other enrollment/verification applications.

The shipped setup has no debug logging. If needed, temporarily add
`Environment=G_MESSAGES_DEBUG=all` with `sudo systemctl edit --runtime fprintd`,
restart, and collect only the relevant error lines. Avoid sharing biometric
storage files. Remove your debug-only override after diagnosing the problem.

## 7. Updates and removal

Close applications using the reader before updates. Install the complete runtime
set together and let any firmware update finish. If switching between firmware
versions, inspect upstream compatibility rather than forcing a downgrade.

To return to Debian's standard driver stack:

```sh
sudo apt purge pb16250-fingerprint pb16250-fingerprint-broadcom pb16250-fingerprint-runtime
```

The package stops fprintd and removes its drop-in; the next D-Bus activation uses
Debian's library again. Fingerprints and device firmware are intentionally not
erased. To erase enrolled fingerprints, use `fprintd-delete "$USER"` while the
working Broadcom driver is still installed, before removal.
