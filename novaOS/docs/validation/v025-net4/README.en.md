# Ethernet v0.25.0 · lot 4 · 10 December 2026

[Français](README.md) · [Per-boot and per-generation results](resultats.json) · [Replay and counterexamples](reproduire.md) · [Lot 3](../v025-net3/README.en.md) · [Lot 3 measurements](../v025-net3/mesures.md)

## Proposed decision

Accept the guest loss and recovery sequence within the private RAM profile. After forced driver death NovaKernel retains both obligations and the frame. Another group resumes communication on a distinct frame. There is no basis for releasing the four uncertain frames. A8 stays closed and v0.25.0 remains open.

| Repository | Clean lot 3 baseline | Measured lot 4 revision |
|---|---|---|
| NovaOS | `adaae155428ee1b10d8063ec59e4f10c619dc347` | `199cbd43cd7ff8dd911dd3fbd2a86d2a7c7fda44` |
| NovaKernel | `b2b88476202394d3aa68d557769b13e780cac146` | `9cc9c69281eee7779f35d799af0bd381fbe0d322` |
| NovaDrivers | `bfc5a2f283fdcf57455829609d51ed569566cefb` | `b45d81074acc65425c54c52d57370d24b0d0ab0e` |
| NovaNet | `2ec802c3eac30bafda509eaa32a383b2714567de` | unchanged |

The kernel adds optional `ethernet-net4-ram` IPC probes, generation tracking, retention and heap accounting. NovaDrivers lets the peer submit an old generation using its own current capability. NovaOS supplies the [dialogue](../../../tests/ethernet_pci/net2/courtier.rs), [pressure cases](../../../tests/ethernet_pci/net2/robustesse.rs), readers and two successor locks. Seven other locks stay unchanged. NovaNet runs the same stack. No new selector, Live service or device right.

## Execution boundary

Q35 x86_64 Ring 3 and ArmVirt GICv2 AArch64 EL0 run under TCG with one CPU and no NIC. Three actual processes from one ELF have distinct address-space roots per generation. The NovaNet station, family driver and peer use IPC. The privileged PORTAL broker owns a private page. The peer generates descriptors in RAM. PHY, link state, addresses and completions model hardware. No card interrupt, DMA transaction or physical disconnect occurred. Generation numbers are local to a boot.

Every row passed on both ISAs at 384 MiB and 4 GiB using identical kernel and actor binaries per ISA. Even generations use TGP and odd generations use ALX. Each uncertain frame carries one TX credit and one RX loan. Cumulative figures apply to one VM.

| Generations | Before | Exercised transition | After |
|---|---|---|---|
| 10, 11 | No retained network group | Dialogue, close and normal exits | Nothing due, frame returned |
| 12, 13 | Peer read TX 411, RX loan 405 outstanding | Injected link loss, seal, late refusals before death, forced stop | Revocation, then 1 and 2 retained frames with matching obligations |
| 14, 15 | 2 reserved frames | Fresh admissions, events from 12 and 13 refused, valid completions and dialogue | Current frame returned and both old frames intact |
| 16, 17 | Same outstanding operations, link still up | Forced stop without prior link loss | Death alone makes the lease uncertain. 3 then 4 retained frames and obligations |
| 18, 19 | 4 reserved frames | Fresh admissions, events from 16 and 17 refused, then dialogue | Current frame returned, 4 still reserved |

Before each fault the station repeats the last 298-byte frame. The peer compares the bytes to TX 410. Attempt 411 and loan 405 stay outside settled totals. The broker rejects a second submission, another loan and early close. In 12/13 the peer injects loss, the driver observes link down and a new send fails. At all four stops the kernel checks a pending IPC receive and a still-present right under exclusion, calls `stop_process` and verifies exit 125 with `join`. No cooperative close. The harness imposes termination and the guest executes process death and revocation. The station responds on either side. Both peer calls return REVOKED after death. Both surviving processes exit and the kernel checks withdrawn rights.

