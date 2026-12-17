# NovaOS v0.24.0 — NovaAuth closure under QEMU

[Français](cloture-v0.24.0.md)

**File proposed to the owner and project management on 17 December 2026.** NovaAuth v0.24.0 was qualified under QEMU on 21 November 2026 and integrated into `main` the same day. No closure file or tag followed, because priority moved to the v0.25.0 network foundation on 30 November. This file proposes to close v0.24.0 on that scope, explicitly keeping the reservations below. Publishing the annotated `v0.24.0` tag remains subject to approval of its exact references.

## Proposed references

| Object | Revision |
|---|---|
| Integration commit in `main` | `5c7f1bfa313a3859ccc0830660438e76d598acb1`, tree `fbcd1cd99f5861f35d1b261b08912729797032b3` |
| Parents | `a3efdbb70d652f2687e7bbf31e27872fbe05c3a1` (`main` before integration) and `6469b03a403b06fbe0db35e6256d8a21d46766b7` (qualification report) |
| Qualified candidate | `aa489ca4eb61dfa05749c36191389559419c0934`, tree `557b8f2d748b15a96d51d87c2417d4adb03b1f2f`, ancestor of the integration commit |

The NovaAuth sources were later extracted into the NovaOS-Foundation/NovaAuth repository (batches 08A to 08C). That migration belongs to v0.25.0 and does not change the scope qualified here.

## Qualified scope

| Area | Retained result | Evidence (French) |
|---|---|---|
| Identity registry and initial enrolment | The registry publishes accounts, groups and credential references. 23 scenarios passed on each of the four QEMU profiles. | [Phase 2](novaauth-v0.24.0-phase2.md) |
| Possession factor and sessions | Two accounts authenticated in real NovaOS processes. | [Phase 3](novaauth-v0.24.0-phase3.md) · [File](novaauth-dossier-v0.24.0-phase3.md) |
| Revocation, concurrency and uncertain operations | 32 of 32 two-VM scenarios, 24 of them run on 21 November on AArch64 and x86_64, P9 with 512 and 4,096-byte sectors. Revoked ticket refused without relying on expiry, single concurrent consumption, lost replies reconciled, unreachable authority refused. | [Global qualification](novaauth-qualification-globale-v0.24.0.md) |
| Anti-rollback, VFS and 2-of-2 recovery | The guest VFS refuses the old right after local disks are restored. After 2-of-2 recovery, the still-authorised folder stays readable and the revoked folder is refused without any private byte. | [2-of-2 recovery](novaauth-recuperation-2-sur-2-v0.24.0.md) · [VFS link](novaauth-recuperation-vfs-raccord-v0.24.0.md) |

## Reservations kept

- **AArch64 memory.** The instrumented reservation of 301 frames stays open, under an unchanged ceiling of 2,048 frames. The CPU cost of more frequent polling and the absence of expiry under arbitrary load are not demonstrated.
- **Reproducibility.** A rebuild in another context differs from the old files, notably in `.rodata`. Only the paired base/candidate comparison is identical.
- **Laboratory authorities.** The independent authority, guardians and laboratory signer are not production solutions. The link to a real authenticator remains to be qualified.
- **NovaAuth R2.** The work stays suspended under its mandate. Its sources, results, private archives and resumption files are kept.
- **Milestone criteria still to decide.** The roadmap also asks for first-account enrolment on an installation bench, locking and audit after reboot, and the specification of FIDO2, PIV, TOTP and loss and recovery procedures. Phase 1 specifies them. Project management decides whether to postpone them or run an additional qualification. [Milestones](reconciliation-v0300/proposition.md) · [Phase 1](novaauth-v0.24.0-phase1.md)
- **Profiles.** UTM and physical hardware not tested. The distributed UTM image stays at v0.17.0. The kernel and commands report 0.20.0, the native ABI v1 has 48 selectors and NovaFS stays at v0.9.13 P9.

## Evidence

The private and evidence archives of 21 November are described, with their SHA-256, in the [global qualification](novaauth-qualification-globale-v0.24.0.md#preuves-et-réserves) and the [archive receipt](validation/novaauth-qualification-globale-archives.json). They stay outside Git. No key or secret is published.
