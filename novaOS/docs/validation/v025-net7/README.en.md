# Ethernet v0.25.0 · TGP and ALX queue settlement

10 December 2026 · [Français](README.md) · [Recipe](reproduire.md) · [Results](resultats.json)

**Laboratory decision.** The broker now checks submissions, local completions and returns against the same lease. Two RAM models exercise page return. The guests use the same ledger with isolated processes and a software peer. The two experiments remain separate. No new Live path. A8 stays closed and v0.25.0 stays open.

## Attribution and limits

The [withdrawal matrix](../v025-net6/contracts.md) and its [pinned sources](../v025-net6/sources.md) still apply. The following rows identify observations actually consumed by lot 7, in order. Missing, inconsistent, expired or discontinuous evidence after commitment keeps uncertain resources reserved even after successful invalidations. A distinguishable foreign request is rejected without changing the current lease.

| Boundary | Producer, check and consequence |
|---|---|
| Reserve | The manager retains the title, domain, route and pages. The private finding binds boot, holder, incarnation, epoch, unit, segment, SID, PCI identity, domain, IRQ index, vector and service pages. Guard checks also cover aliases and the neighbour. |
| Submit | The kernel requires successive absolute ranks in each direction. The index is rank minus one modulo 256. A busy slot prevents a second submission on this serial path. An inconsistent current event permanently invalidates the ledger. |
| Consume and complete | The model controller advances its own absolute counts. The [privileged RAM reader](../../../tests/ethernet_pci/files7.rs) reconciles bytes, heads, tails, causes and acknowledgements. Credit also waits for decoding. The peer frame copy is checked separately. |
| Withdraw | Freeze submissions, revoke CPU rights, mask sources, verify family-specific idle state, drain delivery, remove the route and check scoped IEC, context and IOTLB invalidations with the required waits. Terminal reads also require BME clear and no outstanding model access. |
| Reconcile | The active cycle requires four consistent readings after invalidations, sealing, preparation of loan settlement and local title return. Recheck the guard before releasing the allocation. Read every slot even after wrap. Cold and dormant checks remain in force. |
| Return or retain | The final unused RX offer stays an internal loan until release. Check exact loan identities and absence of external borrowers. Keep the list on failure even after local return. A conflicting new reservation stays denied. |

NovaKernel holds the private ledger in `physical_dma/suivi_irq.rs` and consumes it in `physical_dma/port_oem.rs`. NovaDrivers `tests/ethernet_pci/modele.rs` counts writes and transfers the same allocations after withdrawal. The [lease manager](../../../tests/ethernet_pci/fin_bail.rs) and [cycle](../../../tests/ethernet_pci/partage.rs) check title. The harness is trusted in this model. Its absolute counter is instrumentation. This change adds no generation to physical descriptors. Identical bytes at the same slot cannot distinguish an old completion. Excluding the previous producer remains essential.

The software profile limits synchronous reconciliation to one outstanding operation per direction. Existing driver limits are eight TX credits and 255 RX offers on 256-entry rings. Pressure before submission permits progress after settlement. Absolute u64 ranks never wrap. On exhaustion reject submission and finish under guard or retain. Parallel operation would require per-slot ownership and loan tracking before raising the limit. The 257 and 513 exchanges are test depths. The full-ring oracle requires every slot to have been observed, 512 TGP and 768 ALX. It rejects incomplete coverage. This defines no minimum traffic for a future physical driver.

## Families

**TGP, Dynabook.** Reconcile TX DD, RX DD/EOP, length, buffer and last offered RDT. Model ICR polling accounts for acknowledgement. Check masks, engines, MDIC, MAC/PHY idle, SWFLAG while held and after return. Refuse when PCI E4 requires an unavailable PCH flush. Linux e1000e and FreeBSD em handle that case separately. Their active sequence grants no local authority.

**ALX, MSI.** Reconcile the TPD consumer, RFD offers and valid RRD, length including FCS, index and buffer count. The model rereads the consumed return and clears that known slot before reuse. The first pair requires its expected MSI. Later pairs use acknowledged causes and queue state. INTx remains masked. If the first notification is absent, the two visible completion writes return no credit. Require idle MDIO, queues and engines. A residual cause prevents return even after provisional settlement.

