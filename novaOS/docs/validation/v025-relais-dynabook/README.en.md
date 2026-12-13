# Dynabook · From prior scope to the holder’s return check

13 December 2026 · [Français](README.md) · [Recipe and evidence](reproduire.md)

**Dynabook TECRA A50-J, I219-V13 remains closed even for a no-frame takeover.** The host path can now check a root change without predicting the new root before installation. Both successful runs rely on continuous protection explicitly supplied by the test. The PC still lacks an identified [source of prior protection](../v025-garde-dynabook/README.en.md). MSI also remains closed.

## Executed path

The [integration](../../../tests/vtd_natif/relais_dynabook.rs) exercises NovaKernel `4589d816`, file `novaOS/kernel/src/hardware/physical_dma.rs`. The new transition is private to the host test build. Identities, inventories, commands, history and continuity measurements are synthetic.

1. **Before installation.** `Avant::verifier` (L1007) consumes the single-use input. `Releve::avant_installation` (L1923) compares the transferor's declaration, the observation and a separate reference scope using `Inventaire::perimetre_froid`. Order is immaterial. Functions, owners, classes, aliases, IRQ sources, reservations and unit scope matter. Only the target may still lack a DID. There is no prospective DMA reservation for a future Child.
2. **Entry state.** `Entree::verifier_etat` (L789) checks matching Command samples per function with BME clear, stable profile and idle state. The [projection](../../../tests/vtd_natif/remise_fermee.py) uses the private body of `diagnostic-5u/garde.rs::repos`. Virgin entry requires zero RTADDR and GSTS. Dormant entry requires a known owner, a maintained nonzero aligned root and RTPS alone. An active PMR fails this check. No command changes PMR. Bridges and reservations still preclude a new root.
3. **Transition.** The fixture then sets up the protected registry in RAM. The joined path never invokes `natif::installer`, `reprise_native::reprendre` or barrier programming. `Avant::proteger` (L1056) uses a second acquisition of functions, classes and owners in the registry. It requires matching sets and separate overlap evidence for both exact bindings including their digests. Over [4,8) the new protection is declared effective at 5 and the previous one ends at 7. A mere boundary touch at 7 fails. Evidence must cover both ends, the same boot, unit, manager, period and neighbour.
4. **Continuous monitoring.** `Chronique` retains its original binding. Four intervals ending at 4 are followed by [4,8), [8,9) and [9,10). Each extension checks the protected binding and four fresh items. NVMe measurements cover [0,4), [0,8), [0,9) and [0,10) separately. The four NVMe references and the overlap reference cannot be reused, including as journal items. Their number follows from the protocol boundaries. The original journal quota remains. The decisions have no test counters.
5. **Decision and return.** Only the sealed transition permits `Prise::confronter_partage` (L1975) with an initial journal binding different from the protected one. Without that transition the original rule applies. A refusal has no fallback. The [host holder](../../../tests/vtd_natif/reservation_ipc.rs) uses the projected table and SEND right. The integration checks the empty domain, DIDs, held and observed root, scope, profile and neighbour under `UNITES` before binding, before decision and on return. `Suivi::decider` calls `Confronte::controler` (L2535) and then `natif::precontroler_oem_ferme` under its own guard. Session and journal checks remain outside this lock. The test owns the session exclusively and freezes its pages. After the manager rechecks its freeze, the session, registry and final interval are still required. An earlier successful decision alone is insufficient.

## Acceptance per architecture

| Boundary | Successes | First refusals |
|---|---:|---|
| Preparation | 17 of 22 | 5. Missing source, alias, dormant root owner, coverage or initial NVMe continuity |
| Protected comparison | 9 of 17 | 8. Missing overlap, boundaries merely touch, start or end gap, class change, wrong pair, reused evidence or remembered break |
| Empty domain and decision | 6 of 9 | 3. DID mismatch or debt at the first registry check, Child exit before decision |
| Return | 2 of 6 | 4. Changed binding, reused journal reference, NVMe incident or revoked SEND |
| Completed | virgin and maintained dormant | No authority to take over or return resources |

[Independent assertions](../../../tests/vtd_natif/contre_relais.rs) check the earliest reason and all four boundaries. Repeated consumption and reissue fail. Page and registry equality is checked after fixture creation. The RAM neighbour at SID 24, DID 3, vector 51h routed to destination 3 retains its context and buffer. The BAR base is read back. The test supplies its 16 KiB extent and the continuity observations. Synthetic SIDs 8, 16 and 24 are local to the fixture. No new NVMe command, MAC read, network publication, activation, return of resources or Ring 3 execution.

## Platform consequences

The [private replay](../../../tests/vtd_natif/perimetre_dynabook.rs) keeps R05 and DMAR separate. Four units and 21 functions, including 18 on FED91000h with 10 BME enabled, two IRQ sources and zero RMRRs there. The first refusal is `source de perimetre absente`. No owner was filled in. Bridges 00:1c.0 and 00:1d.0 separately block `racine_neuve_possible`. The 5U bridge rejection uses only fictional inputs. MSI E2400 retains all 30 alias refusals and the GM107 veto. This NVMe path does not qualify AHCI or DMI/PEG.

**Next local integration.** Check the complete NVMe BAR assignment, extent and storage owner against the supervisor's held resources before any installer call. Reuse the descriptive part of `remise_plateforme::partage::voisin::Suivi::attribue` (L589–619) without inventing the network lease required by the active path. On the existing cold check, the same BAR base with a foreign last page or replaced generation must stop before freeze, and the consistent neighbour must stay unchanged. `natif::installer` (L543–547) admits 010000h as a storage target and does not handle NVMe 010802h or AHCI 010601h at this entry. Preserving existing storage requires binding to its own supervisor. Admitting another class or a new root behind bridges would need a separate decision.

**External prerequisites.** A platform or authenticated monitor must be responsible before first exposure and corroborate protection and overlap, control of all functions and sources, NVMe continuity and draining through return. Exclusive PI/GCD child title for all 32 BAR0 pages, termination of Boot uses and exclusion of persistent agents including ME/SMM are also required. The model establishes neither authenticity nor availability of this evidence. Hardware impossibility remains unproven. A8 closed, Live and PMR unchanged, physical mandate 3 untouched.
