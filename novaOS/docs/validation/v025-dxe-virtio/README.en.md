# NovaOS v0.25.0 · DXE resource attribution for the Q35 boot disk

13 December 2026 · [Français](README.md) · [Recipe, revisions and digests](reproduire.md) · [Per-boot results](resultats.json)

**All twelve observations identify VirtIO-blk BAR1 and show full GCD coverage. Assignment to the PCI child remains unknown.** DXE reported a 1 MiB descriptor with a null `DeviceHandle`. BAR1 spans 4 KiB. The non-null `ImageHandle` matched neither PCI handle. No observation established exclusivity. This path grants no disk authority.

## From boot volume to BSP shutdown

1. Before the two producer memory maps and `StartImage`, the [lab PE](../../../tests/efi_cooperation/src/amont.rs) uses [the loaded volume path](../../../tests/efi_cooperation/src/observation_dxe/pci.rs) to find and compare the PCI child and root handles and their prefixes. It checks `GetLocation`, root segment and configuration words at offsets 0, 8, 12, 16 and 20. The direct Q35 path makes no assumptions about PC bridges.
2. `GetBarAttributes(1)` supplies the child memory resource. Root `Configuration` establishes a single covering window. The PE frees the BAR buffer and leaves the borrowed root buffer with its owner. The [GCD observer](../../../tests/efi_cooperation/src/observation_dxe/gcd.rs) checks the table signature, CRC and service entry. It walks the intersections twice, comparing the first and last byte of each and comparing handles before classifying them. It rechecks PCI location, ID, class and both BARs. It follows the checks in [ressources_mmio.h](../../../boot/preparation-a8/ressources_mmio.h) without changing A8. The observer never reads disk contents or device operational registers, writes configuration or takes over a driver. The boot chain still performs its own disk reads.
3. [The v4 container](../../../tests/efi_cooperation/liaison.rs) carries a separate boot-bound storage record in the first of the same two NVS pages. The [BSP](../../../tests/vtd_natif/amont_bsp.rs) takes it once after map validation. [examiner](../../../tests/vtd_natif/constat_dxe.rs) checks it without any EFI call. The verdict supplies none of the five protections and cannot grant network eligibility or a transfer. The v3 selection retains its original format.
4. The [launcher](../../../tests/vtd_natif/isolation_q35.py) issues `query-pci` on the same VM's QMP stream after normal BSP shutdown and before terminating QEMU. The [reader](../../../tests/vtd_natif/lire_dxe.py) checks command, boot image, generation, phase, topology, order and both sets of fields. QMP supplies no evidence of DXE handles or ownership history.

| Item | EFI and BSP | Independent comparison |
|---|---|---|
| Path and function | ACPI PNP0A03 UID 0, `0000:00:05.0`, `1af4:1001`, class `010000`, revision 0 | QMP corroborates bus, function, IDs and class `0100`. No programming interface or revision from this QMP check |
| BAR0 | Raw `0x6001`, ports at `0x6000` | 128 bytes from QMP, no sizing writes |
| BAR1 | Index 1, offset `0x14`, non-prefetchable 32-bit memory, CPU and PCI base `0x80000000`, 4,096 bytes, zero translation and resource attributes | QMP reports matching type, base and length |
| GCD | One MMIO descriptor of type 3, `[0x80000000, 0x80100000)`, active attribute 1, capabilities `0xc700000000026001`, image 3, device 0 | Full coverage. The “other” image remains unidentified. Stable geometry cannot establish child ownership |

**Observed counterexample.** The [network projection](../../../tests/vtd_natif/projection_fermee.rs) names `00:01.0` and a synthetic 128 KiB range starting at the same numeric address. QMP shows no NIC. In `Bus::insert` model addresses index RAM words copied into a private window. MAC reads never reach the disk BAR. A [regression test](test_verifier.py) substitutes the function in both copies and separately promotes the verdict to a child assignment. Both changes are rejected.

## Acceptance

One PE, kernel and embedded Ring 3 actor across 18 single-vCPU x86_64 Q35 TCG boots without a NIC. Each row applies separately to TGP and ALX. Six closed eligibility checks passed. The other twelve produced the expected refusals.

| Format and memory | Selection per family | Network decision per family | Intercepted MAC words TGP / ALX |
|---|---|---|---|
| v4, 384 MiB | ok | Eligible | 16 / 10 |
| v4, 384 MiB | concurrent, route | Two refusals before reading | 0 / 0 |
| v4, 384 MiB | rupture | Lost continuity after reading, refused at decision | 16 / 10 |
| v4, 384 MiB | retrait-retour | Initial approval, actual SEND revocation and refusal at return | 16 / 10 |
| v4, 4 GiB | ok | Eligible, first frame `0x140043000` | 16 / 10 |
| v3, 384 MiB | ok | Eligible without storage record | 16 / 10 |
| v3, 384 MiB | autre, attribut-temoin | Both refused before attachment | 0 / 0 |

Each boot had PID 1, SEND channel 4611686018427387905, incarnation 1 and epoch 1. PID 2 on the next channel never obtained the old title. All 18 launch markers and generations were distinct. The single `Domain.oem` reservation retained 258 pages for TGP or 259 for ALX and five tables. Neighbour intact throughout. Zero network DMA/IRQ publication, activation, traffic or page return. The v3 foreign marker case stops before reporting the Limine map. A preliminary tabulation had assumed the field was always available. Its absence is preserved.

