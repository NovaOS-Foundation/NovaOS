# NovaOS v0.25.0 — Checking the NVMe neighbour’s PCI assignment during cold validation

13 December 2026 · [Français](README.md) · [Recipe and evidence](reproduire.md)

**Dynabook TECRA A50-J I219-V13 — physical takeover untested. Software admission conditions unmet. Hardware feasibility undetermined.**

**MSI GE62 E2400 — physical takeover untested. Software admission conditions unmet. Hardware feasibility undetermined.**

The reported passive checks on `7fde4fa2` made no takeover attempt. All work here ran offline. Live, A8, the ABI and access rights remain unchanged.

## Change and scope

[d68d8206](../v025-titres-nvme/README.en.md) already checked page ownership up to the last page. The host bench compared the full BAR0 base, including its high word, with the admission value. The borrow still lacked a comparison with an independent resource assignment and decoder windows. A base alone carries no size or provenance.

In NovaKernel `d6e0c8ec`, `Exclusions::confronter` and the targeted `verifier_affectation_nvme` share `rapprocher_barres` in `boot/diagnostic-5u/remise_plateforme.rs`. The historical path retains its complete inventory check. The macOS entry checks one identified endpoint and one assignment. An additional memory base requires its own assignment and therefore fails this targeted check. Endpoints require six physical configuration words. The historical bridge path requires two. A 64-bit BAR uses two physical words and one PI index. The rule compares physical slot zero, both address halves, segment, RID, base and full size. It checks ordering, alignment, inclusive ends and decoder bounds without allocation. Windows must be ordered, disjoint and untranslated. One must cover the entire range. No fixed NVMe size is assumed.

In `kernel/src/hardware/physical_dma.rs`, the private host test follows this sequence.

1. `Attribution::examiner` checks the domain and page rights across the entire PCI extent. The CPU mapping may cover a smaller prefix.
2. It requires the manager's record and the origin, checking the same boot, producer, owner and generation. Equality of fixture values cannot establish authenticity.
3. It applies the 5U rule to function, six words, assignment and windows before requesting the route. Only a complete reference can proceed.
4. The [test supervisor](../../../tests/vtd_natif/nvme_froid.rs) reads the six words from the RAM domain’s PCI page. The local domain moves into the protected registry. Later reads copy scalars under `UNITES` and release the lock before comparison. Validation repeats at entry, transition, decision and return. `PeriodeSuivie::couvrir` keeps continuity checks and `Detention::confronter`. Four observations cannot establish uninterrupted physical custody.

The relay uses test SID 24. The separate [Q35 profile fixture](../../../tests/vtd_natif/titres_nvme.rs) runs on the host with SID 48, an 8 KiB CPU mapping and a 16 KiB PCI extent. The manager and period supplements exist in test fixtures only. The actual `nvme_domain::Domain` borrow lacks independent page rights, a manager record, period provenance and a complete NVMe route. `Attribution::du_domaine` preserves these unknowns. No test value supplements the actual domain.

## Per-architecture results

| Input | Darwin ARM64 and x86_64 under Rosetta |
|---|---|
| [28 relay paths](../../../tests/vtd_natif/affectation_nvme.rs) | 79 supervisor calls. Six complete returns for the consistent case, a 64-bit encoding on a copy and an adjacent window. Eleven refusals before preparation and eleven at return. No retry. |
| Reasons at each targeted boundary | One missing record, seven invalid assignments, two period mismatches and one missing route. The two titles still cover all four pages. |
| Effect of refusal | At entry, one call and zero preparations. At return, four calls, one preparation, one comparison, one decision and zero accepted returns. Neighbour state is checked after transition. |
| Isolated copies | Changing producer, owner, PCI length, translation or an additional base is rejected. The last address is accepted at both 32 and 64 bits. Overflow is rejected. Moving the same base from BAR0 to BAR2 fails. |
| [Page rights and provenance](../../../tests/vtd_natif/emprunt_nvme.rs) | Missing assignment and missing origin have distinct outcomes. Three complete lists reach the missing route check. All 136 valid partitions across 16 and 32 KiB and 136 last-page omissions keep their results. |

The [reader](relire.py) checks the exact reason and how far the path progressed. The main test registry keeps a 32-bit BAR. Word mutations use copies. No transfer, storage command or physical experiment followed.

## Dynabook priority and the next producer

The [R05 reader](r05.py) verifies the provenance of record 5725 and compares EFI and native PCI words within this record alone. Child `GetBarAttributes` PI index zero maps to physical offset 16. The 64-bit NVMe BAR0 spans 16 KiB. [Compiled 5U checks](r05.rs) recover the base and verify containment in one of three root memory windows and one bridge window. Removing the covering window at either level on a copy causes two refusals. The 64-bit integer representation implies no unit width. The label `admission=absente` describes the input. This record supplies no current storage reference or authority. The separate R05/DMAR check retains `source de perimetre absente` and keeps the two acquisitions separate.

| Stage | Available input and potential output |
|---|---|
| First local producer | [nova_inventaire](../../../boot/preparation-a8/inventaire.h) calls [nova_ressources then nova_barres](../../../boot/preparation-a8/ressources_mmio.h). PCI words, the parent path, PI response and root and bridge windows describe the assignment. The complete annex preserves CPU and bus addresses, length, function, source, role and offset. |
| First reusable comparison | [rapport::lire](../../../boot/preparation-a8/rapport.rs) passes the records to [natives::Registre::lire](../../../boot/preparation-a8/ressources_natives.rs). In NovaKernel, `admission_a8.rs` invokes `Observation::recenser` and then `parcourir` in `memory/mmio_passif.rs`. After reading the function and unmapping the page, `natives::corroborer` invokes `Registre::rapprocher`. The view holds the words and the register holds the extents. The summary does not carry the full set to the supervisor. |
| Next useful implementation | After this comparison succeeds, expose a private borrowed view of the words, function, BAR and windows with provenance, reusing the hierarchy from [arbre_pci::chemin](../../../boot/preparation-a8/arbre_pci.rs). Require a validated full traversal, neighbour and period before use. Replay R05 geometry offline, reject omissions and parent changes. Missing current storage evidence must still block the reference. |

This work can proceed outside Live. Local software can produce a descriptive view. `nvme_domain::Bar::admitted` remains Q35-specific. No usable source of pre-exposure custody appears in the records. The platform or its authenticated monitor must corroborate the boot, shared unit scope and aliases, non-interference by persistent agents and NVMe continuity through return. The resource manager must prove exclusive handoff of the child’s pages. A native supervisor must supply the current owner, generation, domain, page rights and route. Later snapshots cannot establish earlier custody.

MSI still lacks proven aliases, DMI/PEG paths, GM107 non-interference, INTx masking and AHCI continuity. The 40 and 30 refusals are software results on archived dossiers.
