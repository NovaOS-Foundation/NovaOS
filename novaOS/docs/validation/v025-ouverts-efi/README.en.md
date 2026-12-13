# Four EFI inventories of the Q35 boot controller

13 December 2026 · NovaOS v0.25.0 · [Français](README.md) · [Procedure, commits and hashes](reproduire.md) · [Results](resultats.json)

**In all eight v5 boots, reported opens link the bridge to the VirtIO-blk child and distinguish the two managing agents. The GCD image does not directly match any of the four observed agents.** The GCD `DeviceHandle` is null. Child assignment, image ownership, end of use and exclusivity remain unknown. The observation grants no network rights.

## Observations

The [EFI program](../../../tests/efi_cooperation/src/observation_dxe.rs) reuses the [DXE probe](../v025-dxe-virtio/README.en.md) to identify the boot volume, bridge and function. Before `StartImage`, [Suivi](../../../tests/efi_cooperation/src/observation_dxe/utilisateurs.rs) calls `OpenProtocolInformation` on Root Bridge I/O then PCI I/O on either side of the existing collector calls. It checks memory coverage and frees each EFI copy. No new management open, no close of another user's protocol, no disk data or operational register reads for the probe, no configuration writes.

The labels below compare opaque values **within one observation**. Only 0 (null), 1 (program image), 2 (storage function) and 3 (bridge) are reserved. The other labels depend on encounter order. Repeated numbers across boots do not establish persistent identity.

| EFI observation | Facts at both boundaries | Interpretation |
|---|---|---|
| Bridge 3 | Agent 5 uses `BY_DRIVER` on 3 and `BY_CHILD_CONTROLLER` on 2, one each. Three sibling children 6, 7 and 8. `GET_PROTOCOL` on 3, count 5. | The same agent manages the bridge and links the target child. |
| PCI I/O on 2 | Agent 9 uses `BY_DRIVER`, count 1. Agent 10 uses `GET_PROTOCOL`, count 4. Both specify controller 2. | One managing user and another reported use. Their loaded images have yet to be identified. |
| Collector interval | Agent 4, null controller, `BY_HANDLE_PROTOCOL` from 1 to 2 on the bridge and 6 to 7 on the child. Total counts per interface rise from 11 to 12. No entry for 1. | Compatible with the two existing `HandleProtocol` calls. An absent row for 1 does not rule out an observer effect. The change identifies neither 4 nor the actual caller. |
| GCD | One type 3 segment covering [0x80000000, 0x80100000), current attributes 1, capabilities 0xc700000000026001. `ImageHandle` 11, null `DeviceHandle`. | 11 differs from 1, 2, 3 and agents 4, 5, 9 and 10. An indirect link through Driver Binding was not measured. The v4 code 3 for “other” is separate from bridge label 3. |

The local EDK II source `fbe0805b2091393406952e84724188f8c1941837` gives one plausible explanation. In `MdeModulePkg/Core/Dxe/Hand/Handle.c`, `CoreHandleProtocol` uses the DXE core image and a null controller. See `agents/emission/references-edk2` for hashes of this file and `Locate.c`. We have no proof of an exact source match to the firmware in use or the identity of agent 4.

QMP `query-pci` independently confirms **0000:00:05.0**, 1af4:1001, I/O BAR0 at 0x6000 over 128 bytes and memory BAR1 at 0x80000000 over 4,096 bytes. EFI reports zero translation for BAR1. QMP supplies no GCD or protocol data. The 1 MiB segment covering the BAR establishes no exclusive child assignment. The synthetic Ethernet child 00:01.0 has a 128 KiB resource at the same numeric base in a separate space. Its [designation and five protections](../v025-enfant-efi/README.en.md) remain independent.

## Transport and checks

