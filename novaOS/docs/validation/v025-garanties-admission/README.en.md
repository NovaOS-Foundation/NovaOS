# Ethernet admission · decision of 11 December 2026

[Français](README.md) · [Recipe and results](reproduire.md) · [Baseline evidence](../v025-retrait-court/plateformes.md)

**Neither controller is admissible.** The review and software correction for mandate 1 are complete. Protection on each platform remains unproven. A8 closed, v0.25.0 open. No active connection, physical test or external contact initiated.

## What changed

In NovaKernel under `novaOS/boot/diagnostic-5u`, **R** means `remise_plateforme.rs` and **P** means `ponts.rs`. Under `novaOS/kernel/src`, **M** means `memory` and **N** means `hardware/physical_dma`. The recipe lists full revisions.

* **Origin (D1/M3).** In R, `Chronique::ajouter` (601) requires four fresh records per interval and binds exit to the last EFI map. The consumer `Protegee::controler` (1238), reached via `Inventaire::reprendre_protegee` (1367), could receive an observation directly from `Surveillance`. An intact prefix and nonzero references allowed a repeated record or a mismatched last map through. The baseline accepted five mutations, including one after reservation. Its old positive fixture reused a single record.
* Both sides now use `pieces_fraiches`. Each record is checked against its three peers and the full preceding history including additions in the same batch. At EFI exit the map must match the last attempt. A valid retry can change the map. Four refusals before reservation, one quarantine afterwards, no step on these five errors. Immutable prefix, phases, generation, coverage up to the present and journal ceiling unchanged. Cumulative comparison cost is quadratic. No new index or budget increase.
* This checks internal consistency. Distinct identifiers cannot authenticate measurements or origin. The producer still checks the EFI key and raw incidents. The fixtures in `novaOS/tests/ethernet_pci/production.rs` and `novaOS/tests/efi_cooperation/src/modele.rs` already used the chronicle. No actual machine was observed to be wrongly admitted.

## Gates that remain closed

**Protection.** For each PC separately match board and stepping, measured firmware, settings, segment/RID, unit, masters and aliases, pages and routes, generation, EFI attempt and final map. Require filtering or inhibition with prior drain from first exposure including allocations, through Stop, every retry and overlap, until terminal drain. This needs a verifiable chain anchored before exposure, from the platform integrator or equivalent technical evidence. A final snapshot cannot reconstruct that interval. In R, `Inventaire::partage` (965), `garder` (1382) and the journal check lab inputs. N, `natif.rs::installer` (452) handles cold and dormant origins under conditions. There is no automatic conversion between these paths.

**Authority.** `admission_a8.rs` calls M, `mac_passif.rs::relever_mac` (43), which passes no handoff to the next call. If earlier checks succeed, `sonder_mac` rejects “delegation exclusive absente” before reading a word. A finished diagnostic does not establish MAC access. M, `delegation_mac.rs` (`Gel::recevoir`, `reprendre`, `ouvrir`, `verifier`) and `mmio_passif.rs::verifier_page_titree` require a boot and map specific delegation and check every page. The native path rechecks exit from services, termination of the boot producer, agent exclusion, continuous memory protection and exclusive routing and cache attributes at the same epoch. No physical producer is connected. These reads grant no active access.

**Transfer and withdrawal.** R, `cooperation::Graphe::exact` (1493), `produire`, `recouper_sorties` and `reprendre_cooperative_ram` (1778) handle a reduced profile with one terminal child. Full OEM graphs remain unverified. N, `natif.rs::prendre_et_rendre_oem_ferme` (1541) already requires protection. N, `port_oem.rs` (`lier`, `verifier_commande`, `repos`, `cycle_ferme`, `terminer` at 959) separates closed acquisition from lease return. After exposure, uncertain loans, residual causes, IRQ withdrawal, drain or DMA invalidations prohibit release and dependent readmission.

## Dynabook TECRA A50-J · I219-V13 · 00:1f.6 · 8086:15fc rev. 20 hex

Reported BIOS 2.90. [Inventory](../v025-courtier-passif/physique.md), [P25-1](../v025-passif-cible/resultats/README.md), [P25-2B](../v025-p25-2b/resultats/README.md) and [Intel references](../v025-obstacles/sources.md). Distinct boots. Handles are local to each observation.

