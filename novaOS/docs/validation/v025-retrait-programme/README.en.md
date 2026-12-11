# v0.25.0 — Withdrawal after ring programming with no arming or traffic

11 December 2026 · [Français](README.md) · [Replay](reproduire.md) · [Balances and hashes](resultats.json)

**Passed on both hosts with a test authority and modeled controllers.** The kernel can release a programmed batch once on the supervised branch selected before publication. [Programming alone](../v025-programmation-oem/README.md) still retains the batch. The [immediate cycle](../v025-retrait-non-arme/README.md) still requires untouched resources. Terminal quarantine cannot be reopened.

## Release decision

1. In NovaKernel’s `natif.rs`, `Cycle::anneaux_et_retrait` selects the continuation of `Cycle::Anneaux`. The kernel deposit serializes owner closure. Under UNITES, `Recu::publier` retains the same reservation and exclusive borrows of the authority and batch. No IPC, allocation or UNITES reentry by the provider. No native grant originates from a test path.
2. `programmer_et_retirer` revalidates the canonical NovaDrivers plan, target, destination and mappings. `FinProgrammee` moves the Port out of the provider, which remains busy. The same local object covers takeover, ten 32-bit writes, readbacks and withdrawal. The kernel puts it back even on refusal. No overlapping mutable borrows, second loan or release on drop.
3. `ProgrammeSousGarde` passes the unit, domain and token's actual FileRetrait to `port_oem::retrait::terminer`. Retenue still gets its queue through its historical path. Revocation and freezing apply to the IRQ tracker opened by takeover. Checks cover authorization, continuous protection and agent control, historical absence of BME, arming, traffic and loans, and separately the end of effects of this particular plan. Post-traffic debt is outside scope.
4. TGP requires SWFLAG, 20 readbacks and three stop orders. ALX keeps INTx masked and checks 18 readbacks plus the nine words captured on load. It executes four stop orders. After quiescence and draining, the provider must observe pointer neutralization. The test drain event changes pointer state independently of the programmed words. No reset, PHY action or added write produces that observation.
5. The first two WAITs confirm publication. Cause purges bracket route removal and IEC invalidation (WAIT 3). Context and IOTLB invalidations bracket context removal (WAITs 4 and 5). Source closure, IRQ sealing, corroboration, loan and translation checks, local port return and final validation follow. Observed queue tails are 48, 80, 112, 160 and 208 bytes. Submission alone cannot establish completion.
6. The token, frames, tables, index 6, vector 0x56 and destination 1 stay reserved through the serialized `Rendre` decision. Only `rendre_apres_controle` releases the batch. DID 1 remains associated with the group. Route or context disappearance does not free reservations. Even a late refusal after local return retains the batch and blocks private cancellation, second programming and dependent readmission.

## Per host architecture

Native Darwin ARM64 and x86_64 under Rosetta, macOS 27.2.1, rustc 1.99.1. The cases run inside 40 reservation tests per ISA. Production code runs with a test provider, RAM pages, a host-adapted kernel deposit and a modeled VT-d unit. The driver supplies the plan through its actual port. No guest driver process, in-guest PORTAL, physical IRQ or physical drainage. Faults are ordered injections at checkpoints. No concurrent race was run.

| Family | Cases | Single release | Full retention | Pages and tables per case | Checkpoints |
|---|---:|---:|---:|---:|---:|
| TGP | 86 | 1 | 85 | 258 + 5 | 18 |
| ALX | 91 | 1 | 90 | 259 + 5 | 19 |

Both successes at epoch 2 use one port loan, eleven callbacks and five acknowledged WAITs, with no remaining frame. The witness checks SID 24, DID 3, route 5 and neighbor data. Five initial rejections per family after publication issue no ring write. Other cases include unknown history or past activity with zero final balances, lost authority, closure, residual cause and source, missing or inconsistent ALX image, lost SWFLAG or INTx mask, unknown neutralization, TX or RX debt, changed final leaf and missing acknowledgments or inconsistent readbacks. The reader checks every row and seven offline mutations per ISA.

The first reader expected Rendre for the final provider veto. The veto precedes the deposit decision, leaving RetourPort as the last reached checkpoint. Closure at the final decision reaches Rendre. Both retain all 263 or 264 frames. An indentation error and an offline mutation also matching an earlier series were corrected in the reader before validation. Original traces are intact.

## Scope and dependencies

| Function | Outstanding for physical machines |
|---|---|
| Protection and handoff | Trusted origin from first exposure, authenticated 16/32-byte identity binding, agent control, exclusive BAR and DMA/IRQ continuity. See [platform gates](../v025-garanties-admission/README.md). |
| Reservation, publication and withdrawal | Legitimate authority provider and actual unit observations. This increment covers idle withdrawal of the programmed plan within one protected scope. |
| Programming and operation | Authorized MAC/PHY transport, ALX load observation and activation under lease. No arming added. |
| End of access | Physical quiescence, neutralization, IRQ synchronization and drainage. Withdrawal after activity still needs integration and qualification. |
| Isolated driver | Connect the guest PORTAL process to the actual OEM batch, loans, notifications, revocations and returns. |
| Admission and traffic | Dynabook with NVMe and SWFLAG preserved. MSI with SATA, bidirectional isolation and GM107 veto. Separate authorization before any test. |

[Build differences](reproduire.md) limit product qualification. MSI 3/4, death between TX consumption and DD, and older DMA/IRQ completion after sealing remain open. Prior reception closed at 31/60 minutes and mandate 2 closed with partial results at 176/180. This supplement is separate. A8 closed, v0.25.0 open, mandate 3 not started.
