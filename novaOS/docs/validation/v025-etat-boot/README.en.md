# Dynabook TECRA A50-J · I219-V13 · VT-d state before takeover · Lot 3

[Français](README.md) · [Recipe](reproduire.md) · [Independent reader](relire.py) · [Previous plan](../v025-plan-dynabook/README.en.md)

**The diagnostic now checks the DRHD pages from its own pass. Takeover remains blocked.** The screen distinguishes missing and incompatible pages. Even for candidate pages, no interface identified among this PE's inputs supplies a register snapshot under the Boot owner's responsibility. Availability on the PC remains unknown. Neither physical takeover was tested.

## From the PE to the decision

After explicit selection, identity and uniqueness checks, [the private PE](../../../boot/dynabook-remise/prequalification.c) calls `relever_plan` at line 287 while the handle list is still held. In [construire](../../../boot/dynabook-remise/inventaire.h), lines 79–157, two ACPI passes and memory map comparisons bracket the existing PCI work. No added controller calls. The [page check](../../../boot/dynabook-remise/pages_boot.h) precedes the call to `nova_preparer`, release of the borrowed inputs and reporting. The PE actually calls `nova_preparer(&instant,NULL)`. It contains no VT-d MMIO reader and returns `EFI_ABORTED` without attempting EBS, retrying, chainloading, programming devices or disabling the watchdog. The separate kernel still stops before initialization.

| Input | What the code can determine | Remaining uncertainty |
|---|---|---|
| Current DMAR and EFI paths | Units, exceptions, resolved scopes, target function and NVMe-class neighbour. Ambiguity blocks the loan | All masters, aliases and owner identity |
| Rechecked EFI map | Full aligned 4 KiB page, bounded end, unique coverage in the indexed map, outside PE and RMRR, MMIO type, UC capability and no RP. Separate missing, type, access and conflict counts | Active decoder assignment, ownership, effective UC, read method and lifetime. Other cache capabilities or Runtime may also be advertised |
| [A8 GCD collector](../../../boot/preparation-a8/ressources_mmio.h), lines 639–660 | This other collector requests a map or DXE descriptor. This PE does not call it | A descriptor alone establishes neither VT-d read permission nor an owner-bound observation |
| PCI command state | Instantaneous BME on listed functions and neighbour class on the unit | Domains, other masters, persistent users and read integrity during the lease |
| [Historical observations](../v025-faisabilite-reprise/relecture.txt), lines 1–8 | Three VER 10h units and one 40h, CAP advertising PLMR/PHMR, GSTS 40000000h on all four. RTPS alone, TES and IRES clear at the time | PMEN, limits, granularity and current state. DMAR 05h advertises IR without enabling a route |

In kernel `1125e002c50faa0c605ce2cf6ac429963b076989`, `novaOS/kernel/src/hardware/physical_dma/lecture.rs` lines 70–158, `lire` requires an identified page readable in full with UC mapping. For MMIO, `decrire` requires UC only and restricts Runtime resources. Chipset exceptions require an established decoder. The descriptive PE filter alone cannot meet this contract. The kernel is unchanged. The separate reader retains the two initial VER checks and passive revision selection of `sonder`. The full passive path also reads FSTS, RTADDR and, where supported, IQA or IRTA, outside the present scope. No table pointer was read.

## Separate object and test scope

The [reader](../../../boot/dynabook-remise/lecteur_boot.c) builds as a separate freestanding x86_64 object with no imports and no general address-based read method. Only on Darwin does the [inert service](../../../boot/dynabook-remise/essai_boot.h) supply the actual C entry path. The [contract](../../../boot/dynabook-remise/service_boot.h) borrows independent owner references in a different order from DMAR. It checks the period, map key, owner, generation, one-to-one page and segment matching, physical width, method and permitted fields. The inherited private parser budget of 32 units is checked before indexing and matches the correspondence bit mask. Exceeding it rejects the entire observation. Extend the parser budget and the tracking structure together.

The method takes a named selector and must return the exact width. It must guarantee aligned, non-destructive UC reads, no allocation, reconfiguration or reentry. The owner must preserve the references and remember any interruption even after values return to their previous state. Final values alone cannot meet that obligation. The references are checked before and after each request. The map key and contents are checked again and the loan is revalidated around the decision. Any failure discards the whole result with no retry. Even a usable snapshot carries `SANS_MANDAT`. Validity ends with the loan.

