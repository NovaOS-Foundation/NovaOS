# NovaOS v0.25.0 · Ethernet and storage CPU mappings

13 December 2026 · [Français](README.md) · [Recipe and revisions](reproduire.md) · [Offline reader](relire.py)

**The TGP cold path now checks both complete PCI reservations and all four requested leaves before preparation and at every subsequent boundary through return.** The result covers the Darwin model at `c25b3f9a`. This extra veto grants no I219 title. ALX retains its own storage constraints.

| Platform | Status on 13 December 2026 |
|---|---|
| Dynabook TECRA A50-J, I219-V13 | Physical takeover untested. Software admission conditions unmet. Hardware feasibility undetermined. |
| MSI GE62, E2400 | Physical takeover untested. Software admission conditions unmet. Hardware feasibility undetermined. The GM107 veto stands. |

The passive checks on `e61efb0e` belong to that product. Live is unchanged. A8 remains closed. Physical mandate 3 has not started.

## Executed path

1. NovaDrivers owns device selection and all offsets in `novaOS/user/ethernet-pci/lecture_bornee.rs`. `Mac::vue` and the test method `vue_cpu` share `verifier_pages`. The former preserves the order and frequency of callbacks. The latter checks all offsets, physical addresses and virtual addresses before any callback. If the second offset is wrong, the historical path has already checked the first leaf. The new path checks none.
2. In NovaKernel, `pci_inventory/lab_resources.rs` uses `inscrire` to arbitrate entire PCI memory ranges. `RegistreVues::verifier` retains the model’s descriptions and occupied ranges. Each borrow refers to one entry and its originating registry. The parent window must contain the entire BAR. Physical BAR0 indexing is independent of route indices and resource list positions. Bus and CPU physical bases are checked separately. This profile rejects any nonzero translation. A separate driver calculation test uses distinct bases.
3. In `physical_dma.rs`, `Avant::verifier` selects the path before preparation. `PeriodeSuivie::couvrir` retains all earlier vetoes. The handoff supplies PCI child, BAR and root window. The [host supervisor](../../../tests/vtd_natif/nvme_froid.rs) supplies identity, decoder window and tenure in the same borrow. Comparison runs after releasing `UNITES`. Missing evidence cannot switch the selected path to the historical branch.
4. `vues::Suivi::verifier` checks width, registry identity, assignment and virtual bases throughout the sequence. `separer` checks bounds, alignment, uniqueness, order and collisions among the requested virtual pages. The two-page NVMe prefix follows the existing supervisor profile. Its virtual base comes from `Bar::va(0)`. The model supplies the Ethernet virtual base. Its leaves must match a separate table and the base must remain stable at all four boundaries.
5. The [Darwin projection](../../../tests/vtd_natif/remise_fermee.py) uses the body of `memory::vue_io_exacte`, arena limits and x86 `leaf` and `matches`. The kernel heap borrow is redirected to an independent per-test descriptor table. UC cache selection is modeled. Hardware A/D bits may vary. A wrong physical address, missing leaf, wrong permissions or wrong cache attributes blocks progress. There was no PAT read or device mapping operation. Native `prendre_et_rendre_oem_ferme` still calls `Mac::vue(..., crate::memory::vue_io_exacte)`. It was never invoked.

Registry capacity follows the supplied assignments. Exhaustion returns an error. Plans remain borrowed. No device page is allocated during these checks. Six possible indices follow from the endpoint PCI header. The 4 KiB page size and two UC pages are requirements of this model. They do not determine the PCI extent.

## Geometry and results

| Model | Reservation and requested leaves | Result |
|---|---|---|
| TGP | 128 KiB at `0x80000000`, offsets `0` and `0x5000` only | A distinct NVMe neighbor passes. A 4 KiB claim at `+0x1000` in the gap fails. |
| NVMe | 16 KiB at `0x90000000`, first 8 KiB only | A claim on the unmapped page at `+0x3000` fails. |
| ALX | Offset `+0x1000` only | Both driver paths agree on six descriptors. Class `010601h` AHCI is rejected as a `010802h` NVMe input. No NVMe handoff is attributed to the MSI. |

