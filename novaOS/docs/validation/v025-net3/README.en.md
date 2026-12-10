# Ethernet v0.25.0 · lot 3 · 10 December 2026

[Français](README.md) · [Contract and refusals](contrat.en.md) · [Measurements](mesures.md) · [Replay](reproduire.md) · [Full French audit](../../audit-architecture-030/remise-moe.md)

## Proposed decision

Accept the integration **in the guest RAM profile**. On x86_64 Ring 3 and AArch64 EL0 one lease incarnation now covers the NovaNet dialogue, isolated driver, peer and privileged checks on descriptors, bytes and balances. The kernel executes PORTAL, IPC, access checks and frame retention. The peer represents the card. Link events, completions and interrupts remain synthetic. No Live access, device DMA, physical UEFI handover or external service in this path. A8 stays closed and v0.25.0 stays open.

## Provenance

| Component | Revision | Scope |
|---|---|---|
| NovaKernel | `b2b88476202394d3aa68d557769b13e780cac146` | Private extension of Bail and IPC departure in thread_probe.rs enabled only for the fixture |
| NovaDrivers | `bfc5a2f283fdcf57455829609d51ed569566cefb` | Actor relay, checked calls and 128-byte PORTAL messages |
| NovaNet | `2ec802c3eac30bafda509eaa32a383b2714567de` | Existing pinned modules running in the station |
| NovaOS | `7cc8486bdf154082b4d52b957ef48a25220454aa` | Measured sources, two successor locks, dialogue and reader |
| NovaOS | `cc27f877f2225554071d83df7829aab853067a22` | Host orchestration of Q35, optional clock and series reader |

The seven remaining locks match 1ada9240. No selector change. Subsequent reports and calculations retain the original execution revisions. [Results](resultats.json) identify receipts, binaries, images, serial logs and readers by profile.

## Traffic through the broker

In each of ten new-profile boots (nine Q35 and one ArmVirt), four distinct groups execute the same dialogue. Each group consists of three processes running one ELF. The station–driver channel carries frames. Between driver and peer all payloads go through the broker. Station and peer share codecs. An [independent reference](../../../tests/vtd_natif/fil_net2.py) and [reader](../../../tests/vtd_natif/lire_net2.py) check the 46 functional and warm-up frames at all three user points, including 26 TX and 20 RX. Another 384 load pairs are reconciled by counts and FNV-1a 64 (`e284698f63254f24`) across kernel, three roles and reader. This aggregate comparison is non-cryptographic.

| Replayed on both profiles and ISAs | Observation and limit |
|---|---|
| IPv4 | ARP and neighbour, matched ICMP echo, duplicate ignored on a local segment |
| IPv6 | NDP and ICMPv6 echo, no routing or SLAAC qualification |
| DHCP | DORA v4 and Solicit, Advertise, Request, Reply v6. Address and server checked, wrong transaction rejected. No long renewal |
| DNS | nova.test, A over v4 and AAAA over v6, TTL 60, wrong identifier rejected |
| UDP | One deliberate delivery loss per family despite TX credit, then recovery echo |
| TCP | First SYN ignored in each family, retransmission, exact 11-byte echo, close and final ACK without reply. Logical fixture time |

Each cycle settles **410 TX and 404 RX**, respectively 71,434 and 71,066 bytes excluding FCS. UDP, SYN and ACK explain the six missing replies. Ring indices wrap. Counts exclude the last uncertain operation. Local completion alone carries no delivery guarantee.

## Exit, link and memory

- Before TX 27 the represented link drops with no outstanding loan. Both Port and broker refuse. Transmission resumes under the same lease. No real PHY negotiation.
- TGP 10 and ALX 11 close with zero balances and recover initial free page counts. TGP 12 and ALX 13 each leave one TX and one RX loan open. The wait expires and the driver voluntarily exits without retiring. The kernel retains the 4 KiB frame, comparison copy and lease. Post-exit checks confirm bytes and rejection of old calls. No reuse.
- Free page difference from pre-launch to loaded sample, 234–235 Q35 and 247 ArmVirt. Each uncertain exit leaves three fewer free pages, six per VM. This includes accounting and measures neither peak usage nor the frame alone. The separate historical witness keeps seven frames.
- [Contract limits](contrat.en.md) include a single outstanding exchange, no forced asynchronous termination and no physical drain proof.

## ALX x86_64

