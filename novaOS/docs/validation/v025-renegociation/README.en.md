# v0.25.0 · In-place renegotiation and current link queries

**12 December 2026 · Accepted scope for NET4 RAM on Q35 and ArmVirt/GICv2.** On each logical port the same guest client observed 100,000, 2,500, 100,000 and 100,000 Mbit/s, with traffic at each step. The fourth advertisement retained the speed. Each port kept its owner, loan ledger and allocation throughout, with a single initial arm. The link was modelled.

[Français](README.md) · [Recipe and revisions](reproduire.md) · [Results and hashes](resultats.json) · [Offline verifier](verifier.py)

## Implementation

The [previous tests](../v025-vitesses/README.en.md) switched leases and exercised host formats. They left two questions open. Could a link change speed in place, and would a guest client see the current speed? An opening sample cached in the conditional 82574L service cannot answer later changes. That historical path retains its scope.

1. `ethernet-renegociation-ram` extends the private multirate NET4 profile. Logical ports 1 and 2 use the TGP and ALX ring layouts. All seven rates belong to the models. The capabilities of I219, E2400 and 82574L are unchanged. Negative build tests cover A8 admission, decoder snapshots, Q35 native VT-d and OEM.
2. In NovaDrivers, `Port::renegocier_ram` stops new submissions. Port and medium capabilities stay at mask 127. Only partner advertisements vary. Under Core, `thread_probe.rs::changer` rechecks SEND title, owner, key, pages and lease. Outstanding TX or RX blocks suspension until ordinary completion. The broker requires a free bank, queue and journal agreement and no pending cause, notification bit or wait.
3. Private PORTAL operations 6–9 use a 128-byte message. The initial exchange keeps its reserved bytes zero. Subsequent requests carry the checked configuration generation in bytes 32 through 39 as a little-endian u64. The broker suspends operation, validates the proposal, configures the RAM link, reads it back and confirms. After copying the response it verifies the binding, balances and readback again before resuming. A failed transition cannot reactivate the previous mode. No IPC wait occurs under Core.
4. The driver process (role 32) hosts the private NovaNet service in `backend.rs` with the actual `ethernet_v1::protocol::Endpoint`. The client station (31) and peer (33) run in distinct processes. The service uses NEGOTIATE and OPEN, issues SET_LINK internally from the confirmed mode, then queries LINK. A client SET_LINK attempt is rejected. The client reads LINK before transmission and again after STATS. The private `NET4SVC1` messages bind sequence, configuration and the Mbit/s word with duplex to the session. LINK uses checked multiplication by 1,000,000 to obtain bit/s. The client checks both units, TX, QUERY, ACK, RX, RELEASE, statistics and CLOSE.
5. The NovaSDK `PortStatus` field remains 16 bits. `backend::statut_etroit` refuses rates from 65,536 Mbit/s before encoding a body. The client receives only a REFUSED header (12) at 100 Gbit/s and a compatible body at 2.5 Gbit/s. Host tests cover zero, 65,535, the first overflow and bit/s conversion overflow. The wide path stays private with unchanged public selectors and rights. The standalone `ethernet_82574` service still uses OUVRIR and its opening sample. No 100 Gbit/s capability is attributed to its driver.

## Guest evidence

Q35 x86_64 Ring 3 and ArmVirt/GICv2 AArch64 EL0 ran one TCG vCPU. Both used the same respective ELF at 384 MiB and 4 GiB. Each boot exercised the two ports in sequence. Numeric PIDs match across independent boots. These are the observations at 384 MiB.

| Port · lease | Client / driver-service / peer PID | SEND key | Q35 frame | ArmVirt frame |
|---|---|---|---|---|
| 1 · 10 | 43 / 44 / 45 | 4611686018427388055 | `ffff800013d6c000` | `ffff000057c34000` |
| 2 · 11 | 46 / 47 / 48 | 4611686018427388067 | `ffff800013f0f000` | `ffff000057dc3000` |