Both v4 producer NVS readings agreed per boot. At 384 MiB, the producer and Limine maps contained 5,904 and 6,000 bytes. At 4 GiB, TGP had 5,712 and 5,904, ALX 5,616 and 5,808. Stride 48, version 1. Both pages belonged to an 8,192-byte range at `0x06100000`, type 10 and attributes 15. The BSP saw NVS and a read-only non-executable copy. Endpoint observations leave intervening history, the last accepted exit key and platform authenticity unknown.

### Tests and limits

- Per ISA on native Darwin ARM64 and Rosetta x86_64, 31 PE tests, 16 import tests, 45 manager tests, 19 purpose separation tests, 19 import probe tests and 110 v3 projections. These sets overlap. Host tests exercised all 4,095 internal page cuts, absence, foreign boot or purpose, wrong function, holes, overlaps, inconsistent attributes and handle roles. No fault was injected into firmware.
- Per ISA, 62 reservation tests, 51 unit checks, 33 path checks, 76 continuity cases and 69 cold checks. DMAR and path recipes separately exercised the two private inputs skipped by the general suite. Nine platform tests, 40 + 30 archived refusals and GM107 veto preserved. Three lineage tests, 9 + 5 ABI checks, 48 selectors and 257 functions. All 13 + 13 forbidden kernel combinations and six invalid PE profiles refused.
- Per ISA, 42 launcher and reader tests plus six consolidated checks. Each replay rejected 5,294, 1,056 and 2,528 mutations respectively for v4 at 384 MiB, v4 at 4 GiB and v3 at 384 MiB, totalling 8,878 offline refusals. The previous 119 boots were read back at their original revision with 13 checks. The historical reader correctly rejected the changed launcher in the v4 tree.
- The five stripped cold kernels have identical outer executable segments to their references. Loaded data and some embedded ELFs differ. The standalone model also differs, including four source paths. No global binary equivalence claim. Only build and exclusion checks for these products. No new active OEM, NET4, EDU, NVMe/AHCI, ArmVirt, UTM or menu campaign. The observer is restricted to the private Q35 relay. Sizes 16 through 128 GiB add no range to this fixed pair of NVS pages. The 4 GiB run exercised network frames above 32 bits. BAR1 stayed 32-bit.
- Retained initial build issues include a missing `dxe` field in a test projection, the no-std probe requiring the kernel manifest with its existing `sha2/force-soft`, a reserved zsh variable and a regression exercising `tracer` under `-D warnings`. They precede the integrated candidate. No faulty provider commit identified. Historical `rust-objcopy` warnings persist because `@rpath/libLLVM.dylib` cannot be resolved. The pinned `llvm-objcopy` reproduced each loaded ELF. No installation. All 18 VM runs completed.

## Bench closeout

About 36 active minutes of 180 shared by three parallel contributors. Three sequential series using one temporary inactive store each. PK, KEK, db, dbx and journal checks on both sides of each of the 18 starts. Original digests unchanged, all temporary copies removed and lock released.

The private `OS-archives/v025-dxe-1213` manifest covers 399 files. Three paths share one loaded kernel. Four of 21 products refer to verified older copies. Probe storage holds 53 distinct contents for 117 names. No VM image retained. Archive growth was 53.38 MiB to 135.58 GiB. Review dependency chains at the next retention review before addressing the excess over the original 100 GiB budget. No older archive removed.

Dependency checks covered 337 QCOW images, 936 links and local configurations. Removed 37 derivatives including 18 synthetic images. Verified 9,211 and 9,202 objects before removing the two temporary assemblies created for this run. OS-build occupied 9.99 GiB before and after. Free space was 236.12 GiB initially, 232.03 GiB at the lowest sample and about 235 GiB at campaign end.

In NovaOS, NovaKernel, NovaDrivers, NovaNet order, local branches 33/14/8/5, worktrees 17/6/7/4, cached remote refs excluding HEAD 1/1/1/0. Current GitHub counts were not checked because remote access was excluded. One coordinated effort, three existing worktrees reused and left clean. Branch ancestry, suspended work and the documentation branch preserved. No push or merge. A8 closed. Physical mandate 3 remains unstarted.

## Admission boundary

| Target | First external evidence and subsequent requirements |
|---|---|
| Dynabook TGP/I219 `00:1f.6` | Same-boot DMA/IRQ custody history from before exposure, issued by platform firmware and an authenticated early monitor. Then a child title from the PI/GCD manager, ME/SMM exclusion and NVMe `58:00.0` continuity on the shared unit. |
| MSI E2400 `03:00.0` | Same origin guarantee for this MSI boot. Then bidirectional local and DMI/PEG route and alias evidence, child title, masked INTx, GM107 non-interference and preservation of the separate AHCI `00:17.0` lease. |

**Proposed next local step.** Reuse [root and open-protocol checks](../../../boot/passif-cible/transport.rs) and [the EFI open list](../../../tests/efi_cooperation/src/retrait.rs) to compare root and PCI I/O `BY_CHILD_CONTROLLER` and `BY_DRIVER` relationships with GCD handles on this same emulated function. The exit test should distinguish the bus agent, controller driver and observer's own opens, reject ambiguous attribution and preserve unknown ownership when evidence is missing. This step requires a new decision. It supplies neither BAR delegation nor [platform admission guarantees](../v025-garanties-admission/README.md).
