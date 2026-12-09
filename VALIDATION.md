# Validation, 2026-10-11

## Hardware baseline (temporary trial)

- Dell Pro 16 Plus PB16250, USB `0a5c:5865`.
- Debian fprintd 1.94.5-2; Ubuntu TOD runtime 1.94.7+tod1-0ubuntu5~24.04.9.
- Broadcom driver 6.4.372; matched firmware 6.4.62.0.
- Journal: `enroll-completed` at 19:09:57 Europe/Brussels.
- Journal: `verify-match` at 19:10:07 Europe/Brussels.
- The trial remains active until the user follows the migration instructions.

## Rebuilt packages

- Private runtime: source-built with official Debian trixie sbuild.
- Upstream tests: 39 passed, 25 skipped, zero failures. Introspection and hardware
  tests unavailable in this configuration are not counted as passes.
- Debian's installed fprintd resolves all symbols using the rebuilt runtime
  (`ldd -r`, no hardware opened).
- Integration helper test: firmware changes invalidate the vendor check marker;
  unchanged firmware preserves it.
- Vendor payload: every original file byte is preserved at the private prefix.
- No packaged PAM edits or replacement of system libfprint.
- apt simulation: three new packages, zero upgrades and zero removals.

Hardware enrollment/verification with the rebuilt packages, persistence after
reboot, suspend/resume and installed-package removal remain to be tested.
See per-source sbuild logs under `build/release-2/` for build and Lintian results.