[Lot 2](../v025-net2/mesures.md) measured 11, 11, 11 ticks direct and 26, 28, 13 with the NovaNet session at 256 bytes. One boot per revision. Here six paired blocks cover all permutations of the three builds in ordinary TCG. Each point is the median of three batches of 64 sequential constant-payload UDP4 round trips. Port order is fixed, TGP then ALX. Interrupted cycles contribute no second samples. One inactive store copy spans the series with initialisation at first boot. Three further blocks balance positions under the virtual clock `-icount shift=1,align=off,sleep=off`. This condition uses instructions for virtual time and lacks hardware cycle accuracy ([QEMU](https://www.qemu.org/docs/master/devel/tcg-icount.html)).

| ALX 256, ordinary TCG | Median ticks [min, max] | MAD | µs per round trip | Useful bytes/s each way |
|---|---:|---:|---:|---:|
| direct | 11.5 [11, 12] | 0.5 | 718.75 | 356,174 |
| net2 | 11.5 [10, 12] | 0.5 | 718.75 | 356,174 |
| net3 | 8.5 [8, 9] | 0.5 | 531.25 | 481,882 |

Paired net2 minus direct median zero, range −2 to +1. Net3 minus net2 median −3, range −4 to −1. Under icount all three medians are 10 at 256 and 5 at 16 for both ports. **The earlier large slowdown did not recur. Its cause remains unknown.** Findings are consistent with host or TCG variation. Neither a persistent ALX regression nor physical acceleration is established. Rebuilt baseline actors and receipts match their respective earlier hashes. Kernels and images differ. Comparisons therefore use the three current builds. No protection changed for speed.

Guest clock 250 Hz, 4 ms steps. For median duration t ticks, batch mean per exchange is 62.5 × t µs and useful rate per direction at that time is 16,000 × size / t. Includes IPC, copies, scheduling and barriers. The first 16-byte batch in the new path also includes the link transition. No individual percentiles, saturation rate, isolated wall time or wire projection. [All series and dispersion](mesures.md).

## Qualification and limits

- 27 comparative Q35 boots, one new ArmVirt boot and two additional [net2 witness](temoin.json) boots rebuilt with the new locks. All 30 match the 1,771 BAIL lines of the [PCIe lot](../v025-pcie-voisins/isolation.json) for their ISA. Nine cycles, 18 processes, two returns and seven retentions. Both additional boots retain the historical dialogue. One mutated trace per ISA and candidate profile, 166 net3 or 71 net2 refusals plus 30 BAIL per trace. These are reader checks.
- Native Darwin ARM64 and Rosetta x86_64, per ISA, 2 dialogue tests, core 7, automatic 16, configuration 9, TCP 15, UDP 10, drivers 48 ordinary and two separate private checks, passive replay 8, handover 5, VT-d unit 51. Recomputed paths unchanged. No further physical collection.
- Nine common assembly tests, two succession cases with expected refusals, nine ABI checks and five record checks passed. Private index of 898 paths, 257 rows, 17 domains, 48 selectors, 12 FR/EN pairs.
- One vCPU and 384 MiB exercise the small profile and balances. New frames use the existing allocator. No translation or RAM-dependent sizing change. 4, 16, 32, 64 and 128 GiB omitted with no extension to those sizes. SMP, UTM, full menus, physical boot, other hardware campaigns and physical performance untested. Laboratory review only.

## Remaining decisions

1. Proposed next step for both cards. Drop the link with TX credit and RX loan outstanding. Attribute late completion and recovery by generation. Require a single proven return or retention without reuse. Then exercise asynchronous exit at the same boundaries.
2. Dynabook I219-V13. Keep 40 refusals. Establish continuous protection from first allocations, targeted B117 withdrawal preserving H72/NVMe and H406, PI/GCD authority and exclusive BAR coverage including decoders, aliases and SMM/ME agents. Check MAC/PHY idle, SWFLAG, IRQ and drain before bounded exchange.
3. MSI E2400. Keep 30 ACS/P2P refusals and GM107 veto. Require initial protection, bilateral separation including GPU and storage, targeted B51 withdrawal compatible with B72/H219, H23 and SATA, MAC/PHY idle, MSI delivery with INTx masked, timeout without IRQ and drain. No exchange until proven.
4. Both machines require separate approval before activation and physical network qualification. Autonomous NVMe/SATA continuity belongs to the next PCIe mandate. Official roadmap, freeze 33bfa7c6 and suspended work unchanged.
