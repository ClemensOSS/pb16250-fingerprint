# Dell PB16250 fingerprint support on Debian 13

Broadcom ControlVault 3 Plus (`0a5c:5865`) on the Dell Pro 16 Plus PB16250.

The original isolated trial completed enrollment and returned `verify-match`
on 2026-10-11 with Debian fprintd 1.94.5-2, Ubuntu libfprint
1.94.7+tod1-0ubuntu5~24.04.9, and Broadcom 6.4.372 / firmware 6.4.62.0.
The source-built packages still need the same hardware acceptance test after installation.

- [Install and use prebuilt packages](manual/packages.md)
- [Build scripts and packaging details](manual/building.md)
- [Validation and remaining hardware checks](VALIDATION.md)
- `packages/runtime/`: installable binaries (relative links into `build/`).
- `sources.lock.json`: exact upstream downloads and SHA-256 checksums.

Three source packages produce three runtime packages. The private TOD libraries
and vendor payload live under `/usr/lib/pb16250-fingerprint`; Debian's ordinary
libfprint remains installed. A fprintd service drop-in selects the private stack.
No Ubuntu apt repository, kernel module, DKMS, or MOK enrollment is needed.

This is a local packaging project, not an official Debian package set.
Local scripts/configuration are GPL-2.0-or-later; the vendor Debian packaging
retains GPL-3 terms. libfprint retains its upstream
licenses and the Broadcom payload retains its proprietary license. Do not treat
this repository's license as granting rights over the vendor code.
