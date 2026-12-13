# v0.25.0 · EFI dependencies before detach · 13 December 2026

[Français](README.md) · [Recipe and revisions](reproduire.md) · [Summary](resultats.json) · [Previous results](../v025-rapprochement-p25/README.en.md)

**Both computers remain blocked.** The shared check now rejects conflicting dependencies even when the root → NIC, driver management and NIC → child records still match. This campaign used offline host tests only. No hardware access, boot image production or VM runs.

## Kernel decision

In the assembled tree, the [NovaKernel lock](../../../../components/novakernel.lock.json) supplies `novaOS/boot/diagnostic-5u/remise_plateforme.rs`. `cooperation::produire` freezes the scope and verifies the first `Point`. `Graphe::exact` first checks the raw inventory and an independent coverage reference for the same boot, generation, lease incarnation and sequence number. The two sets of slices must be separate, complete and consistent across uses, bindings, counts, storage and boot. Two matching copies cannot authenticate their source. The producer must acquire the reference independently.

`Relations::analyser` builds connected components for transitive dependencies and keeps child direction to detect multiple parents. A numerical match never assigns a controller, agent or image role. A query still needs to be accounted for. Sharing a root alone does not implicate every sibling. Repeated, conflicting or exclusive root management blocks the operation. Relevant shared images, unresolved uses and storage or boot dependencies remain vetoes. The historical projection is checked only after these conditions pass.

The kernel owns the expected remainder across `detacher`. The single targeted request identifies the NIC, driver binding and child. On return the next observation and both inventories must pass and the remaining state must match before the first memory map request. A mismatch retains the reservation even after a completed stop. The default 1 MiB work budget includes allocated capacities and retained records. Counts are never expanded into copies. Checked sizes, sorting and iterative traversal keep the work bounded. Exhaustion and allocation failure block progress. This implementation limit is separate from the v6 record limits. Reassess it with small memory measurements and the threshold regression before changing it.

* The [EFI test producer](../../../tests/efi_cooperation/src/main.rs) compares its [installation plan](../../../tests/efi_cooperation/src/usages.rs) against fresh observations, and its earlier Block I/O inventory against subsequent reads. All those neighbors are protected, with no claim to identify the boot volume. Only this x86_64 UEFI test producer using `observation-efi` explicitly designates an auxiliary controller before the freeze. It requires the same driver, one N1 management entry, no other use and no remaining management on return. Tests cover each mismatch and a coherent case without an auxiliary.
* The [RAM fixtures](../../../tests/vtd_natif/usages_remise.rs) compare a separate plan against actual fixture state. These private protocols do not host storage. The neighboring reservation has its own checks. Neither producer supplies evidence for a PC.
* The [P25 adapter](../../../tests/vtd_natif/p25_dependances.py) submits each inventory separately to the [Rust probe](../../../tests/vtd_natif/p25_usages.rs) using the same analyzer. P25 lacks both a freeze and an independent coverage reference. No detach runs on these records. The leading diagnostic `consultation` keeps other indicators and the earlier refusal visible. A negative flag in a partial selection cannot establish absence. The old verdict is cross-checked at the end and cannot select the new probe input.

## What the records establish

| Independent source | Previous first stop | Additional usable facts |
|---|---|---|
| P25-1-D and P25-1-M | PCI totals 43 and 15 without identifiers | No probe call and no reconstructed roles. |
| P25-2-D | STOP, truncated selection | 49 records, sum N98, 46 beyond the trio. Six children with multiple parents in the prefix alone. No data copied from 2B. |
| P25-2B-D | Valid trio, three additional PCI uses | 179 records, N643, 176 beyond the trio. A117 GET on H61/G18 N6 and one external GET N1 with unknown target. Seven direct children of H61, fourteen children with several parents, four shared images and neighbor markers. The 94 groups overlap the detailed records and leave 129 lines outside their counts. |
| P25-2-M | Valid trio, two additional PCI uses | 53 records, N164, 50 beyond the trio. A234 GET on H32 N1 with B234 → I227. A335 BY_HANDLE N12 with no controller or established binding to I335. A51 TEST on PATH covers thirteen storage handles, N29 including N3 on H23. |

All three detailed selections show query, management and incomplete coverage flags. Counts beyond the trio span all protocols. Storage and boot markers cannot establish data access, end of use or NVMe or AHCI continuity.

## From PCI to the first receive

| Step | NovaOS contract and reusable code in the assembly | Scope and remaining work |
|---|---|---|
| Identity | `user/ethernet-pci/selection.rs`, `relever_cuivre` and `choisir` check PCI readings, class, identifiers and revision against profiles. | A family reference alone cannot select a driver. |
| Guard and handoff | Platform source, group and aliases, exclusive child, page-level BAR rights, continuity and end of use under guard, then `Etat::transferer`, `Suivi::confronter` and `Observation::avec_remise_mac`. | `kernel/src/admission_a8.rs` still calls `capturer_avec_gel(None)`. A later snapshot cannot recreate a guard before exposure. |
| Closed domain | `hardware/physical_dma/natif.rs`, `reserver` and `verifier_remise_fermee` with owner, epoch, resources and destination. `sched/process/ipc/mod.rs` binds the Child, SEND and deposit via `confier_oem` and `conduire_oem`. | The closed check publishes nothing. Native producers must still attach to that reservation. First future test without traffic via `prendre_et_rendre_oem_ferme` once authorized. |
| Driver and link | Under an already admitted authority, `hardware/physical_dma/port_82574.rs` (`installer`, `commande`, `recevoir`) and `user/ethernet-pci/natif.rs` (`executer`, `Adaptateur`) implement a broker and client for 82574L. Reuse `port_oem::Port::prendre_sous_garde`, `programmer_sur_port`, `port::Port`, `Cycle::sonder_negocie` and `confirmer_oem` for TGP/ALX. | The 82574L identity cannot be transferred. Native guard, MAC/PHY, IRQ and completion evidence producers remain outstanding. Programming, readback and conditional activation go beyond closed acquisition. |
| First RX | Ring 3 offers a buffer via `preter_rx`. In `acteur.rs`, PORTAL, `recevoir_avis`, `recolter` and `livrer_rx` lead to descriptor, rank and length checks, frame validation and journal reconciliation. | A notification grants no credit. The internal peer, RAM controller, one outstanding operation per direction and fault injections belong to the bench. Prior traffic evidence retains its original scope. |

**Next local step.** Isolate the `racine` and `ouverts` projection in `boot/passif-cible/transport.rs` before aggregation. Currently `ouverts` passes only attributes and counts to `ajouter`. Keep agent and controller roles under local, non-exportable identifiers, analyze borrowed records before releasing them and derive the unchanged historical aggregates. Mark uncovered protocols and handles explicitly. Test that an omission precludes acceptance even with a valid trio. Independent coverage and continuous guard must come from the platform manager. No collection was extended.

**First external evidence.** Dynabook needs firmware and platform manager evidence from inception for the shared NVMe unit, aliases, ME/SMM and DMA/IRQ guard. MSI needs the same guard, silicon evidence for local and bidirectional DMI/PEG paths, GM107 non-interference, separate AHCI and masked INTx. Both still require exclusive PI/GCD delegation and all five protections. A future acquisition without transmission must check TGP SWFLAG or ALX idle state, preserve the neighbor, release once and retain on doubt. No PC test is authorized.