The new peer reconstructs the old TX and RX notifications. It also submits otherwise eligible descriptors of exchange 4 with only the generation changed, first at TX and then RX. The broker rejects them before processing. It compares stage, counts, lengths, progress, link and all 4,096 bytes on the next call. The driver times out after two ticks waiting for the delayed current completion, then accepts it. The current RX bytes are checked. No concurrent old holder, cross-group capability transfer or inference about untagged hardware events. Model descriptor addresses may repeat. Retained CPU frames are distinct and checked through the end. Admission rejects an old generation or concurrent lease. New groups use free resources and never revive revoked rights.

## Pressure and accounting

| Resource | Bound and observation |
|---|---|
| PORTAL window | One outstanding operation per direction in this private protocol. Duplicates refused. Uncertain retirement retains the frame and copy. |
| Local driver port | Same family, separate port 2. Ninth TX credit and 256th RX loan return Plein. TX sentinel unchanged. Peer answers while saturated. Return one per direction, refill, drain 9 TX and 256 RX, then retire clear. Eight credits bind before all TX indices fill. |
| IPC | Crossed rendezvous timeout, actual eight-message FIFO, ninth returns WOULD_BLOCK. Peer dequeues, driver refills, peer checks order and bytes. |
| Memory | Five private slots for four uncertain groups and one active lease. Exhausted at capacity without spending another frame. After normal retirement, borrow and return a distinct frame with exact balance. No global OOM induced. |

Loss in 12/13 follows the peer TX read and precedes credit return, with an outstanding RX buffer. No partially written DMA reception is exercised. A fresh admission here follows previous holder exit and requires no active lease and one free slot. Simultaneous active cards are outside the test.

These harness, protocol and driver bounds do not size a physical service. More fault cycles need a matching reserve before admission. No automatic eviction. Witness progress applies to the observed schedules without a general fairness guarantee.

For each group the kernel measures free pages, heap pages including metadata, live blocks and occupied bytes on both sides. Free plus heap pages falls by exactly one per uncertain exit, zero otherwise. Each such exit adds two live blocks occupying 8,704 bytes together including allocator rounding for copy and ledger. The extra 34,816 occupied bytes after four faults are already within heap totals. Seven earlier BAIL reservations are tracked separately.

At both sizes Q35 goes from 5 to 15 heap pages and loses 14 free pages. ArmVirt goes from 5 to 17 and loses 16 free pages. Four pages in each case therefore account for the retained frames. Before-to-loaded deltas range from 244 to 246 pages on Q35 and 253 to 256 on ArmVirt. These snapshots do not measure peak usage.

## Communications and performance

Each of 40 net4 groups settles 410 TX and 404 RX, 71,434 and 71,066 bytes excluding FCS. The [reference bytes](../../../tests/vtd_natif/fil_net2.py) for the first 46 frames are checked at all three roles. Counts and FNV-1a 64 for 384 load pairs then agree across all roles and the broker. The aggregate comparison provides no cryptographic integrity. Before TX 27 an idle link interruption also forces refusal and recovery in the same generation.

| Function | Result on both profiles and ISAs |
|---|---|
| Ethernet and IPv4 | ARP, neighbour and local ICMP echo, duplicate ignored |
| IPv6 | NDP and local ICMPv6 echo |
| DHCP | DORA v4 and four v6 messages, unrelated transaction rejected |
| DNS | A on v4 and AAAA on v6, TTL 60, wrong identifier rejected |
| UDP | Intentional delivery loss despite TX credit, then echo recovery in each family |
| TCP | First SYN ignored, retransmission, 11-byte echo and close in each family |

Six missing replies correspond to UDP losses, SYNs and final ACKs. Lab protocol clocks. Fresh sessions on recovery. No TCP session survival, SLAAC, long DHCP lease or external interoperability qualification.