- The private `OUV001` request selects `NETAM005` and `NETOB005`. Within the 4,096-byte page the network block occupies [0,456), DXE [456,936) and [OUVPCI01](../../../tests/efi_cooperation/ouvertures.rs) [936,2128). The extension checks generation, boot challenge, edition, sealed DXE record, length and unused tail. Formats v3/v4 retain their interpretation. Integrity checks do not authenticate firmware.
- The private budget covers 64 rows of 16 bytes across four lists, up to four GCD segments and 140 labels including the four reserved values. Each of the eight observations used 7 + 3 + 7 + 3 rows. Failure on a list (stages 1–4), capacity (5), baseline DXE information (6) or anchors (7) makes the observation unavailable. No prefix is accepted. A successful empty list is distinct. A larger requirement would need a format review. Counts are never truncated to fit.
- The [BSP consumer](../../../tests/vtd_natif/constat_ouvertures.rs) receives local labels only. It checks DXE categories per segment, roles, agent/controller pairs, attributes, counts and changes per key regardless of order. It allows at most one unit increase per interface for a by-handle call with no controller. Ambiguity, inconsistency, contradiction and unavailability prevent the affected conclusion. This observation is separate from the network decision for the [actual guest process](../v025-remise-invite/README.en.md).
- The [independent reader](../../../tests/vtd_natif/lire_ouvertures.py) derives relations from the EFI rows, then compares them with the BSP. The [series check](verifier.py) separately verifies the absence of the image from **all** listed agents. BSP classification `autre` alone cannot establish this. A copy where the image equals GET agent 10 is the counterexample. Agreement at two boundaries establishes no continuity between them.

## Runs and limits

One integrated product `0d9a643e7c7743699f574f3dc748d893cfc775f2`, four Q35 x86_64 TCG series, one vCPU, no NIC. Each row covers TGP and ALX together.

| Format and memory | Boots | Final closed-domain verdicts | Rejected mutations per host ISA |
|---|---:|---|---:|
| v5, 384 MiB | 6 | 2 positive, 2 competing titles refused before any MAC read, 2 SEND titles revoked on return after an initially positive decision | 5,468 |
| v5, 4 GiB | 2 | 2 positive, first frames at 0x140044000 | 1,818 |
| v4, 384 MiB | 2 | 2 positive with DXE only | 1,056 |
| v3, 384 MiB | 4 | 2 positive, 2 foreign markers rejected before map comparison, no DXE observation | 1,670 |

Each boot creates its own Ring 3 Child, PID 1, incarnation 1 and SEND title. All 14 generations differ. TGP reserves 258 pages, ALX 259, each with five tables. On v5 paths reaching intercepted MAC reads, TGP uses four mappings and 16 words, ALX two and ten. Two refusals occur after these reads. The neighbour is intact. Reservations remain held. No network DMA/IRQ publication, arming, traffic or return. Eight positive checks out of fourteen confer no physical admission.

The [NVS projection](../v025-continuite-nvs/README.en.md) covers two pages at 0x06100000, EFI type 10, attributes 15, stride 48, version 1. The BSP generic view reports NVS and the copies are RO/NX. The v5 producer and Limine maps respectively span 5,904 and 6,048 bytes at 384 MiB, 5,712 and 5,808 for TGP and 5,616 and 5,712 for ALX at 4 GiB. High addresses concern the reserved frames. The BAR and the NVS pages stay low. The last accepted ExitBootServices key remains unknown.

On each of Darwin ARM64 and x86_64 under Rosetta, 39 PE tests, 28 BSP, 47 manager, 31 usage, 21 probe, 62 reservation, 51 unit, 33 path and 76 continuity cases. Suites overlap. Private DMAR and route replays supplement the 69 cold checks. The 57 Python reader and launcher tests and 10 consolidation tests are distinct from the 10,012 offline mutations per ISA. [Negative tests](../../../tests/vtd_natif/test_ouvertures.py) include boot substitution, agents, bridge, child, observer, multiplicity, exhaustion, truncation, counts and order. The 18 earlier logs were replayed at their own revision, separately from the 14 new boots. Nine locks checked, 48 selectors preserved, three ancestry checks, 13 + 13 exclusions and six rejected PE compositions.