| Selectors in the isolated test | Width and condition |
|---|---|
| VER 00h, CAP 08h, ECAP 10h, GSTS 1Ch | 32, 64, 64, 32 bits. VER must agree twice before any other field. Versions 1.x, 2.x, 30h, 40h, 50h and 60h only |
| PMEN 64h | 32 bits if CAP advertises PLMR or PHMR. Stop on EPM and PRS mismatch |
| PLMBASE 68h, PLMLIMIT 6Ch, PHMBASE 70h, PHMLIMIT 78h | Low 32-bit or high 64-bit pair according to CAP and active PMEN. Supplied granularity per pair, inclusive limit, checked width and overflow. No probing writes |

Rechecks run in reverse order. Equal samples cannot establish continuity. See [Intel sources and caveats](../v025-faisabilite-reprise/sources.md), I5 §11.4 and [PMR coverage](../v025-faisabilite-reprise/README.en.md). Two documented VER/CAP/ECAP/GSTS tuples are used in a **synthetic two-unit test**. All PMEN values and limits are fictional, including zero. No PC boots are combined.

| Two-unit outcome | [Shared plan](../../../boot/dynabook-remise/preparation.h) |
|---|---|
| RTPS only, supplied zero PMEN | Study two translations and two IRQ protections under Boot |
| TES active, IRES clear | Evaluate retaining both translations and preparing both IRQ protections |
| TES and IRES active and consistent | Review both existing protections. Table contents, source validation and continuity remain unknown |
| PMR covers the PE only | Two PE coverages and zero full coverages of the Boot, Runtime and ACPI minimum. PMR supplies no IRQ route or translation |

## Decision for the first traffic-free test

1. Immediately after `pages_boot` in `construire`, request a revocable handoff of the named fields for every unit of this pass from the current Boot remapping owner. The owner must supply independent decoder references, the period, granularities and access guarantees. No such provider was identified in the protocols used here. Hardware impossibility has not been established.
2. Otherwise the minimum integration would be a read-only service controlled by that owner, with verified assignment and method for every page, revocation checks and no fallback. Hardware integration requires a separate decision. A DMAR address, GCD entry or UC capability alone cannot authorize a read. The first exit criterion is a complete snapshot of the same period as the plan, rejected on any change through return.
3. Under separate owner authority, decide whether to retain or prepare protections *before* assuming responsibility and no later than the first EBS attempt. The earlier trust assumption cannot bridge a gap. Check master and interrupt coverage, NVMe continuity and [D2 through D5](../v025-garanties-admission/README.md), including exclusive delegation, end of Boot use, ME/SMM and controller idle state. Activation remains prohibited.

## Qualification on 13 December 2026

Base `a6119d4d60dee08d2e328526bb4feb5a1b609b68`, candidate `83af3a0ae5d59b2e98c3a43ff72f5b78662d5c70`. All nine locks unchanged. The two assemblies of 9,452 and 9,458 files differ only in eleven private diagnostic files.

* Per Darwin ARM64 and Rosetta x86_64 ISA, 48 entry cases, 88 plan cases, 94 reader cases, 1,277 inert requests. Seven observations without mandate, 87 discarded including a partial result at each of 38 positions and nine field changes. Zero EBS, launch, timer or write calls. Five separate BSP cases per ISA. Identical optimized and UBSan traces. The independent reader rejected twelve mutations.
* 93 kernel exclusions including AArch64, two PE selection exclusions and three reader build exclusions. x86_64 PE entry RVA 15F0h, call at 48FDh to 1000h. Kernel ELF identical to lot 2. The 40 + 30 refusals, GM107 veto, 48 selectors and Live results are historical replays. No new Live test. A8 remains closed and e61efb0e is preserved.
* First failure saved in `premier`. The test looked for “garde NVMe” while the screen says “Garde DMA/IRQ et NVMe”. Only the expected text changed. No protection verdict changed.
* No EFI execution, VM, PC, USB, boot image, storage command, MAC access, transfer, DMA/IRQ publication or traffic. Neither physical takeover was tested. Software admission conditions are unmet and hardware feasibility is undetermined.
* Private evidence in `OS-archives/v025-etat-boot-1312`, 29 records, manifest SHA-256 `7430ff806424f7aae7677e3689a1cd4a83d5e218f46fd4022b3e24f280702300`. Observed peak 1.74 GiB. Cleanup verified after checking dependencies. New evidence occupies 1,124 KiB, total archives 89.02 GiB. The overall change cannot be attributed solely to this work.
