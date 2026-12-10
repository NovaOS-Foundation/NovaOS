# Ethernet v0.25.0 · lot 2 · 10 December 2026

[Français](README.md) · [Replay](reproduire.md) · [Audit and proposal](../../audit-architecture-030/README.en.md)

**Result.** On each ISA a station running NovaNet modules, an isolated driver and a peer exchanged real frames over IPC. Both profiles completed. The peer runs inside the same guest. Software represents the NIC, rings, link state and IRQ causes. No cable traffic, BAR access, DMA or device interrupt in this dialogue. A8 remains closed and v0.25.0 remains open.

## Measured scope

[direct.json](direct.json), [net2.json](net2.json) and [legacy.json](legacy.json) identify the exact inputs. Six fresh boots, one per build profile and ISA. The review tip adds reports. Measurements belong to the technical revisions.

- Base NovaOS 5b9b4f38, Kernel 84d23581 and Drivers a2e6093b. Only those two supplier locks changed. NovaNet 2ec802c3eac30bafda509eaa32a383b2714567de is unchanged.
- NovaKernel 305d94e8 then 2c0514f9728c33ad496d31cd902027ce5a7c259c. The process fixture under `ethernet-net2-ram` creates three address spaces per generation, assigns directional IPC endpoints and checks exits. No new selector. Frames retained by the preceding fixture remain outside the launched address spaces.
- NovaDrivers e947bc16119084809d6d51dbcbb82fbca7d7943e. Under a private build setting the port accepts the lab decoder before the first submission. Changing that choice mid-lease fails. Addresses and permitted exchanges are fixture specific. This defines no Live policy.
- NovaOS 3be0fee9 measures the direct UDP codec path. Technical candidate 70d6012c adds the NovaNet neighbour cache, the UDP session, post-exit checks and measurement with prepared log space. The third control rebuilds the historical profile at the same revision without `--net2`.

## Executed path

See [station](../../../tests/ethernet_pci/net2/pile.rs), [peer](../../../tests/ethernet_pci/net2/pair.rs), [driver and IPC](../../../tests/ethernet_pci/net2/ipc.rs). Three instances of the same executable per profile, PIDs 19–21 for TGP g10 and 22–24 for ALX g11. Station → driver → peer, then reverse. One exchange at a time, 128-byte messages carrying 120 data bytes per fragment, generation, sequence, length and position checks. The peer processes requests and represents Intel DD or the ALX consumer and RX completions. The driver constructs the model IRQ cause, exercises port decoding, checks credit and returns the RX loan. Setup acknowledgements and link state are simulated. The kernel provides IPC and isolation. Its hardware broker PORTAL does not carry these variable frames.

The station and peer execute pinned modules. Lab code orchestrates roles and fixes expected addresses. Full automatic configuration services, applications using public sockets, general routing, link failover and an independent external peer remain untested.

| Path | Result per profile and ISA | Scope |
|---|---|---|
| IPv4 | ARP resolution, verified neighbour, matched ICMP echo, duplicate ignored | Local segment |
| IPv6 | NDP and ICMPv6 with the same checks | No routing or SLAAC qualification |
| DHCP | Discover, Offer, Request, ACK and Solicit, Advertise, Request, Reply. Wrong transaction rejected, address and server compared | No long renewal |
| DNS | nova.test, A over IPv4, AAAA over IPv6, answer and TTL 60 checked, wrong ID rejected | Fixture server |
| UDP | Single-slot NovaNet session, intentional loss then successful echo in both families | Delivery loss despite TX credit, stable model link |
| TCP | Stream bounded at 512, first SYN ignored, one retransmission, exact 11-byte echo and close in both families | Logical time, final expiry advanced by fixture |

The [reader](../../../tests/vtd_natif/lire_net2.py) checks every byte at all three stages of the 46 functional and warm-up frames (26 TX, 20 RX). The [Python reference](../../../tests/vtd_natif/fil_net2.py) independently reconstructs order, contents and checksums. Station and peer share codecs. Independent calculation cannot authenticate the processes' reports. Two dropped UDP deliveries, two unanswered SYNs and two terminal ACKs explain the difference.

Each profile adds 384 workload pairs. Candidate total per profile and ISA **410 TX, 404 RX**, 71,434 and 71,066 bytes excluding FCS. The 256-entry rings wrap. All three roles and the reader agree on FNV-1a 64 over direction, LE16 length and frame. This aggregate workload check is non-cryptographic. Only the first 46 frames have full individual comparisons and a sequence SHA-256.

## Refusals and resources

Old generation, altered MAC address and reuse of a pending credit fail. Each normal transaction ends with no outstanding credits or loans. New loans fail after normal withdrawal. In a separate RAM instance eight TX remain outstanding, a ninth fails and one RX loan remains open. A real IPC receive times out after two ticks. Withdrawal quarantines the port, further requests fail and eight copies plus the loan remain accounted for until deliberate driver exit with code 8. After kernel confirmation of exit, station and peer actually receive on their old endpoints and get denial 5. This last check is specific to the candidate. No abrupt stop during real DMA. Continued physical retention of these nine resources after process destruction remains unproven.

The separate BAIL control covers driver disappearance. Each of six boots exercised nine cycles, 18 processes, two returns and seven retentions. All 1,771 BAIL lines including line endings match [lot 1](../v025-pcie-voisins/isolation.json) by ISA. Rebuilt legacy binaries differed, prompting two dedicated boots. Thirty control mutations rejected per log. Additionally 65 direct and 71 candidate dialogue mutations rejected per ISA. These are reader tests.

## Measurements

See JSON samples and [shared table](mesures.md). ALX/Q35 timings at 256 bytes warrant paired repetitions before drawing performance conclusions. Variation and simultaneous session and logging changes prevent causal attribution. No physical throughput threshold qualified.

## Proposed next increment and exit

Seek approval to carry the same variable frames under one privileged broker incarnation with checked contents, descriptor ownership and rights through final acknowledgement. The historical bounded format and the current IPC dialogue are separate. Review any contract change before connecting them. Stop the driver with outstanding TX and RX on that lease, verify kernel retention after death, refusal of uncertain reuse, link loss and recovery and agreement with a distinct peer. In parallel require a verified fresh autonomous neighbour read after transfer, NVMe then SATA, preserving domain and interrupts. Earlier PCIe reads retain their original scope.

- **Dynabook I219-V13.** Keep 40 refusals. Establish protection from first allocations, targeted B117 withdrawal, preservation of H72/NVMe and root H406, PI/GCD authority and BAR exclusivity despite aliases, decoders and SMM/ME agents. One inactive LGMR sample is insufficient. Demonstrate MAC/PHY idle, SWFLAG release, IRQ delivery and drainage. [Observation](../v025-p25-2b/resultats/README.md).
- **MSI E2400.** Keep 30 ACS/P2P refusals and the GM107 veto. Require early protection and bidirectional non-interference, bounded B51 withdrawal preserving B72/H219, H23 and SATA, idle MAC/PHY, MSI delivery with INTx masked, missing delivery handling and drainage. [Observation](../v025-p25-2/resultats/README.md).

Handles are capture specific. Both machines still require actual queue programming, completions, fault handling and release under continuous protection. A first physical exchange requires separate approval after those proofs. No test requested.
