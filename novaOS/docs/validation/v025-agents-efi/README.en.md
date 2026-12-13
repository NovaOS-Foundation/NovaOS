# v0.25.0 · EFI drivers on the emulated 82574L · 13 December 2026

[Français](README.md) · [Recipe, revisions and hashes](reproduire.md) · [Detailed results](resultats.json) · [Reader](verifier.py)

**All four AGT001 boots refused handover.** The bridge reports the network function as its child. Neither inventory shows a `BY_DRIVER` entry on the network function itself. The first reason is `pilote`. The missing entry establishes neither device inactivity nor the end of use.

## Evidence within one boot

Before starting Limine, the [EFI program](../../../tests/efi_cooperation/src/observation_dxe/pci.rs) uses a requested device path to locate handles. Returned paths, `GetLocation`, PCI configuration reads, the BAR descriptor and QMP at BSP shutdown agree on 0000:00:07.0, 8086:10d3, class 0200. Boot storage stays at 00:05.0. QMP corroborates topology and ranges only. The opening and image records originate in EFI. Labels are local to each boot even when the numbers recur.

| Relation | Observations on all four corrected boots | Limit |
|---|---|---|
| Bridge 3 → Ethernet 2 | Agent 5 has `BY_DRIVER` on 3, count 1, `GET_PROTOCOL` on 3, count 5, and five `BY_CHILD_CONTROLLER` entries of count 1 including 2 | One required edge, bridge to function |
| Bus agent 5 → image 5 | Driver Binding 5, version 10, Loaded Image 60,544 bytes, parent 4. Supported, Start and Stop addresses lie in the declared image and code pages | No method called. No image bytes measured or authenticated |
| Caller 4 | `BY_HANDLE_PROTOCOL`, null controller, count 1 → 2 on the bridge and 6 → 7 on PCI I/O. Direct image 4, 188,416 bytes, null parent | No identified network driver or terminal child |
| Observer 1 | Four lists with 8, 1, 8 and 1 entries. Counts sum to 12, 6, 13 and 7. No explicit PE 1 entry | Both increases are compatible with the intervening lookups. Exclusive attribution to the observer is unproven |
| GCD | Image 10 distinct from 4 and 5, direct, 39,360 bytes, parent 4. Null DeviceHandle | The shared parent of 5 and 10 cannot establish child allocation or exclusive delegation |

Network BAR0 spans `[0x80020000,0x80040000)` with zero translation. The single GCD window `[0x80000000,0x80100000)`, type 3, attributes 1, also covers storage BAR1 `[0x80044000,0x80045000)`. DXE role code `image=3` means “other”. Its opening dictionary label is 10. Interpreting that code as bridge 3 would yield a false attribution.

## How the check runs

1. The [EFI inventory](../../../tests/efi_cooperation/src/observation_dxe/agents.rs) resolves distinct opening agents and GCD images. Only `EFI_UNSUPPORTED` for Driver Binding permits a direct Loaded Image lookup, seen for 4 and 10. Service errors remain distinct from null fields. Image lookups follow the two opening samples. No evidence covers every instant between samples.
2. Launch tag `AGT001` selects [private v6](../../../tests/efi_cooperation/liaison.rs). An independent launch marker and the same generation bind two 4 KiB NVS pages at 0x06100000. Record `NETAM006` and witness `NETOB006` remain distinct. After the common 456 bytes, DXE, openings and [agents](../../../tests/efi_cooperation/agents.rs) occupy [456,936), [936,2128), [2128,4048). NICDX001, NICOUV01 and NICAGT01 distinguish these uses from storage observations. The last block holds a 96-byte header, 32 slots of 56 bytes and a 32-byte digest. The integrity chain, unused slots and zero tail are checked. The kernel reuses no EFI service pointer.
3. This edition allows four GCD segments, 64 opening entries overall and 32 distinct agents. The 236-slot dictionary includes zero. These implementation bounds fit the existing page geometry. Exhaustion blocks a positive conclusion. A larger topology requires a size, version and test review. Three agents were described here.
4. The [BSP](../../../tests/vtd_natif/amont_bsp.rs) compares NVS coverage, verifies read-only, non-executable copies and takes each observation once. Producer and Limine maps measured 5,952 and 6,048 bytes at 384 MiB. At 4 GiB they measured 5,664 and 5,808 for TGP and 5,616 and 5,760 for ALX, stride 48. Both pages retained their coverage. The final accepted EFI key and continuous history remain unknown.
5. The [consumer](../../../tests/vtd_natif/constat_agents.rs) supplies observed relations to NovaKernel’s `partage::cooperation::verifier_relations`. This private `observation-efi` entry reuses the structural checks of `Cible::valide` and `Graphe::exact`. One edge and one binding are available out of three and two required. Missing function management and terminal child, plus one other use, yield `commun=0`. The first refusal `pilote` leaves other gaps visible. Even a complete graph on a test copy provides no verified provenance, completeness, freeze or end of use. No entitled target is constructed and no transfer is attempted.
6. `controle-efi` blocks v6 import. The profile also prevents conversion of this inventory into an eligible record. The real Ring 3 Child, PID 1, holds SEND, incarnation 1. Attachment fails and replay is denied. PID 2 receives no former right. The TGP and ALX envelopes remain synthetic and distinct from the 82574L. The system retains 258 or 259 pages and five tables. First frame 0x13f26000 or 0x140046000 depending on RAM. Neighbour intact, no BAR title, MAC read, DMA/IRQ publication, arming, traffic or release by this path.

