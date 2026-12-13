# NovaOS v0.25.0 · Dynabook · Standalone EFI diagnostic

[Français](README.md) · [Decision brief](decision.en.md) · [Reproduction](reproduire.md) · [Reader](relire.py) · [Prior edition](../v025-manuel-dynabook/README.en.md)

**13 December 2026. One file remains to qualify.** Both manual input and the diagnostic ran inside one x86_64 application on Q35. The TECRA’s acceptance of that file on the intended boot path remains unknown. Defer the first physical diagnostic. Ethernet takeover has never been tested on either the Dynabook or the MSI.

| Reference | Value |
|---|---|
| NovaOS baseline | `97f3ef62391cccb4bae1ca3dedeb2ec954e7c301` |
| Built candidate | `ed2436978f81c92deff28fd7dbe985f52081e23b` |
| BOOTX64.EFI | `6adc8ad9fd10c121cea8777977a5e41490bf75464f22e529836e33131dd97b8b` |
| Size | 37,888 bytes on disk, 49,152 bytes loaded, twelve 4 KiB pages |
| Private archive | `OS-archives/v025-unique-dynabook-1312`, 34 records, manifest SHA-256 `f25fbf33076db15c7cfcd4ec1daad8629c1d420e61388a6e83bde4eaa1af0056` |

## Decision path

1. [nova_unique → application](../../../boot/dynabook-remise/unique.c) checks EFI tables and console. [inviter and pret](../../../boot/dynabook-remise/manuel.h) require separate D and V prompts, three quiet intervals and one final queue check. EFI text input reports events and cannot certify a physical key release. An early or repeated event cancels selection. No persistent state, option handling or artificial parent.
2. On the current handle, `courant` checks the Loaded Image revision, system table, LoaderCode and LoaderData types, linker base and build size. `couvrir` requires an aligned, bounded span and disjoint descriptors covering all pages through the last one, readable and outside runtime memory. Only then does the application read its own PE32+ header to check architecture, subsystem, size, alignment and linked entry point. Two stable map reads surround the check. It runs again at return on the same protocol. Intermediate allocations can change the key between checks. Early failure prevents SMBIOS access. Late failure invalidates the displayed result. Structural checks cannot establish cryptographic integrity in memory or continuous DMA protection.
3. [The shared body](../../../boot/dynabook-remise/diagnostiquer.inc) preserves [historical decisions](../../../boot/dynabook-remise/prequalification.c). TECRA A50-J and exact BIOS text “Version 2.90” precede PCI. A unique 0000:00:1f.6 allows up to three 32-bit reads at 0, 8 and 12, stopping on first error. After [scope checks](../../../boot/dynabook-remise/inventaire.h), one 16-bit Command read at 4 per validated function and at most one 32-bit class read at 8 per relevant candidate behind a bridge on the same unit. The I219 class word is reused. The plan covers the current PE in full. Existing private working limits remain at 1 MiB per map, 1,024-byte maximum stride and twelve extra descriptors. Exhaustion stops processing. No added controller access.
4. Bounded display followed by EFI_ABORTED even on a match. The application loads no code, starts no driver, changes neither video mode nor watchdog, writes no persistent variable, reads no MAC or VT-d register and never calls ExitBootServices. Each invocation starts again at the first prompt.

## Products and checks

[Build](../../../boot/dynabook-remise/construire_unique.py) uses a single C translation unit and pinned headers. Measure then relink with a checked size. One object and no default libraries. One DOS header linked to a PE header, three sections, relocations only, no overlay, imports or embedded certificate. The check rejects the old pair. Preprocessed code excludes the old caller’s options and image loading services. Disassembly confirms the absence of the old direct LoadImage and StartImage call sites. Service enumeration and source review complement disassembly because direct offsets alone cannot resolve indirect calls. The temporary CD carried one executable and license notices.

| Test | Result and scope |
|---|---|
| Darwin ARM64 and x86_64 under Rosetta | 50 standalone cases per ISA repeated with UBSan. [Tests](../../../boot/dynabook-remise/essai_unique.c) use the built header, process-local addresses and services. Image and map mismatches, gaps, final page, truncation, substitution, unstable key, release errors, cancellation and early refusal covered. |
| Comparison | 18 paired paths with equal geometry produced the same decision text and ten shared counters. Full synthetic case with 3 PCI identity reads, 3 Command reads and 1 class. Additional wrapper checks used 2 protocol queries, 6 map calls including 2 sizing calls and 6 temporary allocations released. Maximum measured width 74 columns, 23 lines during the photo and 24 at completion. |
| Prior editions | 53 parent, 48 diagnostic and 88 plan cases per ISA with and without UBSan. Logs and three reference PEs matched byte for byte. Intermediate COFF objects differ in timestamps, checked on in-memory copies. The earlier parent and child occupied separate spans of 12 and 11 pages. The old host fixture represented a two-page diagnostic and the current fixture represents twelve. |
| Q35 x86_64 | One boot, 384 MiB, 1 vCPU, no NIC or SMBIOS substitution. D then V once, mismatched product and BIOS, no PCI scan. 41 identical samples from 6.970 to 21.527 s, spanning 14.557 s for a requested 15 s. OVMF reported the return, invoked the application again and reached timeout at 35.005 s without a second diagnostic. Separate QMP shutdown. 331,776 bytes read from the CD and zero writes to it. Ten offline trace mutations rejected. |
| Limits | The guest ran the off-target path. The full matching path is synthetic. Larger memory sizes, other menus and network and storage profiles have no changed path to exercise here. No field image, PC or USB test, signing or active variable store inspection. Live, A8 and e61efb0e preserved. |

## Evidence

9,478 and 9,482 files verified across the two assemblies. Nine identical locks. NovaKernel `1125e002`, NovaDrivers `af574708`, NovaNet `bf3f5920` unchanged. The runner verified originals and PK, KEK, db, dbx before and after boot. Two allowed OVMF initializations, certdb and VendorKeysNv. Single inactive 5M copy removed under lock, then lock released.

Sampled peak of 1,739,812 KiB under OS-build. Both assemblies, ESP, CD and reproducible products removed after source, process, drive and dependency checks within scope. 920 KiB of private evidence added, archive total about 89.004 GiB. Free space on the shared volume measured 388.735 GiB initially and 387.676 GiB at sealing. Volume changes include unrelated activity. No inspection or cleanup of other projects.
