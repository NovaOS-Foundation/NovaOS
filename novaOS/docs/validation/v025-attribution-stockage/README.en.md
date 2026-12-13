# NVMe BAR assignment and first I219 takeover

13 December 2026 · [Français](README.md) · [Call sites and references](parcours.en.md) · [Recipe and hashes](reproduire.md)

**Dynabook TECRA A50-J I219-V13. Physical takeover untested. Software admission requirements unmet. Hardware feasibility undetermined.** The kernel now holds the full storage reservation and can check independent titles against the current domain. The only caller with that domain today is the lab NVMe supervisor. Live lacks both a custody provider and an authorized source for these titles. No active image was built.

**MSI GE62 E2400. Physical takeover untested. Software admission requirements unmet. Hardware feasibility undetermined.** The GM107 veto and the requirements for AHCI, aliases, DMI/PEG and INTx still apply. The reported passive observations on `e61efb0e` retain their original scope.

## Responsibilities

| Owner | Checked fact | Limit |
|---|---|---|
| NovaKernel, `pci_inventory::attribution_pci::Source` | One instance per boot. Rejects conflicts on the function, full extent or remapping unit page. A token identifies the retained reservation. | Exclusivity among users of this manager. No authority over firmware agents or unmapped pages. |
| `nvme_domain::discover` and `Stockage::reserver` | After inventory exclusions and PCI readback, before the first alias. The reservation spans `Admission` and domain creation without predicting a PID. | This Q35 entry uses an established zero translation. No general equivalence of bus and CPU addresses follows. |
| NVMe engine and `Domain::prepare` | After checking the context published by storage, `Stockage::lier` borrows the owner, DID and generation from the engine. | A PID or a lease alone creates no title. |
| `superviseur_nvme::Constat::dossier` | Borrows the current assignment. Checks the boot, PCI identity, full BAR0, unit, DID, owner and epoch. | Reading an identity twice from this domain provides one source. BAR evidence, origin and route remain missing. |
| `Source::recevoir` and `Emprunt::confronter` | A single opaque delegation tied to the token. Observations must match the same issuance and coverage. Loss is latched. | The only available delegation constructor is under `cfg(test)`. The 5U `couverture_bar` check now compiles for bare x86_64. |
| Lease retirement and domain shutdown | `fin_stockage` closes the borrow after confirmed retirement. Reservation survives between owners. Quarantine retains it and prevents reuse. | `Drop` retains the manager alongside retained frames. The bench never released BAR0 to another service. |

The manager accepts NVMe class `010802h` BAR0 without requiring a Q35 identifier. It checks size, alignment, inclusive last byte and unit address width. The table grows on distinct reservations with explicit exhaustion and retains the generation per function. Counters do not wrap. Abandoning the source never allows a second boot manager. Its native constructor cannot issue a delegation.

## New evidence

Two `nvme-registre-lab` boots on Q35 x86_64, 256 MiB, two vCPUs and no NIC. The same ELF was used for both, with four actors identical to those in the corresponding [eea73837](../v025-alias-nvme/README.md) cases. The reservation holds 16 KiB at `0xc000000000` before the first 8 KiB CPU view. The historical registry still handles its own competing requests. Conflicts in the new manager were exercised on the host.

| Case | Driver / block / client and epoch | Commands | End state |
|---|---|---|---|
| Read | 3/4/5 at 1 then 6/7/8 at 2 | 16 administrative, 6 READ, 10,240 bytes delivered | Two confirmed retirements, 5 pages returned per lease, 8 service frames retained |
| Interrupted retirement | 3/4/5 at 1, separate boot | 6 administrative, 1 READ of 512 bytes, one QEMU completion, nothing delivered | 5 quarantined frames, 13 in total, no readmission |

Zero WRITE or FLUSH. Bytes and command sequences match the reference. At `prepare`, `actif` and `avant_fin` for each lease, the local borrow exists and `Dossier::exiger` reports `TitresAbsents` nine times in total. All three borrows are closed at the end. The [reader](relire.py) rejects 90 and 43 mutations on copies. Reordering, omissions and substitutions were exercised offline.

On Darwin ARM64 and x86_64 under Rosetta each ISA ran 535 successful test executions across overlapping suites, including 13 distinct new tests. Eleven skipped occurrences cover private fixtures excluded from normal suites. The total includes the two targeted passive boundary tests. Rust rejects mutation while borrowed with `E0502`. Host fixtures alone demonstrate `Domaine` for a missing DID, `TitresInvalides` for truncated, foreign or revoked coverage and `SansAffectation` with complete test coverage, with zero device accesses. No fixture grants eligibility.

Eight profiles type checked, 68 profile combinations rejected, ABI 48 unchanged, 40 and 30 archived rejections unchanged. The passive `photo-decodeurs` and `live-admission-a8` ELFs were built without execution. No other memory size, coexistence run or ArmVirt test was needed for the x86_64 ownership contract and the existing two READ lifecycles. No new physical window is requested.

## Issues and next step

- The first test adapter in `fc76e5d0` attempted a Rust structure update across different dossier types. The initial `E0308` was preserved. `3adffbc6` builds an explicit generic description and refuses to discard an existing source. Dossier tests cover the correction.
- The initial Live check lacked environment variables for three embedded actors. The passive recipe builds them before the two ELFs. The initial reader incorrectly compared Git evidence across different integrator revisions. Each complete receipt now has its own pinned hash and all eight other component revisions are compared.
- Pass the independent observations of one complete PCI traversal and its period to the same manager. Match the BAR words, bridge path and windows to the retained assignment through return. Refuse unknown visits and substitutions. With titles supplied by their authority, only an actual match should allow progress beyond `SansAffectation`. R05 5725 alone remains insufficient.
- The platform authority or its authenticated monitor must corroborate custody before exposure, persistent agents and overlapping protection through return. The resource manager must delegate the I219 child and all 32 pages of BAR0. Native storage must preserve its own domain, titles and route on the shared unit. A handoff after EFI exit is compatible if it preserves that history. Choosing the provider and channel remains outside the kernel. A later inventory cannot reconstruct that interval.