| Gate | Finding and limit | Missing evidence, check and decision for mandate 2 |
|---|---|---|
| D1 · Origin | Shared FED91000, ten enabled masters, RTPS observed, TES clear at that instant. | Firmware and platform authority must establish the chain above including NVMe. Verify transitions and acknowledgements before accepting any cold or dormant origin. Refuse acquisition without the chain. |
| D2 · BAR | The 32 pages [0x84400000, 0x84420000) fit within the parent window. LGMR inactive at observation. | Obtain exclusive child delegation from PI/GCD and a map of fixed and secondary decoders, aliases and cache attributes. Cross-check parent, child and pages at every use until return. Even the delegated read remains blocked. Keep 40 refusals. |
| D3 · Withdrawal and NVMe | H82, B117=D117=I117, H61. A137 and A162 share I162. 1,153 rows accounted for, 129 outside, external GET by A117 unresolved. | DXE must enable image authentication and bounded use. Pin buffers and establish all parents before Stop. After each targeted stop verify graph, rights and drain. Preserve H406/B172/I175 and H72. Require intact domains, IRQs and NVMe reads without additional write or FLUSH through standalone kernel takeover. No global disconnect. |
| D4 · Agents | Nothing bounds SMM, ME, Runtime and wake access continuously. | Obtain firmware and silicon access and locking rules. Verify exclusion or effective mediation throughout protection including retries. Refuse exclusivity even after EFI exit until established. |
| D5 · Idle | TGP sequence tested on a model. PCI revision alone cannot resolve Intel 630747-015, erratum 14. | Verify stepping and D3 history, copper management, SWFLAG acquisition and release, MDIC, MAC/PHY, rings and IRQs under protection at acquisition and withdrawal. A semaphore cannot release the lease or buffers on its own. |

## MSI GE62 6QC · E2400 · 03:00.0 · 1969:e0a1 rev. 10 hex

Historical BIOS E16J5IMS.11D. [P25-2](../v025-p25-2/resultats/README.md), [P25-1](../v025-passif-cible/resultats/README.md) and [Intel paths](../v025-trajets/sources.md). As on Dynabook the BIOS must still be bound to the target boot.

| Gate | Finding and limit | Missing evidence, check and decision for mandate 2 |
|---|---|---|
| M1 · Paths | A110/A113 advertise ACS 000f, control clear, PEG observed without ACS. Intel 332692-015 erratum 23 and 332986-012 §2.2 leave open in particular VC0 posted writes from DMI to PEG0. | Platform and silicon integrators must document local and DMI/PEG transfers, requests and returns, aliases, MMIO, DMA and IRQs both ways. Verify settings from first access through drain. P, `Carte::{verifier,trajet,decodeur,redirection,lecture_non_postee}` and `CommutateurRam::verifier` cannot produce this evidence. Keep 30 refusals. |
| M2 · GM107 | Ordinary windows disjoint at observation. R, `partage` rejects an opaque class or GPU even outside the unit. | Obtain special decode and GPU initiator/target maps and verify isolation or mediation throughout M1. Even with evidence, profile changes require an MOE decision. Never omit the GPU. Veto retained. |
| M3 · Origin | FED91000 shared with SATA and GPU, nine enabled masters at observation. | Require the MSI-specific chain including persistent agents, allocation, EFI attempts and neighbor preservation. No inheritance from Dynabook. Blocks acquisition before activity. |
| M4 · Withdrawal and SATA | BAR0 0xdf100000. H32, B51=D51=I51, H6, GET A234, BY_HANDLE A335. Thirteen storage markers establish presence. | Obtain PI/GCD delegation and check all decoders as in D2 on this board. Authenticate images and settle DXE uses. Preserve buffers before and after Stop, H219/B72/I73 and H23, domains, routes and SATA reads without additional write or FLUSH. No global disconnect. |
| M5 · IRQ and idle | INTx unmasked in P25-1. Disabled MSI-X with table and PBA at +0x2000 and +0x3000, outside page +0x1000. | Establish remapped MSI delivery with INTx kept masked, then purge and synchronize with no residual cause. Check ALX MAC/PHY, MDIO, queues and loans at acquisition and withdrawal. No INTx fallback. Timeout or silence cannot settle debt. |

All 70 observed verdicts are `refus_alias_non_etablis`. They identify the first rejection by the reader and do not validate subsequent conditions. The GM107 veto is separate. These grids restate existing requirements. Evidence format and the proposed sequence below remain subject to review.

## Proposed decision

1. **Mandate 1.** Keep refusals and prioritize access to applicable existing platform records for each PC. Otherwise decide whether a measured origin preceding first exposure is feasible. No prescribed OEM format or deduction of hardware impossibility. Another final photograph would not resolve the issue. Separate authorization is required for external requests or physical measurements.
2. **Mandate 2, pending.** After review, connect admissible evidence, delegation and selective transfer to the broker and operations under lease to actual resources for each family. No activation while corresponding requirements are unmet. [QEMU NVMe and SATA continuity](../v025-pcie-autonome/README.md) cannot resolve D3/M4.
3. **Mandate 3, pending.** After evidence and distinct physical authorization, verify acquisition and return without transmission on each PC, then Ethernet, IPv4/IPv6, DHCP, DNS, UDP/TCP, withdrawal and neighbors. Thierry retains control over physical and USB operations. No change to scope or official roadmap.
