# v0.25.0 · Ethernet handoff on the P25 records · 13 December 2026

**No obstacle to taking control has been removed.** Three selections agree on three basic EFI relations and two binding declarations. Neither PC has evidence of terminated uses or an exclusive handoff. Two records only provide counts. One selection remains truncated. A8 stays closed. No PC operation is admissible under this mandate.

[Français](README.md) · [Per-relation results](resultats.json) · [Reproduction and evidence](reproduire.md)

## Data used by the code

The [previous reader](../../../tests/vtd_natif/plateformes_remise.py) checked digests, counts and selected lines. It already reported MSI accesses and Dynabook sharing. The [adapter](../../../tests/vtd_natif/p25_remise.py) now preserves individual entries per observation, matches them to declarations and images and runs the [Rust probe](../../../tests/vtd_natif/p25_relations.rs). It calls NovaKernel’s `cooperation::verifier_relations`, the same function used in [AGT001](../../../tests/vtd_natif/constat_agents.rs). No fabricated EFI v6 record is involved.

| PC | Before | After · first stop per record | First missing hardware prerequisite |
|---|---|---|---|
| Dynabook I219, 00:1f.6 | 43 PCI opens, graph markers, STOP and 2B summary | 1-D lacks IDs. 2-D stops at STOP. 2B-D matches the shape, then encounters three additional PCI uses. H61 has children in the wider graph. | Custody of all masters and aliases on the unit shared with NVMe, starting before exposure. |
| MSI E2400, 03:00.0 | 15 PCI opens, GET and BY_HANDLE markers, 13 storage markers | 1-M lacks IDs. 2-M matches the shape, then encounters two additional PCI uses. Path dependencies counted separately. | Same initial custody plus local and DMI/PEG coverage both ways and GM107 non-interference. |

`commun` is the Rust boolean on the **projection alone**. A null means no call. `premier` is the adapter’s first veto on the record. None of the three calls returned false on intact observations. Negative mutations are reported separately. The archives supply neither the two inventories bracketing the observation nor trusted image measurements. No measured `Agent`, `Cible`, freeze or title was created. `transfert=false` describes the offline program’s scope. The historical 40 + 30 alias refusals and the GM107 veto are separate results.

## Five independent records

H (handle), A (opening agent), B (binding), D (declared binding) and I (image) are local to a single record. Each call checks root → function, management of the function and function → PCI child with count one each, plus both binding/image pairs. Bridge management is checked separately. Declared callback locations do not measure image bytes. A numerical A/I match alone, such as A335 or A578, cannot establish a management role.

| Input | Detailed records / sum of counts N | Shape and limit |
|---|---|---|
| P25-1-D | no detail / 43 PCI total | One driver, one child, 41 remaining. One root to NIC. No attributable handles. |
| P25-2-D | 49 / 98 | H406 → H82 → H61, B172=D172 → I175 and B117=D117 → I117. Two PCI entries visible. Prefix diagnostic only. Never completed from 2B. |
| P25-2B-D | 179 / 643 | Same numerical sequence observed independently. Five PCI entries for 43 opens, including GET A139 to H61, GET A141 to H82 and BY_HANDLE A578 without a controller, N39. |
| P25-1-M | no detail / 15 PCI total | One driver, one child, 13 remaining. One root to NIC. INTx observed unmasked at this observation only. |
| P25-2-M | 53 / 164 | H219 → H32 → H6, B72=D72 → I73 and B51=D51 → I51. Four PCI entries for 15 opens. GET A234 to H32, N1, B234=D234 → I227. BY_HANDLE A335 without a controller, N12. I335 visible without a proven binding. |

**Dynabook.** The [nine 2B pages](../v025-p25-2b/resultats/README.en.md) distinguish GET A117 on H61/G18, N6, from an out-of-zone GET with unknown target and protocol, N1. Seven child edges leave H61. Fourteen children have multiple parents. Four images are shared including I162 by B137 and B162. The 94 groups summarize 1,153 rows and 263,877 opens. They overlap the detailed records and leave 129 of 1,282 rows unaccounted for. Do not sum these views. H72 and seven storage markers under the root cannot establish NVMe continuity.

**MSI.** The [133 displayed lines](../v025-p25-2/resultats/README.en.md) select part of 584 global rows. A51 has 13 TEST records on PATH on the 13 marked storage handles, N29 including 3 on boot handle H23. This establishes neither a data read nor AHCI lease continuity. Consultation does not identify its ultimate initiator, duration or end.

**Capacity.** The four v6 lists share 64 entries. There are 32 agent slots. Dictionary limits of 139 and 235 are local label bounds. The 179 detailed 2B records across protocols involve 26 agents and 82 distinct opening identifiers, 23 above 139 and 3 above 235. This scope differs from the four inventories. No clipping and no inference about on-device exhaustion. The reader retains the extra observations alongside the 3 + 2 projection. Zeros where detail is missing count supplied records only.

## Shortest path to taking and relinquishing control without traffic

1. **Local development possible now.** In NovaKernel’s `novaOS/boot/diagnostic-5u/remise_plateforme.rs`, add a shared veto based on individual uses before reduction to `Graphe::exact` in `cooperation::produire`. The current producer supplies `complet` and `dependance_demarrage`. Check transitive child dependencies, multiple parents, bindings sharing an image and unresolved consultations before `detacher`. Still require independent completeness evidence. Across the existing records, permutations must preserve reasons, dropping an entry must never allow detachment and the previous coherent case must keep its result. No extra rights.
2. **Possible future collection under separate approval.** For D, recover the external GET target, omitted records, H61 consumers and all their parents. For M, establish A335 origin, A234 usage and H23 dependencies. For both, obtain image identities and measurements, per-page PI/GCD holders and the lifecycle of uses under custody. A late snapshot cannot reconstruct initial custody.
3. **External dependency before exposure.** The firmware integrator and platform authority must establish continuous DMA/IRQ custody, aliases, routes and persistent agents for the same boot. D also requires ME/SMM and NVMe 58:00.0 coverage. M requires silicon guarantees on both DMI/PEG directions, the standing GM107 veto and a separate AHCI 00:17.0 lease. The PI/GCD manager must exclusively delegate the child. The parent window is insufficient.
4. **Later integration conditional on evidence and permission.** Live still calls `admission_a8.rs::capturer_avec_gel(None)`. Connect the legitimate producer to `Etat::transferer`, `Observation::avec_remise_mac`, then `verifier_remise_fermee` on the same reservation. A foreign or expired item must stop before the first effect. For `prendre_et_rendre_oem_ferme`, require a drained domain, SWFLAG control on TGP or ALX idle with INTx masked, zero transmissions, preserved neighbour, confirmed single return and retention on uncertainty. No physical tests were undertaken.

[Platform requirements](../v025-garanties-admission/README.en.md) · [Closed domain](../v025-remise-fermee/README.en.md) · [82574L limits](../v025-agents-efi/README.en.md)
