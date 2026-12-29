# Version 0.26.12 trials

[Français](essais-v0.26.12.md) · [Changelog](../../CHANGELOG.md) · [v0.24 closure](cloture-v0.24.0.en.md) · [0.26.11 trials](essais-v0.26.11.en.md)

Check of v0.24 before its closure. Four defects found in the 0.26.11 code, fixed here.

## Tried on a PC

Théo's trials, 29 December 2026, one boot per PC. Each round: `logout`, remove the USB boot drive, put it back, sign in again with a FIDO2 key, then `ls`.

| PC | Removals | Sign-ins after a removal | Log |
|---|---|---|---|
| Dynabook | 7 | 7 | no error |
| MSI | 8 | 8 | no error |

Before the fix, no program would start after about five removals. Théo judged the trial conclusive. Windows still starts on the Dynabook.

Once the drive is back, type `logout` and sign in again. Otherwise `ls` answers with an I/O error: this is intended, as the old session can no longer read the files.

## Defects fixed

| Defect | Consequence | Permanent test |
|---|---|---|
| `protect` cut short, or refused for lack of space, left permissions on a file number not yet given out | the next file created, even by another account, inherited them and became unreadable | `volume/chiffrement.rs`, 59 cut points |
| Full volume: the access date could no longer be written | `ls` and `cat` failed, and nothing said what to remove | NovaFS, `p9_temps.rs`; `pannes_pc.py plein` |
| `protect` stopped for lack of space on a full volume | the next session no longer opened | `volume/chiffrement.rs`, every level close to full |
| Key removed about five times without restarting | no program would start: “limit reached” until a restart | `tmp_prive_stockage.rs`, 40 removals; `pannes_pc.py retrait`, six removals |

## Failures provoked under QEMU

x86_64, complete key image, `novaOS/tests/pannes_pc.py`.

| Failure | Result |
|---|---|
| Volume filled until refusal: `mkdir`, `cp` and `vi` | refused with “no space left”, nothing damaged |
| Full volume: read, list, sign in again, remove, then write again | passed |
| Key removed during a series of copies, three times | finished copies are whole, earlier files are there |
| Key removed during `protect`, twice | session closed or to be closed, folder intact |
| Key removed during a scheduled job | the job runs again once the key is back |
| One account's job longer than ten minutes while another's waits | the first is stopped and logged `STOPPED`, the second runs |

## Tests replayed under QEMU

| Part | Code | Result |
|---|---|---|
| Boot, storage, IPC, processes, ELF, block service, `nsh` and its scripts, `vi`, commands, files, names, with 512-byte sectors | 0.26.11 with the first three fixes | passed, except idle memory below |
| Commands, names, dates and `vi` up to 4 MiB, with 4,096-byte sectors | same and 0.26.12 | passed |
| Accounts, files, encryption, jobs, security keys, codes, PIV cards, sign-in screen, USB ports, locking after 15 minutes | 0.26.12 | 23 of 23 |
| NovaFS, on the build computer | 0.26.12 | 197 tests passed |

Ten benches still expected the behaviour of an earlier version. They are fixed, with no check removed. The `securite_pc.py accueil` bench sometimes put the key back too early: it now waits.

## Limits observed

- **Completely full key, first sign-in of a new account.** NovaOS cannot create its folder. It opens an in-memory session and reports unreadable files, when only space is missing. Accounts that already have a folder can sign in.
- **Idle memory.** The `ipc.py test` bench finds 2,576 frames kept, 10 MiB, for 2,048 planned. The threshold is unchanged: whether to reduce or raise is still to be decided.
- **`vi` and large files.** Past a certain size, `G` lands on an empty line after the last one. The saved file is correct.
- **An `nsh` script stops after 1,024 steps.** An endless loop of short commands therefore ends by itself.

## Not tried

- on a PC: the full volume, an interrupted `protect`, and the drive removed during a write or a job;
- the `ram-test` bench at 64 and 128 MiB: the firmware used here does not start with so little memory;
- two NovaFS tests and the P7 scenario of `fichiers.py`, which need macOS;
- `RANDOM_DELAY` and `6~15` under QEMU, checked in the comparison with cronie;
- ARM, without accounts or files on the key.
