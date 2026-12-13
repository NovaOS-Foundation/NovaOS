# Ethernet v0.25.0 · Cold check with the guest process

13 December 2026 · [Français](README.md) · [Recipe, revisions and evidence](reproduire.md)

**Dynabook TECRA A50-J comes first. Taking and returning the device without traffic remains blocked.** The same decision applies to the MSI GE62. Neither record establishes custody before first exposure or exclusive delegation of the child. Whether either platform can supply that service remains unknown.

NovaOS `4bca060d` and NovaKernel `4dec9206` run the [cold check](../v025-prise-froide/README.en.md) in the guest with a real process. The origin record precedes that process. The check reserves no network resources for a future owner and issues no capability.

## What each stage establishes

| Stage | Checked in this campaign | Limitation |
|---|---|---|
| Before first exposure | No usable provider identified in the available sources and records | The platform or its authenticated monitor must already control all relevant paths, prevent unauthorized effects, latch breaks and maintain custody through handover and return. |
| Before `StartImage` | The EFI test program sends version 3. Two producer samples, the EFI map conveyed by Limine and the BSP view cover both NVS pages. Separate uses, same boot, read-only non-executable kernel copies. | The child designation is synthetic. The final accepted `ExitBootServices` key and the interval between samples remain unknown. |
| BSP before the Child | [Passage::retirer_froid](../../../tests/vtd_natif/amont_bsp.rs) moves the launch request, linked record and 16/32-byte pair once. The channel checks the challenge, generation, identities, profile, purpose and resources. | `Fournisseur::laboratoire` starts here. The PI provider, its map, key 40, agents and continuity are modeled. Transport integrity, the prefix and local identifiers cannot authenticate a platform. |
| Owner and domain | [Supervisor](../../../tests/vtd_natif/titulaire_froid.rs), actual Ring 3 Child and SEND right, followed by the empty domain check in the shared registry. PIDs 1 and 2, different channels, RECEIVE denied and normal exits at PC `0x100017a`. | SID 8, DID 1, incarnation and epoch 1 in the guest. The process runs the thread witness. The two family profiles are represented without a NIC. |

In NovaKernel, `novaOS/kernel/src/hardware/physical_dma.rs`, `remise_froide` owns the channel. `Periode::emettre` precedes process creation and `prendre` removes the record before comparison. Each transition checks the channel and stage. A break remains latched. A compile-time assertion limits the period object alone to 512 bytes. The six trace counters report stages reached.

Once the Child and domain exist, the [PI/GCD projection](../../../tests/vtd_natif/projection_fermee.rs) compares the child and title of all 32 BAR pages with the modeled manager. The five protections remain independent. Title transfer stays inside that projection. `Observation::avec_titre_froid` keeps the borrow without mapping or reading the MAC. `natif::precontroler_oem_ferme` reuses `verifier_domaine_oem_vide` under `UNITES`. The callback performs no I/O and takes no further lock. After release, `controler_froid` in `sched/process/ipc/mod.rs` checks the Child, root SEND right, node and endpoint under Core at decision and return. Injected events occur outside both guards. The final check closes the channel even on rejection. The successor inherits neither title nor record. The cold path uses no reserved `Domain.oem` receipt.

## Q35 x86_64, one vCPU

Each 384 MiB case ran on TGP and ALX. Both nominal 4 GiB boots used the same cold kernel, actor and EFI relay. The six numbers count issuance, binding, comparisons, domain check, confirmations under Core and return. Final eligibility requires both confirmations.

| Case | Stages | Interim decision | TGP / ALX return |
|---|---|---|---|
| Nominal, 384 MiB and 4 GiB | 1 1 2 1 2 1 | yes | yes / yes |
| Missing origin despite valid transport | 0 0 0 0 0 0 | no | denied / denied |
| Latched break before use | 1 0 0 0 0 0 | no | denied / denied |
| PI epoch mismatch | 1 0 0 0 0 0 | no | denied / denied |
| Actual process exit before decision | 1 1 2 1 0 0 | no | denied / denied |
| SEND closed after decision | 1 1 2 1 1 0 | yes | denied / denied |
| Custody lost after decision | 1 1 2 1 1 0 | yes | denied / denied |

**16 cold boots, four eligible and 12 denied.** Zero network pages, tables, indices, contexts, routes, IRQs, deposits, MAC mappings or words read. The empty domain stays in the registry. Checks cover the active RAM neighbor SID 24/DID 3, its translations, route, page and service frames. No PC storage was used. The shared unit has an active neighbor even when the network domain is empty. No physical cycle, detachment, arming, traffic or release took place.

**Two separate historical checks** at 384 MiB used another kernel, the reserved v3 profile, 258 pages for TGP and 259 for ALX, five tables and intercepted reads. Both remained eligible on that path with zero publication and no release. The reserved receipt was rejected as cold input in host tests. The 4,516 trace mutations per host ISA ran offline.

## First useful action for each PC

Keep the [historical records](../v025-gestion-p25/README.en.md) separate. Diagnostics can first observe their own entry under Boot Services. The [A8 loader hook](../../../boot/preparation-a8/limine.patch) follows GOP selection. After `boot_id`, the BSP still runs `admission_a8::capturer` with `capturer_avec_gel(None)`. If earlier checks succeed, `relever_avec_titre(None)` blocks the first MAC read. Live exposes no channel for this provider. The passive image `e61efb0e` retains its original scope.

1. **Dynabook I219-V13, 00:1f.6.** P25-1-D recorded command `0x0006`. P25-2-D is truncated. P25-2B-D records GET A117 on H61 without proof of termination. All 40 paths remain denied on unresolved aliases. First seek verifiable coverage from the platform integrator for the unit shared with NVMe, all initiators and aliases, ME/SMM and resume, from before exposure. Once a provider is identified and separately approved, connect that scope to group checks and PI/GCD freeze before capture. Reject any alias gap, break or NVMe custody change without resetting the unit.
2. **MSI E2400, 03:00.0.** P25-1-M recorded `0x0007`. P25-2-M keeps A234 and A335 on H32 distinct from H23. All 30 paths remain denied on aliases and the GM107 veto stands. Require equally early custody on local and bidirectional DMI/PEG paths. Connect decoder and alias checks to the GM107 exclusions and continuity of the separate AHCI lease. Unexplained routing, unmasked INTx or possible interference must block takeover.

Both P25-1 samples permitted bus mastering and left INTx unmasked on those specific boots. Later observations cannot recover early history. The platform must supply a live, independent, authenticated channel bound to that boot. The manager must then demonstrate exclusive page transfer, end of use and all five protections. Integrating real inputs depends on that interface. No evidence establishes platform impossibility. Taking the device without frames and later enabling traffic require separate decisions.