**ALX x86_64 slowdown not reproduced, cause unknown.** Six paired TCG blocks in lot 3 gave direct/net2/net3 medians of 11.5 / 11.5 / 8.5 ticks at 256 bytes with MAD 0.5 each. With instruction counting all three medians were 10. The earlier 26/28/13 samples remain recorded. On the candidate, macOS 27.2.1 ARM64, QEMU 11.1.4 TCG, each duration covers 64 UDP4 echoes of 256 bytes. The 15 durations per net4 boot (three per ALX group) have a median of 9 ticks and zero MAD. Ranges are 9–10 at 384 MiB and 9–9 at 4 GiB. At 250 Hz this gives 562.5 µs per mean round trip and 455,111 payload bytes/s/direction at median time. Rebuilt 384 MiB controls gave net3 9.5 [9,10] MAD 0.5 over six durations and net2 10 [10,11] MAD 0 over three. One boot per cell, correlated samples and possible concurrent host checks. No causal inference, individual latency or hardware extrapolation.

## Review scope

- Eight candidate boots. Four net4 and four rebuilt controls (net2 and net3 at 384 MiB on each ISA). All 1,771 BAIL lines per boot match the per-ISA reference. Nine earlier cycles per VM. Rejected copy edits per trace are 783 for net4, 166 for net3 or 71 for net2 and 30 for BAIL. These count as reader checks only.
- Per Darwin ISA, native ARM64 and Rosetta x86_64, dialogue 2, foundation 7, automatic 16, configuration 9, TCP 15, UDP 10, ordinary drivers 48, passive review 8, handover 5 and VT-d unit 51. Private DMAR and path checks run separately. All 70 recomputed refusals match the reference. Earlier [technical readings](../v025-net2/reproduire.md#références-techniques--technical-references) apply to unchanged formats. No third-party code imported.
- Offline assembly, nine common checks and two successor lock suites including expected refusals. Nine ABI checks, five sheet checks, 899 private index paths, 257 rows, 17 domains, 48 selectors and 12 FR/EN pairs.
- No translation or general allocation change. Two sizes exercise the same local quota. No replay or claim for 16, 32, 64 or 128 GiB. No boot menu changed. No release campaign, full menu run, SMP, random process crash, hardware or new performance study. Termination occurs at a controlled boundary after a measurement barrier. The driver remains alive and blocked until forced termination.

Reuse the [full French report](../../audit-architecture-030/remise-moe.md), [matrix](../../audit-architecture-030/matrice.en.md) and [follow-ups](../../audit-architecture-030/complements.en.md) at `9a7622cc1a2aae53a5e429de3da34282912d2d0a`. Fourteen targeted and 31 partial reviews retain their original revisions. Update the interpretation of DRV, IPC, TGP, ALX and NET for guest lifecycle and MEM for the local reserve only. No promotion of DMA, IRQ, PCI, physical LINK or general OOM recovery. Official roadmap unchanged.

## Requested decision

1. Before physical reuse, bind each completion unambiguously to a queue and generation under continuous protection. If hardware identity is insufficient, require drain, interrupt synchronization and acknowledged invalidations before reuse. Otherwise refuse and retain. Next proposed step on the privileged path uses actual emulated queues and interrupts with a checked neighbour and reserved regions. Limit findings to the exercised controller.
2. Dynabook I219-V13. Keep 40 refusals. Establish protection from first allocations, selective B117 retirement preserving H72/NVMe and H406, PI/GCD authority and exclusive BAR ownership despite aliases, decoders and SMM/ME agents. Demonstrate MAC/PHY idle, SWFLAG, IRQ and drain.
3. MSI E2400. Keep 30 ACS/P2P refusals and the GM107 veto. Require initial protection, bilateral separation, B51 retirement compatible with B72/H219, H23 and SATA, MAC/PHY idle, MSI delivery with INTx masked, missing-interrupt timeout handling and drain.
4. Autonomous NVMe/SATA continuity belongs to the next PCIe mandate. No admission, activation or wired qualification here. A bounded first physical exchange requires these guarantees and separate approval. Freeze `33bfa7c6` remains.