## Execution and incidents

| Corrected build a16fae53 | 384 MiB | 4 GiB | Decision |
|---|---:|---:|---|
| v6, one isolated e1000e | 2 | 2 | 4 refusals before effect |
| [v5 storage openings](../v025-ouverts-efi/README.en.md), no NIC | 6 | 0 | 2 synthetic eligibility decisions, 4 refusals for competing claims or loss and return |
| [v4 storage DXE](../v025-dxe-virtio/README.en.md), no NIC | 2 | 0 | 2 synthetic eligibility decisions |
| [v3 represented child](../v025-enfant-efi/README.en.md), no NIC | 4 | 0 | 2 synthetic eligibility decisions, 2 foreign-boot refusals |

Same PE, actor and loaded kernel for all 16 normal stops. Q35 TCG, one vCPU. The [launcher](../../../tests/vtd_natif/agents_q35.py) verifies the command, `-nodefaults -nic none`, explicit e1000e with no ROM, backend or peer. No enabled descriptor TX/RX or MSI/MSI-X notification trace event appeared. QEMU reported no peer. Autonomous effects outside those four events remain unknown. The program performs no configuration write, driver load, disconnection or MAC/PHY read.

* First build a408c069 produced four matching v6 observations, then a page fault in the first no-NIC v5 TGP run. At 0xffffffff80114031, the `observer_cpu` prologue wrote 352 bytes below the 64 KiB stack. The new 3,616-byte container remained inline after extraction. Passage and Lien used 3,704 and 3,728 bytes. Fix a16fae53 keeps inventories at the BSP and moves only `PieceLiee` past this step for permitted editions. Sizes fall to 400 and 424 bytes with unchanged stack size. The [regression](../v025-amont-efi/usage.rs) imposes a 512-byte limit per type, failing before and passing after on both ISAs. This bound does not measure total stack use. The initial trace and disassembly are preserved.
* The first standalone host projection omitted the `tracer` call and failed with warnings treated as errors. Its [probe](trace_import.rs) now exercises trace production. Initial failures remain separate. Occupancy checks were repeated with their own open log outside the scanned directory and corrected line counting.
* Per Darwin ARM64 and Rosetta x86_64 on the corrected build, 49 PE tests, 44 linkage tests, 40 import tests, 48 manager tests, 23 probe tests and 110 copy cases, two groups of 13 exclusions and six PE build refusals. Additional checks include 29 launcher and reader tests, historical editions and ten consolidation tests. Identical JSON across ISAs. The 10,778 rejected offline mutations cover v6 (2,584), v5 (5,468), v4 (1,056) and v3 (1,670). Tests cover permutations, duplicates, missing images, foreign agents, wrong boots, parent-only ranges and unsupported attribution or effects.
* Unchanged common evidence remains at a408c069. The fix touches only the private consumer, linkage and tests. Per ISA, 51 common tests, 52 with observation, 62 reservation tests, 33 path tests, 76 continuity cases, 69 cold checks with two separately handled private checks (DMAR and paths), nine platform tests. The 40 + 30 refusals, GM107 veto and 48 selectors stand. Three ancestry tests passed. Checked 21 cold artifacts including four identical references and 428 historical v5 files. No claim of global binary equivalence.
* The 4 GiB point exercises frames above 32 bits. 16, 32, 64 and 128 GiB do not change the targeted sizes or conversions. Active 82574L, NET4, ArmVirt, full boot menu and physical runs were outside this closed x86 EFI check. No traffic, historical MSI or drainage result follows.

## Resources and next step

21 boots including the first build, eight locked series with one temporary inactive store each. PK, KEK, db and dbx checked before and after each boot including the fault. The only approved extra initialisations were `certdb=04000000` and `VendorKeysNv=01`. Originals intact, copies removed, bench released. Following dependency and evidence checks, 26 images including five never booted and three temporary assemblies removed. OS-build returned to 9.99 GiB. Free space started at 235.11 GiB, minimum recorded 230.09, 234.58 at sealing. Private archives grew by 116,700 KiB to 135.75 GiB. Review historical dependencies before reducing the excess over the 100 GiB target.

Approximately 46 minutes of the 180-minute window, including concurrent work. NovaOS, NovaKernel, NovaDrivers and NovaNet respectively have 39/14/8/5 local branches, 1/1/1/0 cached remote references and 17/6/7/4 worktrees. No GitHub query. One coordinated effort, three reused parallel workspaces preserved pending verifiable publication. Other lineages and suspended work remain untouched.

| Archived platform | First external requirements |
|---|---|
| Dynabook I219-V13 00:1f.6 | Authenticated initial DMA/IRQ custody by firmware and monitor, exclusive PI/GCD title for 32 pages, GET caller A117, ME/SMM and NVMe continuity on the shared unit |
| MSI E2400 03:00.0 | Boot-specific custody, aliases and local/DMI/PEG paths both ways, GM107 non-interference, child delegation, GET A234, BY_HANDLE A335, INTx and SATA/AHCI preservation |

[Admission decision](../v025-garanties-admission/README.md). **Proposed next step, pending mandate.** Feed only retained P25 records into the same structural check offline. The [current reader](../../../tests/vtd_natif/plateformes_remise.py) compares individual record lines and shared images. Keep one identity space per capture, preserve missing edges and distinguish consultation from measured origin. Require per-edge explanations, permutation invariance and rejection of cross-boot combinations or unresolved users. No title expected. Repeating this inventory under the same OVMF would add no such evidence.
