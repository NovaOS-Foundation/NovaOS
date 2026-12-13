# Dynabook I219 · DRHD pages during Boot · Stage 8

[Français](README.md) · [TECRA decision](decision.en.md) · [Recipe and evidence](reproduire.md)

**The “DRHD UC?” count cannot authorize access.** An MMIO page advertising both UC and WB with read protection clear contributes to the [existing count](../../../boot/dynabook-remise/pages_boot.h). The kernel rejects it with “cache EFI autre que UC seul”. Both host architectures reproduced this difference, including a test with explicit decoder inputs. A UC-only page still needs independent decoder evidence. No page was declared usable.

The original label and comment describe capability. No fault was established in the PE. The [host adapter](../../../tests/candidats_drhd/controle.rs) separates the two outcomes. LAB 6, its selection, the stage 7 medium, Live and A8 are unchanged.

## Execution boundary

1. On Darwin [passe.c](../../../tests/candidats_drhd/passe.c) invokes `nova_prequalification` with [test services](../../../boot/dynabook-remise/essai.c). The [shared body](../../../boot/dynabook-remise/diagnostiquer.inc) reaches [construire](../../../boot/dynabook-remise/inventaire.h), lines 123–130. Following both ACPI extractions and the map check, the single hook borrows the pass at `prealable` and preserves its result. It calls the original `pages_boot` on each unit over the same map and compares all five sums with the original totals.
2. The [Rust reader](../../../tests/candidats_drhd/candidats.rs) checks those descriptors synchronously. The graphics and default units, bridge, I219 and NVMe-class neighbour are synthetic. Decoder words, root, exclusions and PI facts are independent fixture inputs when supplied. Passing the same test words twice to `Decodeurs::lire` proves no hardware stability. Two units and four functions describe this fixture only.
3. The [builder](../../../tests/candidats_drhd/qualifier_drhd.py) compiles the pinned NovaKernel functions. Temporary compilation units adjust module paths and add two private test modules without changing function bodies. See NovaKernel under `novaOS/kernel/src`, `hardware/physical_dma/lecture.rs` lines 26–103 and `memory/mmio_passif.rs` lines 451 onward, 1363–1400 and 1443–1507. Independent descriptive checks reveal downstream failures. The summary order belongs to this study. No complete `encadree` traversal, physical bridge reread, hardware DRAM check or page mapping occurred.
4. The host checks the map and key again on return. After a reported loss it submits the batch twice to `lot_drhd` with a latched refusal or uncertainty and no usable bridge. The host injects 11 → 12 → 11 and an uncertain removal. No real unmap occurs. Assertions cover the removal counter, versions, present pages and reads.

## Interpreting each result

| Check | Scope |
|---|---|
| Boot | Whole aligned 4 KiB page outside the PE and declared reservations, type 11, UC capability and no RP. Effective cache mode and ownership remain unknown. |
| EFI and aperture | `description_efi` requires MMIO, no RP and UC alone in the low five cache bits. A silent map remains unknown. `aperture_efi` additionally requires a distinct unit for every page. This extra condition does not apply universally to ordinary MMIO. |
| EFI exclusion, decoder and chipset | `Attribution::carte_efi` checks exclusions. `Decodeurs::source` compares scope. Reserved type 0 requires an identified chipset decoder or the exact ECAM window for that caller alone. The mask `0x800000000000201e` must be clear. That branch does not require the UC bit. Boot and the ordinary description reject type 0. No fallback after refusal. |
| Runtime | Runtime code and data (5, 6) are excluded. For type 11 carrying Runtime, ordinary and untitled chipset paths reject it. `description_native` requires exact full descriptor base and size, zero VirtualStart, no bits outside `0x8000000000025001` and the MMIO checks. A 4 KiB claim fails for a two-page descriptor even when it targets the last page. |
| Envelope, native description, PI and exclusions | For shared Runtime MMIO, `enveloppe_drhd` requires one DRHD per page, the corresponding scope, decoder and individual 4 KiB PI record. `verifier_page`, `titre`, `efi_native`, register and RCRB exclusions are distinct. A single page description can match despite a missing PI record. The adapter independently requires the [PI producer](../../../boot/preparation-a8/apertures.rs) and reports “titre PI individuel absent” in that case. No reservation or delegation is created. |
| Method and continuity | Unknown in every row. The [Boot owner](../v025-etat-boot/README.md) would need to guarantee authorized bounded UC access, period, revocation and continuous protection from takeover. |

## Results · 13 December 2026

One targeted test per ISA ran **35 passes**. The 29 retained passes produced 58 unit rows identical on ARM64 and Rosetta. Five descriptive matches used synthetic PI records, one individual page and two shared pages in both orders. No title issued. An absent, foreign or excluded final page invalidated the entire shared envelope. Reordering descriptors or units preserved results by identity. Six passes were discarded in full. Overlap and end overflow failed before comparison, two lost their map or key and two signalled a latched loss.

The first Rust build used a non-constant `page` call in a constant. The fixture now uses `const fn`. The first reader treated a directory neighbourhood hash as provider identity. The [corrected reader](relire.py) pins each complete receipt and neighbourhood to its revision, then compares all nine providers. The official [neighbours](../../../../components/novadrivers_source.py) calculation confirms the new `novaOS/tests/candidats_drhd` directory. Full comparison of the two assemblies found only the four added test files (9,497 → 9,501). All locks are unchanged.

All inputs describing hardware are synthetic. No archived boot was joined to the test. No PE or medium rebuilt, no EFI or VM execution, no VT-d or device access. Physical takeover on Dynabook and MSI remains untested. Software admission conditions are unmet and hardware feasibility is undetermined.
