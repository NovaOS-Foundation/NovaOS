# Storage PCI assignment and the first traffic-free I219 handover

13 December 2026 · [Français](README.md) · [Live path](parcours.en.md) · [Revisions and reproduction](reproduire.md)

**Dynabook TECRA A50-J I219-V13 — physical handover untested. Software admission conditions unmet. Hardware feasibility undetermined.**

The supervisor can now check the NVMe neighbour’s BAR0 against a complete PCI pass independent of its reservation. On the host, with valid grants and a matching assignment, the first rejection advances from `SansAffectation` to `Origine`. Live still lacks the storage owner to supply this evidence. No active image was built.

## How the evidence reaches the supervisor

| Step | What is checked | Limit |
|---|---|---|
| `Observation::recenser_stockage` | The current inventory records visits after unmapping, requires a unique terminal NVMe function and waits for the full result, stability checks and final veto. | A missing visit, uncertain removal or late error prevents the borrow. No second pass. |
| `PasseNvme::projeter` | The callback key binds `corroborer`, `Registre::rapprocher` and `arbre_pci::chemin` to the same visits. The checks cover identity, all six PCI words, the full BAR0 range, ancestry and bus and CPU windows. | This path requires matching bus and CPU addresses with zero translation. Physical slot zero supplies no PI index. |
| `recenser_avec_stockage` and `PreuveBar::confronter` | The reservation is borrowed before the pass. The code checks manager and tracker identity, reservation number, boot, unit, DID, owner, generation and extent using the 5U rules. It checks again on return. | Geometry cannot create a grant. A callback that skips validation fails. Re-entry or substitution invalidates the proof even if the original values reappear. |
| `observer_avec` → `Constat::dossier` → `examiner` | The domain borrow supplies lease data and any grants. The callback separately supplies assignment evidence. | The short boot identifier cannot prove prior custody. The route still needs verification after origin. |

Journal storage scales with actual visits and bridge depth. The large view stays off the BSP stack. Allocation failure for this optional record blocks corroboration. The existing passive diagnostic remains available if its own checks pass. An uncertain page removal fails the pass itself. No additional physical read, mapping extension or device assignment.

## Execution boundaries

- **Darwin ARM64 and x86_64 under Rosetta.** The shared functions ran together on the existing test bus with a model domain and separate test grants. A 64-bit BAR at `0xc000000000` spans 16 KiB, with 8 KiB of CPU views. Four regressions cover the pass without storage, rejection priority, revocation and mandatory checks on return. Rust rejects a borrow escaping the callback with E0521.
- **Bare-metal x86_64 Live, build only.** With inventory origins and an accepted bridge, `capturer_avec_gel(None)` calls `recenser_sans_stockage`. Geometry checking ends inside the pass. No storage reference leaves the diagnostic. This profile excludes `nvme_domain.rs`.
- **Q35 guest, existing `nvme-registre-lab` profile.** The guest runs the domain, reservation and `observer` without Live inventory. Its decision remains `TitresAbsents`. The two endpoints compile in separate native profiles. No native caller joins them. The two boots below cover storage service behaviour.

| Host input | First result |
|---|---|
| Missing DID | `Domaine` |
| Missing or invalid grants even with mismatched geometry | `TitresAbsents` or `TitresInvalides` |
| Valid grants alone | `SansAffectation` |
| Wrong extent or identity at the consumer, substitution or re-entry during callback | `AffectationInvalide` and rejection of the borrow |
| Wrong high word, veto, unmap failure, exhaustion or late error before callback | Consumer never called |
| Matching pass and grants | `Origine`, no transfer |

## Qualification and regression

At `a4c325e3`, each ISA passed 551 test executions covering 275 distinct names with 92 expected compile rejections. Eleven ignored occurrences belong to four tests requiring separate private fixtures. Independent checks of existing records reproduced 40 Dynabook and 30 MSI rejections, including the GM107 veto. All 48 selectors remain intact.

At that revision, strict checking of `ethernet-oem-froid-ram` caught the host-only selector `emprunt_nvme` in a shared expression in `ressources_natives.rs`. Fix `6f730baa` selects the declared `nvme-lab` feature for Darwin tests. The affected profile retains `-Dunexpected_cfgs`. [The reader](relire.py) requires evidence of the original error and subsequent success. The fix passed 61 tests and two targeted checks per ISA, with 16 expected compile rejections per ISA, eight profile type checks and 68 exclusions. Both revisions produced passive `photo-decodeurs` and `live-admission-a8` ELF files. Corrected stripped Live SHA-256 `eda86603d0466723bbb9055657bf049f5717aded207f6be1da4a2b4b8e3654b9`.

| Q35 at `a4c325e3`, 256 MiB, two vCPUs, no NIC | Admin commands | READ | Bytes read | Client deliveries | End |
|---|---:|---:|---:|---:|---|
| Read | 16 | 6 | 10,240 | 6 | Epochs 1 and 2 retired |
| Retirement | 6 | 1 | 512 | 0 | One completion, quarantined without reuse |

The four actors, commands and data match the [previous run](../v025-attribution-stockage/README.en.md). No WRITE or FLUSH. Readers rejected 90 and 43 offline mutations. Both boots used the same inactive store copy under lock. PK, KEK, db, dbx and originals were checked before and after each boot. Copy removed and lock released.

The fix affects a file outside the NVMe profile. Building under different paths changed 605,677 bytes of read-only data in the stripped ELF. Section comparison excludes `.bss` with no file content. A clean Cargo rebuild under identical paths yielded byte-for-byte identical files. Kernel SHA-256 `ccc728c8e0f51d3de5204c2f164d15af8e7c32918fb224b0f5e35e78a5a6fc6f`, loaded ELF `2cc40caaff5a385722f3e38f8b4d331e9f26736aa290b22350274f92f1bcf542`. No additional boot for the fix. Guest resources and the two authorised scenarios stayed the same, so other memory sizes and coexistence runs were omitted.

## Decision for the Dynabook

The traffic-free handover can in principle retain the existing NVMe owner if it can demonstrate continuous protection of its domain, resources, IRQs and read integrity through return. The contract does not require starting a second driver. An idle device proves too little. The separate network lease path still requires its retirement reads.

The [next decision](parcours.en.md) concerns a revocable borrow from the already protected owner, checking its contexts and routes against `UNITES` before `Port::lier` and through return. Unknown contexts, foreign routes and epoch loss must fail before MAC access. Avoid reinstalling storage behind the bridge. The platform or its monitor must still corroborate custody starting before first exposure, including ME/SMM. The PI/GCD manager must delegate the I219 child and all 32 BAR0 pages. Delivery after EFI services exit requires an earlier guarantee that remains in force.

**MSI GE62 E2400 — physical handover untested. Software admission conditions unmet. Hardware feasibility undetermined.** AHCI, aliases, DMI/PEG, INTx and GM107 remain separate.

## Traceability

Three assemblies of 9,412 files each were verified. Only the NovaKernel lock changed among nine. [Revisions and checks](reproduire.md) separate baseline, measured products and fix. Private archive `v025-affectation-stockage-1312` holds 94 entries, 5,116 KiB, including both matching reports and the compile counterexample. Peak observed working space was 8,288,580 KiB. All three assemblies, five preliminary builds and six media or ESPs were checked before removing only this campaign’s working directory. Earlier archives remain intact.