The loop introduced in the integrator at `88899c7a487de01976b9a0bf5e0e086bb30bb654` used the model return directly. The model overwrote the ALX slot on wrap without checking prior validity (pinned NovaDrivers `9529d249c6896761a1383c44c181ca3a33059eba`). This was a harness gap. At rank 257 the new RrdAncien case refuses before the RX doorbell, retaining loan 257 even though only 256 RX entries were published. The model can no longer hide that state by overwriting it. See [Linux alx, 228–237](https://github.com/torvalds/linux/blob/97d73c8251226cf27cc6656b4c542869bb8c69fa/drivers/net/ethernet/atheros/alx/main.c#L228) and [FreeBSD alc, 3534–3554](https://github.com/freebsd/freebsd-src/blob/833d39bd2e38421a14ea489a956261a0fa993fbc/sys/dev/alc/if_alc.c#L3534). Both consume validity in their own sequence. [Hashes](sources.sha256) cover four reviewed sources. No upstream code was imported.

## Results and counterexamples

| Dépôt / Repository | Base | Révision mesurée / Measured revision |
|---|---|---|
| NovaOS | `45f890552f1fa23f63d149d3951714e99186a867` | `25ef9789b68511590ff9863b8725bb6800ef87e9` |
| NovaKernel | `5cb1b9cda7321dd27bfe0ffed4037068e754ed13` | `22104022e1666f8262b17a5d2ddda0817c0caaf4` |
| NovaDrivers | `b45d81074acc65425c54c52d57370d24b0d0ab0e` | `66ba20d51eabd7b7817a426c7fa557863551609b` |
| NovaNet | `2ec802c3eac30bafda509eaa32a383b2714567de` | `2ec802c3eac30bafda509eaa32a383b2714567de` |

SHA-256 · Foundation · `9dfd8675c3462695efbf5fa02c9d2d00607943c6ef56f5f4acb929309b7ff5ea`

Only Kernel and Drivers locks advance. This directory contains later readers, recipes and reports for the measured revision. JSON triples give deposits, local completions and settlements at the last observation before potential return of the final internal loan. Zero retained pages means release. Ranks are absolute.

| New execution | Result and scope |
|---|---|
| Darwin ARM64 and x86_64 Rosetta, per ISA | 50 validation tests passed. Two private-input cases run separately. 103 reconciled cycles with identical decisions across ISAs. TGP returned 18 and retained 32. ALX returned 18 and retained 35. Each retention denies conflicting reservation and another withdrawal. Neighbour unchanged. |
| RAM, six heights per family | At each height one 257-pair control and two 513-pair cycles. Before return, 513 settled TX, 514 RX offers, 513 settled and one internal loan. After release the same 258 TGP or 259 ALX allocations are reused, with addresses checked and contents zeroed. Incarnation 5 then 6, epoch 6 then 7. At rank 257 of the second cycle both old-key events are rejected, followed by progress to 513. |
| RAM incidents at 384 MiB | Prior lap completion, duplicate or injected driver loss at rank 257 retain loan 257 and committed credit. RrdAncien covers refusal before publication. ALX SansIrq keeps loan 1 and credit despite both model completions. A late cause after computation or local return, absent observation, altered bytes or cursor retain loan 258 despite invalidation acknowledgements. See per-case decisions and cycle injections. |
| NET4, Q35 Ring 3 and ArmVirt/GICv2 EL0, 384 MiB and 4 GiB | Ten generations per boot. Forced process exit on 12, 13, 16 and 17 with one TX and one RX beyond 410 and 404 settled. Same debt after exit. Four frames retained, six returned. Distinct restart on 14, 15, 18 and 19, old calls rejected. Lot 4 credit, loan and IPC pressure replayed. |
| NET3, same ISAs, 384 MiB | Four generations per boot with two retentions on the earlier branch. These exits are separate from NET4 forced stops. |
| [Lot 4 dialogue](../v025-net4/README.en.md) | 48 generations overall. Each reconciled 410 TX and 404 RX, 71,434 and 71,066 bytes. Ethernet, ARP, NDP, IPv4/IPv6, ICMP, DHCPv4/v6, DNS A/AAAA, UDP loss and recovery and TCP retransmission. No physical throughput measurement. |
| Retention cost | At 384 MiB compared with lot 6 NET4 at `f1db5cb7443b8a71768d373b53edff1da4c8a6ed`. On each ISA the allocated size of the two heap blocks rises from 8,704 to 9,216 bytes per retained lease, +2,048 for four. The reserved frame is separate. Heap page changes alone do not measure that cost. |
| Q35 storage, 384 MiB | Eight NVMe and eight AHCI boots. Two verified autonomous reads per controller in nominal operation. Checked error, absent IRQ, timeout, interruption, content and two EFI refusals. Counters and neighbour checked. No concurrent load test. |
| Emulated 82574L | 25 boots. Twelve cases and three late cases at 384 MiB plus ten additional runs. At all six sizes zero frames shared on multi-neuf and eight on multi-reprise. Eight retained and zero returned in each of the three late cases with QMP readback. 30 and 42 offline alterations rejected. On multi-msi, 4/4 then 4/4. On multi-msix, four IRQs and drainage 2 then 4 per cycle. The suite recorded 613 TX DD, 610 deliveries after injected losses 7, 8 and 25, and 319 RX DD. Link readback checks 124,013 ms TCP silence against a 120 s minimum. Those boundaries differ from the longest capture inter-frame gap of 121.685 s. |
| Common checks | Per ISA, resources 11, tables 1, dialogue 2, base 7, automatic 16, configuration 9, TCP 15, UDP 10, passive readback 8, handover 5, unit 51. Two chain suites and nine common checks. Private index of 900 paths, nine registry and five additional tests, 257 functions, 17 domains, 48 selectors, 12 FR/EN pairs. No public change. |

The six heights are 384 MiB then 4, 16, 32, 64 and 128 GiB. RAM placement is sparse. NET4 checks the changed lease footprint at low memory and 4 GiB. NET3 covers the older branch at low memory. Larger sizes do not change geometry or translation on these profiles. No new storage matrix, global memory pressure, menu, ALX performance or general pre-transfer campaign. No physical boot path changed. Prior matrices and physical observations retain their original attribution.

At `0ec8266d` LectureAbsente expected one read despite refusal before observation. Fixed at `b9d2aee9` with distinct checks for the four boundaries. The initial offline reader accepted an altered TX balance at isolation. Fixed before its first commit by checking triples and equality with the final decision. Thirteen alterations rejected per host. Nine additional rejections per NET4 after the historical 783 and 30. NET3 rejected 166 and 30 per boot. Offline mutations add no boots. See the recipe for two preparation and readback incidents.

In guests, `thread_probe.rs` checks role, process, capability and PORTAL sequence. Generation, key, private frame alias and family bind the ledger. Submissions 21/25, peer completions 23/27 and driver confirmations 32/33 have distinct effects. No intermediate fragment yields credit. The kernel checks balances before normal closure and again following exit and revocation, before frame return or retention. Peer and descriptors are software. Processes, rights, exits and accounting execute in the guest. The four-read OEM withdrawal barrier runs in the host harness. It does not run on a guest TGP/ALX NIC.

The bench verified 47 boots and eleven inactive copy removals. Original hashes and protected databases matched. Some offline host checks overlapped preparation of the next group. VMs stayed sequential under the shared lock. Cargo reported a failed attempt to strip build script debug information with `rust-objcopy` (missing LLVM library for this tool). Builds completed and the booted binaries are identified. No installation. Offline projection also required restoring a digest import before first delivery.

Both lot 6 gaps remain. No death between TX fetch and DD on 82574L. No observed old hardware DMA or IRQ completing after sealing. A RAM cause change and an offline trace alteration remain injections. Historical MSI 3/4 remains unexplained. Keep profile-specific bounds and MSI-X requirements.

## Physical decision

- Dynabook first. Establish protection from first loan, PI/GCD authority and exclusive BAR decoding, persistent SMM/ME agent bounds and withdrawal of B117 while preserving H72/NVMe and H406. Inactive LGMR excluded that overlap only at observation time. Verify PCH idle and SWFLAG return for the exact revision. Keep all 40 refusals.
- MSI. Establish both directions through decoders and aliases, ACS/P2P separation and GM107 non-interference. Target B51 while preserving B72/H219, H23 and SATA. Prove MSI routing and drainage with INTx masked. MSI-X placement outside the first page leaves these conditions open. Keep all 30 refusals and the veto.
- Proposed next step subject to review. Have the privileged producer consume a bounded snapshot of touched slots and loans including stops before a full lap. Require protected origin of untouched slots and uninterrupted observations. Compare with the full oracle on matching sequences and reject gaps. No Live extension. Both machines still require initial protection, selective UEFI withdrawal, drainage and an authorized physical protocol.