**Corrections.** On a copy with two faults the reader checked the role before the identifier bound. The order now follows the BSP and is covered by `test_priorite_sur_segment`. A v3 extraction incorrectly expected the second map after a foreign marker refusal. The [regression](test_verifier.py) requires the observed stop. A legacy directory exclusion left five source files and two Cargo files out of the initial probe archive. The pre-removal check halted cleanup before deletion. The initial index was preserved. Seven references were restored and all 99 references to 56 distinct contents verified. Each omission and a substitution are tested. These fixes affect readers and evidence. Formatting the projection changed three metadata bytes in the working PE with identical code. Runs used the verified final product.

Four of 21 compared artifacts were identical and referenced in place. The five stripped images differ in data. The standalone model also differs in 134 common executable bytes. The loaded image matches the output of `llvm-objcopy --strip-all`. The `rust-objcopy` diagnostic about loading `libLLVM.dylib` is separate. No global equivalence is claimed. This private x86_64 collector does not change PC entry behaviour or allocation geometry. The 16–128 GiB points, ArmVirt, active network profiles and full boot menu were outside this targeted run.

## Lab closeout

The shared lock covered each sequential series. Four temporary inactive stores were each used for one series and then removed. PK, KEK, db and dbx were checked before and after each of 14 boots. Originals are unchanged. No lock or QEMU process remained at final inspection. Dependency checks preceded removal of the 14 images and the two temporary assemblies from this run. Originals and protected assemblies remain intact.

Free space went from 234.93 to 235.19 GiB at sealing, observed minimum 232.27 GiB. The run's build directory reached 2.97 GiB, then OS-build returned to 9.99 GiB. Archives grew from 142,167,468 to 142,223,720 KiB, a net increase of 56,252 KiB across the archive tree. The private directory occupies 57,264 KiB. All four loaded kernel paths share one file. Historical and reference evidence keeps the archive above the 100 GiB target. Review dependencies before reducing it.

One qualification effort reused three parallel checkouts. For NovaOS, NovaKernel, NovaDrivers and NovaNet respectively, 36/14/8/5 local branches, 17/6/7/4 worktrees and 1/1/1/0 cached remote refs. No online GitHub count. Unpublished branches, suspended and earlier work are preserved. All nine pins remain unchanged. No push or merge.

## Implications for Ethernet

| Archived machine | First missing proof and platform dependencies |
|---|---|
| Dynabook I219-V13, 00:1f.6 | Authenticated initial DMA/IRQ custody by boot chain and platform monitor before exposure. Exclusive PI/GCD page delegation by the resource manager, scope of GET A117, ME/SMM and continuity of NVMe 58:00.0 on the shared unit. |
| MSI E2400, 03:00.0 | Same initial evidence specific to this boot. PI/GCD assignment, GET A234 and BY_HANDLE A335, aliases and DMI/PEG paths, GM107 veto, masked INTx, SATA/AHCI 00:17.0 preservation. |

The [admission records](../v025-garanties-admission/README.md) retain 40 + 30 alias refusals. The first reader refusal is distinct from the first missing platform guarantee. A8 remains closed. Physical mandate 3 has not started.

**Proposed next step, not started.** Repeating the disk inventory offers no further direct Ethernet evidence. The Driver Binding to image relationship remains testable in the laboratory. Target the emulated 82574L in a separately authorized isolated Ethernet setup. Reuse the [bridge/child relationships](../../../boot/passif-cible/transport.rs) and [binding checks](../../../tests/efi_cooperation/src/retrait.rs) to submit a same-boot graph to the common veto before transfer. Preserve multiplicity, require a verifiable image identity and reject before transfer, disconnection or MAC read on unexplained users, missing images or parent-only coverage. A reproducible negative observation is useful. This would grant no physical rights.
