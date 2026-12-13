# Dynabook I219-V13 and an existing NVMe owner

13 December 2026 · [Français](README.md) · [Reproduction, revisions and evidence](reproduire.md)

**Physical acquisition remains denied, even without traffic.** The host cold check now verifies the storage owner and the complete NVMe BAR before handoff preparation, at transition, at decision and on return. The Dynabook records still lack an independent source for the initial scope, continuous protection and storage ownership. Whether the firmware can supply this evidence remains unknown.

## Executed path

The [handoff](../../../tests/vtd_natif/relais_dynabook.rs) borrows information from the [test supervisor](../../../tests/vtd_natif/nvme_froid.rs) before any Ethernet lease. The checks use NovaKernel sources at their verified assembly paths.

| Stage | Source and comparison | Scope |
|---|---|---|
| Before preparation | `Stockage::detenu` already owns the RAM `Domaine`, its frozen PCI page and its owner record. `RegistresBar::bases` reads the base. Storage separately supplies the PCI assignment, mapped length and ordered resource titles. | Route index and destination are test assignments. No published IRQ at this boundary. |
| Four checks | In `hardware/physical_dma.rs`, `relais_froid::PeriodeSuivie::couvrir` requests a fresh `Superviseur::observer` borrow outside the registry guard. It checks the period before and after the call, the producer, owner and mapped length, then calls `Detention::confronter`. | Independent NVMe continuity evidence, overlapping protection and the original Chronique remain mandatory. Matching snapshots establish no interval. |
| Registry transition | `Stockage::proteger` moves the same domain once into the test registry. `peupler` represents the protected state. The PCI page precedes the RAM root placed at 8 KiB. | Simulated transition. No installer or barrier change. Titles originate in the test fixture. |
| Under `UNITES` and on return | `registre` checks the empty Ethernet domain, aliases, context, interrupt route and translations. The supervisor copies scalar fields under a separate guard without nested locking. The storage supervisor retains the borrowed titles. | No network resources committed. A refusal consumes the attempt and keeps storage intact. Return checks the decision without releasing any lot. |

In `boot/diagnostic-5u/remise_plateforme.rs`, `partage::voisin::Ressources::decrit` shares class, unit and consumer checks. Historical `Suivi::attribue` still requires the lease, producer, a distinct function and DID, BAR, route and a neighbour mapping. The private Darwin cold check requires class 010802h. It checks address width, PCI geometry, inclusive bounds, mapped prefix and exact assignment coverage by titles with the same function, DID, owner and generation. It borrows a slice without a page quota. Gaps, overlaps and conflicts with DRHD, a known root or reservations fail. The fixture uses identity translation from PCI to CPU addresses and also excludes IOVAs, physical frames and tables from the BAR. The authority must ensure the supplied list is complete.

### Results per host architecture

All [26 cases](../../../tests/vtd_natif/contre_nvme_froid.rs) exercise the same handoff on Darwin ARM64 and Rosetta x86_64. The synthetic identities are SID 24, DID 3, owner 0x423e, generation 1, index 5, vector 0x51 and destination 3. They describe no PC. A matching base of 0x90000000 and an 8 KiB mapping still require checking the last BAR page.

| Outcome | Cases | Decisive check |
|---|---:|---|
| Completed return | 3 | 16 and 32 KiB BARs, and an adjacent third-party title |
| Rejected before preparation | 15 | Missing reference, foreign or stale final page, gap, overlap, extent or mapping mismatch, owner, generation, DID, route, boot, producer or overflow |
| Rejected at transition | 1 | Foreign last page |
| Rejected at decision | 1 | Replaced generation |
| Rejected on return | 6 | Last page, owner, route, missing reference and two discrepancies submitted to the registry on copies |

Tests check the preserved domain, context entry and both routing words when present. Two direct tests cover address limits and translation conflicts. The 22 [previous handoff cases](../v025-relais-dynabook/README.md) and historical NVMe and AHCI checks retain their own scope. Stage counters are test results. No decision uses an expected counter value.

## Current storage registration

1. **Laboratory NVMe.** In `kernel/src/main.rs:171-173,279-281`, only `nvme-lab` calls `hardware/nvme_domain.rs::discover` followed by `sched/process/nvme.rs::run`. `pci_inventory/lab_resources.rs::qualify_nvme` requires Q35 1b36:0010 at 00:06.0 with a profile-specific 16 KiB BAR0. The cold check has no such constant. `Domain::new` and `Bar::map` map two pages. MSI-X table and PBA stay outside this alias. `session` and `exercise` pass the process number to `Domain::prepare`. `vtd_lab::Engine::attach` creates the owner/epoch lease before `map_nvme`, `publish` and `exact_nvme`. SID 48 and DID 1 belong to this engine. No established link to `UNITES`, full BAR page titles or usable interrupt route. Type checking only.
2. **Other test paths.** The [hybrid witness](../../../tests/efi_cooperation/hybride.rs) uses `executer`, `Session::identite_stockage` and `hardware::relais::route` with its own EFI/NVS handoff and two separate leases. The [historical observer](../../../tests/ethernet_pci/voisin_oem.rs) requires an Ethernet lease. The 4F call to `net_q35/gestionnaire.rs::enregistrer_double` belongs to another test. None supplies the PC's pre-existing NVMe supervisor.
3. **New installation.** `physical_dma/natif.rs:544-548` selects 0x56 for 020000h and 0x51 for 010000h. In `physical_dma/banc_q35.rs:427,464,688-710`, NVMe is rejected upstream and the second active domain belongs to the VirtIO 1af4:1042 witness at RID 0x40. Neither 010802h nor 010601h is converted to 010000h. No demonstrated link from this entry to the Dynabook NVMe. Bridges on a fresh root remain denied.

## First acquisition without traffic

- **Dynabook first.** Archived inputs give 18 functions on the shared unit and two bridges. The first refusal precedes installation because the original scope source is absent. The platform or its monitor must establish continuous protection from before exposure, exclusive delegation of the child and its pages, end of Boot uses and exclusion of persistent agents including ME/SMM. The storage supervisor must bind the same boot and interval to owner, generation, SID and aliases, unit and DID, complete PCI extent and titles, mappings, route and preservation of NVMe through return.
- **MSI.** Thirty alias refusals and the GM107 veto stand. No new AHCI continuity evidence. The forty Dynabook refusals also stand.
- **Proposed next software step.** Under separate authorization expose a read-only borrow of existing `nvme_domain::Domain`, `Bar` and `vtd_lab::Lease` fields while the lease is current. Distinguish known PCI extent, mapped pages and unavailable fields. Check owner and epoch, reject expired leases, quarantine, missing titles or missing route. A partial view must leave `Superviseur::observer` without a complete reference. Physical use still depends on the supplier and linkage to the actual shared unit. Drivers remain unchanged.
