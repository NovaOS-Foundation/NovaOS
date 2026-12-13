# v0.25.0 · NVMe observation bound to the final PCI inventory result

13 December 2026 · [Français](README.md) · [Recipe, revisions and evidence](reproduire.md)

**Dynabook I219-V13 and MSI E2400.** Physical takeover has never been tested on either PC. Software admission requirements remain unmet. Hardware feasibility is undetermined. The reported passive checks on `e61efb0e` were separate.

## I219 decision

**One enumeration can supply the observations needed for the geometry check.** In the assembled tree, `novaOS/kernel/src/admission_a8.rs:415` already calls `obs.recenser(h)` when the bridge is verified and origin records exist. The ordinary path does not export the new view. The host-only integration runs the shared enumerator against synthetic pages. Development requires no new capture from the laptop. Whether this consumer would successfully complete an enumeration on the actual Dynabook remains untested.

| Question | Evidence | Consequence |
|---|---|---|
| What is missing from record 5725? | The first address with no individual result is `0000:00:01.0`. Child `0000:58:00.0`, bridge `0000:00:1d.0` and the 16 KiB BAR0 agree locally. | Replay stops at `Parcours`. The historical totals of 21 functions, four units and 8,857 removals cannot establish an individual visit. No other acquisition was joined. |
| What does the pass produce? | Individual outcomes, checked ancestry, corroborated geometry and an accepted inventory result tied together. These visits do not contain the PI index. The [PI call context](../v025-projection-nvme/README.en.md) is a separate record. | An observed absence differs from an unvisited function, an uncertain result and an error. Only a complete pass can submit the record. |
| What does the available supervisor lack? | In `nvme-lab`, `physical_dma.rs::Attribution::du_domaine` leaves `titres`, `preuve_bar` and `origine` absent. `vtd_lab::Engine::emprunter_nvme` supplies no controller interrupt route. | The model’s 8 KiB CPU prefix cannot establish page ownership over the 16 KiB PCI BAR. Missing current storage yields `SansAffectation` after the geometry check. The lab domain alone lacks independent ownership coverage. |
| Who can establish continuous protection? | No available evidence identifies an authenticated custodian for both I219 and NVMe before the shared unit’s first exposure. | The platform or its monitor must maintain and corroborate protection through return. The resource manager must prove exclusive delegation of the Ethernet child, the lifetime of page assignments and the end or exclusion of competing uses including ME/SMM. |

**First condition to resolve.** Obtain the platform provider’s contract and evidence for the entire I219 and NVMe scope including aliases. The transition must preserve verifiable continuity including any incidents. No identified local source can establish earlier protection retrospectively. Further projections of the same records cannot change that.

**First conditional integration.** A native supervisor already holding the NVMe controller would need to lend the unit, domain, function, aliases, owner, generation and verified interrupt route. The resource manager would need to supply page assignments covering the whole BAR and an independent assignment record for the same period. Consume them in `Superviseur::observer` before forming a reference, then revalidate through return. The exit test requires one preparation on complete matching evidence and rejection on a missing page, route, epoch or continuity interval. The test registry represents this sequence. `natif::installer` does not provide this NVMe input. Its `010000h` branch does not admit `010802h`. No new installer or rights. MSI still needs evidence for aliases, local and DMI/PEG paths, GM107 non-interference, INTx and AHCI continuity.

## Executed path

1. The [host harness](../../../boot/preparation-a8/passe_nvme.rs) supplies memory pages to the shared mapper. In NovaKernel `memory/mmio_passif.rs`, `Observation::parcourir` reserves an entry before mapping. It defaults to error. The visit outcome is recorded after confirmed removal, checking the counter and any uncertainty. The journal grows with checked reservations, independently of Dynabook visit counts. It retains addresses, outcomes and one candidate view during the pass.
2. `recenser_nvme` calls `recenser` once. `inventorier_cpu` remembers the first rejection, rechecks the decoder and compares available earlier inventories. The final veto and uncertainty checks precede the callback. Parent bridges require corroborated visits. An opaque key and view belong to this invocation. Dropping the guard consumes the candidate even on abandonment.
3. The [handoff consumer](../../../tests/vtd_natif/passe_froide.rs) consumes the pair at entry. `Attribution::examiner_passe` verifies their association and calls `examiner_bilan`, shared with the earlier replay path `examiner_parcours`. The new path never calls a second bus reader. The [projection](../../../boot/preparation-a8/ressources_natives.rs) and [PCI tree](../../../boot/preparation-a8/arbre_pci.rs) check the BAR and its windows from retained words.
4. The [represented supervisor](../../../tests/vtd_natif/nvme_froid.rs) lends its current state again at the three remaining [handoff boundaries](../../../tests/vtd_natif/relais_dynabook.rs). Period, page ownership and interrupt route are separate test inputs. Neither the callback nor local agreement grants hardware authority. Installation and barriers are represented. The physical takeover function is never called.

## Checks on each host architecture

| Case | Observation |
|---|---|
| Conforme | Four functions present, 224 observed absences. Three additional bridge checks bring the totals to 231 insertions and 231 removals. One callback, one consumption, four observations. Preparation, comparison, decision and return each reached once, storage intact. |
| SansStockage, Aval | Complete geometry, current storage reference absent. The second topology traverses one bridge and two buses with 484 visits and 487 removals. No preparation. |
| Etrangere, Reentree | Crossed key from two distinct calls with equal contents, or re-entry during the borrow. No effect. The crossed case reports the first pass only. |
| Abandon, Tardif | A second request after abandonment fails. A decoder change after the last function removal fails the final bridge check. Restoring the word on the copy does not reinstate the pass. Zero reads on retry in both cases. |
| Retrait, Epuise | A failed removal after the NVMe visit leaves seven insertions, six removals, uncertainty and an occupied synthetic window. Injected exhaustion before that address leaves six insertions and six removals. Neither lends a view. |
| Incertain, Absente, Manquante | Uncertain corroboration, address 32 observed absent, address 25 skipped on a single-function slot. Three distinct outcomes. |
| Veto, Instable | Negative veto injected between inventory and final decision, or command word changed since a separate reference pass. Neither invokes the callback. Historical GM107 checks run separately. |

**Preflight incident.** After the nominal case, the new missing-reference case skipped its own setup and inherited an occupied `UNITES` registry. The original assertion stopped the ARM64 test. Each handoff case now starts in an independent context. Only the reference supplied to the consumer is omitted. The storage holder remains checked on rejection. The initial result is retained in `pre1.log`. The fix precedes the first commit of the harness. The [independent reader](../../../tests/vtd_natif/passe_nvme.py) verifies the sequence and rejects 34 mutations, including identical alterations on both architectures. [R05 checks](../../../tests/vtd_natif/projection_r05.py) remain separate.

**Test selection.** The first assembly `e8231e13` with NovaKernel `157b7bc1` passed the tests. Type checking `ethernet-oem-froid-ram` produced eight additional warnings. Rust checked the private `emprunt_nvme` name in the same attribute as the target condition even when that condition was false. Seven sites were in `mmio_passif.rs`, one in `ressources_natives.rs`. The corrected candidate selects Darwin tests before evaluating the private condition. The recipe treats these warnings as errors for the closed profile. The reader also checks their absence from all four final logs.