[The tests](../../../tests/vtd_natif/vues_voisines.rs) separate PCI conflicts from virtual aliasing. An aligned NVMe BAR at `0x80008000` overlaps the TGP BAR even though the proposed pages are disjoint. At `0x80020000` the two BARs are adjacent and the registry accepts them. Distinct virtual pages can occupy the gap between the TGP leaves while the corresponding PCI interval stays reserved. Single-page conflicts use an aligned fictitious third claimant. Moving a 16 KiB BAR by one page would first violate its own alignment. A separate negative test aliases the second virtual leaf of each device despite disjoint BARs.

| First refusal | Per ISA | Examples |
|---|---:|---|
| Entry | 22 | Parent, function, index, width, provenance, extra or missing page, offset, translation, alias, descriptor, title or reference |
| Modeled transition | 1 | Missing view |
| Decision | 1 | Missing view |
| Return | 9 | Replaced registry, lost leaf, virtual base, suffix, route or SEND |
| Completed return | 1 success | Four observations, four leaves per boundary, sixteen descriptor reads |

Across 34 paths per ISA there were 63 observations, 162 callbacks, 157 descriptor reads and 12, 11, 10 and 1 completed stages respectively. Five callback vetoes stopped the corresponding reads. The test also checks domain state, the neighbor and its resources. No physical takeover, publication or traffic was attempted. Matching views at these boundaries cannot establish continuous firmware custody.

## Acceptance

- Darwin ARM64 and x86_64 under Rosetta each passed 78 tests in the extended selection including 8 new tests, with 16 expected compile failures. The two private cases requiring `perimetre_dynabook.py` and `projection_r05.py` were excluded. No new collection. Counts from overlapping suites are reported separately.
- Per ISA, 70 alias tests, 53 registry tests, 44 borrow tests, 20 cold tests, 1 continuity test, 62 reservation tests, 70 cooperation tests, 25 5U tests, 18 inventory tests both with and without the registry. Archived inputs retained 40 and 30 software refusals. The ABI has 48 selectors. There were 13 cold and 10 registry exclusions. Five x86_64 consumers were type-checked. Warnings from the five type checks and the NVMe build match the previous logs, including unused items and deprecated `fetch_update`.
- A development version of the reader mutated a matching `bornes` field in an earlier NVMe assignment trace. The reader now isolates the selected trace before each mutation. `contre-exemple-lecteur` preserves this case. Eight targeted mutations were rejected per ISA. No prior product commit was affected.
- [The ELF comparison](comparer.py) found the same 1,298,212 bytes of `.text` and the same four READ actors (manager, driver, block and client) in both products. The complete ELF files differ. All 713,548 changed bytes in `.rodata` belong to four copies of `storage-media.bin`, the shell and seven utilities. `sched/process/ipc/nvme_port.rs::nvme_group` only selects `storage-media.bin` for modes starting at `profile::INIT`. This comparison locates the differences. Their cause and the behavior of other selections remain outside this result. No new boot, OVMF copy or bench lock. The 384 MiB and 4, 16, 32, 64 and 128 GiB points were omitted as the guest rule and NVMe geometry are unchanged. The four series delivered in [eea73837](../v025-alias-nvme/README.en.md) were checked offline against their own product revision `cdc0bfe1`. They alone establish 30 administrative commands and 7 READs, with no WRITE or FLUSH. All 12 Ethernet reference refusals across 4 leases remain historical.

## Next integration point

A future isolated Q35 profile could join the two descriptions in `sched/process/nvme.rs::exercise`, immediately after `test.verifier(domain, "prepare", plage.1)?` (line 578) and before `Controller::prepare` (line 626). At that point `domain.prepare(pid)` and `Suivi::ouvrir` have bound the process, epoch and resources. Borrow `Domain::registre_nvme` and `Domain::emprunter_voisin` from that domain and compare the two aliases held by `Bar` with a private Ethernet test plan. Only the descriptive predicates should cross into the guest. The Darwin table and synthetic titles must stay outside.

A useful acceptance condition is the same owner and epoch at preparation, active and pre-close checks, no usable view after confirmed removal or quarantine, conflict refusal without another device access, unchanged reads and unchanged `Dossier::exiger`. The geometry result should remain observable when the full Ethernet reference is unavailable. This requires no activation.

The selected Q35 has no NIC, I219-V13 or Dynabook topology. It cannot provide PI/GCD delegation of the I219 child, complete neighbor titles, its route, NVMe continuity on the shared unit or ME/SMM guarantees. The platform or its authenticated monitor would have to establish custody from before first exposure through return. A later OS observation cannot reconstruct that history.
