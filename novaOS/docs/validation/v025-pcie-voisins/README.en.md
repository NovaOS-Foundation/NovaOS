# PCIe v0.25.0 · preserving storage during selective withdrawal

[Français](README.md) · [Roadmap](roadmap.en.md) · [Replay, revisions and limits](reproduire.md) · [Sources](sources.md) · [Measurements](mesures.json) · [Isolation](isolation.json)

**Decision requested on 10 December 2026.** Accept the Q35 results separately for each neighbour. Consider the independent Ethernet lot under the existing controls. Both PCs remain ineligible. A8 stays closed, v0.25.0 open and `33bfa7c6` frozen.

## Reusable kernel check

In NovaKernel `84d2358114c27cb2eb837b38c79ab23c5e453fb8`, `hardware/physical_dma/tables.rs::verifier_voisins` compares the broker inventory with copied tables. It walks contexts and leaves, checks permissions and disjoint frames, excludes supplied reservations and checks the entire interrupt remapping table including absent entries. Each route requires the full RID, its index and a unique destination/vector pair. Inputs determine domain and route counts. The common decision uses no Ethernet or storage device identity.

The strict profile covers legacy VT-d, unshared xAPIC vectors, 4 KiB pages, no aliases or ATS. The caller must independently establish inventory completeness, snapshot origin and stability, topology, generation and acknowledgements. Linear searches can give quadratic total cost. Missing provenance, extra entries, exhaustion and unsupported modes must preclude admission. No new public rights. In the two lab profiles the standalone kernel also reads the parked function and the last sector in memory.

## Execution

NovaOS measured at `5d59edbb383734e0dbf0fb5b153016843ba784a6`. OVMF, withdrawal services, callbacks of two test bindings sharing an image, Limine and the standalone kernel run on x86_64 Q35 TCG. The [storage fixture](../../../tests/efi_cooperation/src/stockage.rs) belongs to the integrator. Targets and storage are emulated. Neither physical Ethernet driver participates.

- The closed fixture owns the unit. The storage PCI command initially permits bus mastering. The fixture clears it, masks INTx, checks idle state and requires only PCI_IO lookup opens. Coverage starts with restrictive translation installed before loan allocation. Earlier OVMF activity, other allocators and takeover of an already managed system disk remain outside scope.
- Target EDU 00:04.0 uses domain 1 and vector 225. Neighbour EDU 00:05.0 uses domain 2 and vector 226. Storage 00:06.0 uses domain 3, entry 3 and vector 227. Equal DMA virtual addresses resolve to distinct frames. Three RAM Block I/O handles are tracked separately. Only generation 17 runs.
- Five 512-byte reads per boot cover LBAs 8 through 12, before Stop, inside child and parent Stop, on return and after removal of target mappings and route. The last read also runs with the missing acknowledgement. It never settles the target.
- After read five the fixture deliberately parks storage, clears BME and disables MSI or MSI-X before handoff. Pages, domain and reserved route remain held. The kernel checks parked PCI state. When registers and queue agree it also verifies tables and the sector in RAM. Case 15 stops before this second check. No standalone disk read after EFI or continuous service across handoff was demonstrated.
- At ten QMP pauses per run the [reader](valider.py) correlates serial output, call order, translation, invalidation and route events, memory snapshots, BARs and block counters. It reconstructs queues and completions independently of guest verdicts. QMP and traces share the QEMU model. Neither covers all intervening silicon states.

| One storage neighbour per VM | Emulated NVMe | Emulated ICH9 AHCI and SATA |
|---|---|---|
| Identity and observed window | 1b36:0010, 64-bit BAR0 at `0xc000000000`, 16 KiB | 8086:2922, BAR5 at `0x80200000`, 4 KiB |
| Five DMA page permissions in IOVA order | read, write, read, write, write | read/write, write, read, absent, write |
| Completions per boot | Two queue creations then five reads, CID, phase and head checked. Seven MSI-X on vector zero, second masked | Five READ DMA EXT, return FIS, PRDBC and command completion checked. Five MSI |
| Synthetic 8 MiB disk | Read-only | Disposable overlay over the base, zero writes required even to the overlay |
| Eight counted boots | 40 reads, 56 IRQs, zero writes | 40 reads, 40 IRQs, zero writes |

For each profile at 384 MiB, case 3 defers early release and closes the RAM record with retention. Case 11 retains three associations despite EFI success. Case 15 omits the last WAIT despite equal head and tail at 176. Both stay quarantined. The same case 3 PE passed at 4, 16, 32, 64 and 128 GiB. **No loan page is recycled**, even on closure. Other checks and preliminary runs are listed separately in the [record](reproduire.md).

## Platform decisions

**Dynabook Tecra A50-J, I219-V13.** NVMe now has an observable preservation criterion. Keep all 40 refusals. Establish protection from the first allocations, control of B117, H72/NVMe and root H406 from [P25-2B](../v025-p25-2b/resultats/README.md), PI/GCD authority and exclusive BAR ownership including decoders, aliases and SMM/ME agents. Demonstrate MAC/PHY idle state, SWFLAG, IRQ delivery and drain. A single inactive LGMR reading cannot cover this interval.

**MSI GE62 6QC, E2400.** Preserve B72/H219, H23 and SATA while bounding B51 as identified in [P25-2](../v025-p25-2/resultats/README.md). Require the same initial protection. Retain the 30 ACS/P2P refusals and GM107 veto pending bidirectional non-interference evidence. Establish ALX MSI delivery with INTx masked, MAC/PHY shutdown and drain. Storage MSI provides no ALX delivery evidence. Handle numbers belong to individual captures.

## Proposed Ethernet lot for review

Connect isolated driver exchanges to the existing stack under a bounded lease. Distinguish submission, local completion, peer receipt and application delivery. Require loss and recovery of link, withdrawal without uncertain reuse and correlation with an independent peer. Exercise both profiles separately and then the [network matrix](roadmap.en.md). Review NovaNet lock scope before editing its sources. For PCIe the next useful step is keeping an already managed neighbour across EFI retry and generation change while rejecting stale acknowledgements. Each physical activation needs a separate decision.
