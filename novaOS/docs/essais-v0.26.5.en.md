# Version 0.26.5 trials

[Français](essais-v0.26.5.md) · [Changelog](../../CHANGELOG.md) · [PC accounts, in French](comptes-v0.26.5.md) · [0.26.4 trials](essais-v0.26.4.en.md)

As of 27 December 2026. **This version has not been tried on a PC yet.**

## Tried under QEMU

x86_64, full key image, screen read back sign by sign. Both boots use the same copy of the key.

| Part | Result |
|---|---|
| First account on a new key: too short, entries that differ, then created as administrator | passed |
| Second account, group, member, `id`, `users`, password change | passed |
| Deleting the last administrator | refused |
| Reboot: old password refused, new one accepted, full security log | passed |
| Lock with Ctrl+L and `lock`: hidden screen, wrong password refused, Ctrl+O and Ctrl+L without effect | passed |
| Key removed while locked: unlocking works, changes refused, then key plugged back and session kept | passed |
| Account suspended, then restored | passed |
| Ordinary account: creation, log and another account's details refused | passed |
| Three errors in a row, then a forced wait even with the right password | passed |
| Boot log written to the same key | passed |
| Passwords absent from the serial port and the key | passed |
| Full session on the PC screen, `vi` and memory over five sessions | passed |
| Boot, storage, processes and memory protections (`demarrage.py`) | passed |
| `nsh` commands and scripts on the serial port (`cli.py`, 512-byte sectors, and `nsh_scripts.py`) | passed |
| Screen without 1920 × 1080: `nsh` opens in 1280 × 800 | passed |

`novaOS/tests/comptes_pc.py` and `novaOS/tests/session_pc.py` replay these trials, except the last one.

On the build computer: 19 trials of the accounts library, including a power cut at each step of a write, every byte damaged and the Argon2id reference value.

## Not tried

- this version on a real PC, including writing to a real key and screen speed in 1920 × 1080;
- typing a password on a USB keyboard;
- a key removed during a write: covered on the build computer only;
- the other serial port benches, not replayed for this version;
- ARM, only compiled and without accounts.