The registry virtual address `fffff00100004000` is reused after release. Identity checks use all fields and event order. TX numbers 5, 9 and 13 trigger advertisement changes. The verifier's expected rate never drives negotiation.

| Configuration | Advertisement | LINK bit/s | Q35 service TX/RX | ArmVirt service TX/RX | Cumulative TX/RX/returned |
|---|---:|---:|---:|---:|---:|
| 1 | 127 | 100,000,000,000 | 4/4 | 4/4 | 4/4/4 |
| 2 | 15 | 2,500,000,000 | 4/2 | 4/2 | 8/6/6 |
| 3 | 95 | 100,000,000,000 | 4/3 | 4/3 | 12/9/9 |
| 4 | 127 | 100,000,000,000 | 4/4 | 4/4 | 16/13/13 |

Counts are per port. The first 16 TX and 13 RX go through the service. After its session closes, the same NET4 port handles another 10 TX and 7 RX followed by 384 UDP pairs. The reader matches frame bytes across three actors for all 26 dialogue TX and 20 RX, then checks lengths, counts and fingerprints of the repetitions. Each lease settles 410 TX and 404 RX, totalling 71,434 and 71,066 bytes. The dialogue includes requests that do not elicit a reply.

| Mbit/s | Leases | Q35 settled TX/RX | ArmVirt settled TX/RX |
|---:|---|---:|---:|
| 10 | 16 | 410/404 | 410/404 |
| 100 | 12, 17 | 820/808 | 820/808 |
| 1,000 | 13 | 410/404 | 410/404 |
| 2,500 | 10, 11, 18 | 418/408 | 418/408 |
| 5,000 | 19 | 410/404 | 410/404 |
| 10,000 | 14 | 410/404 | 410/404 |
| 100,000 | 10, 11, 15 | 1,222/1,208 | 1,222/1,208 |

Each boot of the new profile covers selection, configuration, active operation and bidirectional traffic at all seven rates. Guest service queries cover the two rates in the first table. The other rates exercise NET4 and host format checks. Repetitions count towards their effective link rate. Retained debts are excluded from settlements.

At 384 MiB across ten leases, 16-byte and 256-byte UDP repetitions yielded 292,571–341,333 and 2,520,615–2,808,686 useful bit/s per direction on Q35 and 236,308–409,600 and 2,457,600–3,389,793 on ArmVirt. Guest tick estimates cover three rounds of 64 round trips per size outside the service session. They measure neither PHY performance nor line capacity.

## Negative evidence and limits

- An old acknowledgement, inconsistent duplex and duplicate confirmation are rejected. During suspension and after resumption the supervisor attempts to report a settled TX cause through `Livraison::verifier`. Results are REVOKED then REFUSED, with no credit awarded. Event order was forced. No hardware interrupt was injected. A later indistinguishable assertion of the same bit during another outstanding operation remains outside this evidence.
- The guest rejects an empty intersection before the initial arm. Host checks cover loss of agreement mid-transition, failed confirmation and counter exhaustion. A modelled link break or driver loss precludes resuming under the old title. Leases 12 and 13 (peer-forced link loss through operation 35, then driver death) and 16 and 17 (revocation) retain one debt per direction. Admissions 14, 15, 18 and 19 use distinct resources. Six single releases, four retained leases, no reuse of retained pages. Traffic after this break uses another allocation. Release and reassignment of the same allocation after loss remain outside this result.
- Each renegotiation series records 8,140 harvests, 10 wakeups, 12 duplicates and 37 purges on NET4. At 384 MiB per ISA, offline readers reject 626 chronology changes, 47 specific series changes, 793 NET4, 30 isolation, 54 page and 20 notification alterations. Guest execution uses one vCPU with controlled ordering.
- Historical death between TX consumption and DD, late DMA/IRQ after sealing and the MSI 3/4 reservation remain open. No PC authentication, physical negotiation or drainage is qualified. Actual multirate controllers and a public wide client remain separate work. A8 closed, v0.25.0 open, physical mandate 3 not started.

[Regression tests, incidents, integration and retention](reproduire.md#reception)
