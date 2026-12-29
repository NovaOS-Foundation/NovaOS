# NovaOS v0.24 — Closure file

[Français](cloture-v0.24.0.md) · [Changelog](../../CHANGELOG.md) · [0.26.12 tests](essais-v0.26.12.en.md) · [Pre-stable milestone](reconciliation-v0300/jalon-prestable.en.md)

**v0.24 closed on 29 December 2026, with Théo's agreement.**

v0.24 covers accounts, each user's files, their encryption and scheduled jobs. It shipped after 0.26.0, in versions 0.26.5 to 0.26.10. This file states what is done, what was tested and what is deferred.

## What shipped

| Phase | Contents | Version | Tested on a PC | Details (French) |
|---|---|---|---|---|
| 0.24.0 | NovaAuth: registry, revocation, two-guardian recovery | in `main` since 21 November 2026 | none: QEMU laboratory | [Qualification](novaauth-qualification-globale-v0.24.0.md) |
| 0.24.0 | Accounts, groups, passwords, locking, security log | 0.26.5 | Dynabook | [Accounts](comptes-v0.26.5.md) |
| 0.24.1 | Separate files, permissions and groups | 0.26.6 | Dynabook, MSI | [Files](fichiers-v0.26.6.md) |
| 0.24.2 | Encrypted home, extra-protected data, recovery code | 0.26.7 | Dynabook, MSI | [Encryption](chiffrement-v0.26.7.md) |
| 0.24.3 | `crontab` and `cron` for each account | 0.26.8 | MSI, Dynabook | [Jobs](taches-v0.26.8.md) |
| Requested additions | FIDO2 key, 6-digit codes, PIV smart card | 0.26.9 | Dynabook, MSI | [Sign-in](connexion-v0.26.9.md) |
| Requested additions | Sign-in screen, blocked USB ports, automatic locking | 0.26.10 | Dynabook; partly on the MSI, with 0.26.11 | [Security](securite-v0.26.10.md) |

## Checks before closure

The general tests were replayed under QEMU on the 0.26.11 code, then failures were provoked: nearly full volume, key removed during a write, `protect` or a job, endless job. **Four defects were found and fixed in 0.26.12**, each with a permanent test. [Results and tests not run](essais-v0.26.12.en.md)

Accounts, files, encryption, jobs and stronger sign-in pass their 23 tests under QEMU on 0.26.12. On the Dynabook and the MSI, the USB boot drive was removed seven and eight times within one boot, without blocking.

## Deferred, with its place on the roadmap

| Topic | Today | Planned |
|---|---|---|
| Backup and restore of accounts and files | none: a lost key takes everything | before 0.27 |
| Accounts kept from one version to the next | writing an image erases accounts and files | before 0.27 |
| Several sessions at once | one signed-in account | 0.27.1, with SSH |
| Key custody by NovaKeyStore | documents only | 0.27.1 |
| ACLs, execute permission | read and write, per account and group | 0.29.0 |
| Accounts, encryption and jobs on ARM | x86_64 PCs only | before 0.32 |
| Memory reserve on ARM | 2,349 frames kept for 2,048 allowed | before 0.32 |
| Per-account quota | one account can fill everyone's space | before 0.32 |
| Old copy of the key put back | not detected | with SSD encryption |
| Remote NovaAuth authority | QEMU laboratory, not needed by a single PC | no version set |
| Parallel jobs, `>` redirection | one job at a time | no version set |

## NovaAuth reservations

- The laboratory authority, guardians and signer are not fit for real use. A PC does not use them.
- Rebuilding in another context does not give the same files. Only the comparison of two paired builds is identical.
- NovaAuth R2 remains suspended, and its evidence is kept.

This file replaces the 17 December 2026 proposal, limited to NovaAuth and left in the `codex/cloture-v0240` branch.
