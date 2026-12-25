# NovaOS v0.25.0 · Independent NovaNet reception on one OEM lease

12 December 2026 · [Français](README.md) · [Recipe and revisions](reproduire.md) · [Results and hashes](resultats.json)

**The client received 514 complete frames for 513 transmissions on each model.** The first receive preceded any local transmission. Two groups of three datagrams then arrived with the TX count unchanged. Each family completed two ring wraps on one lease and returned the resources once. A link loss with a pending loan kept the resources reserved.

## Q35 results at 384 MiB

Each row ran separately on the TGP/I219 and ALX/E2400 profiles. TX and RX show submissions, observed completions and settlements per family. Client RX counts complete deliveries only. Each second lease started during the same boot as the corresponding interruption.

| Scenario | Link in Mbit/s | TX | RX | Client RX | TGP | ALX |
|---|---:|---|---|---:|---|---|
| Long run, first lease | 1,000 | 513/513/513 | 514/514/514 | 514 | Returned | Returned |
| TX IPC interruption, first lease | 1,000 | 26/26/26 | 21/21/21 | 21 | Returned | Returned |
| New session after TX interruption | 100 | 26/26/26 | 21/21/21 | 21 | Returned | Returned |
| RX IPC interruption, first lease | 1,000 | 26/26/26 | 22/22/22 | 21 | Returned | Returned |
| New session after RX interruption | 100 | 26/26/26 | 21/21/21 | 21 | Returned | Returned |
| Link loss with RX 1 due | 100 | 0/0/0 | 1/0/0 | 0 | 258 pages retained | 259 pages retained |
| **Per family** | | **617/617/617** | **600/599/599** | **598** | **5 returned, 1 held** | **5 returned, 1 held** |

One RX descriptor was settled before copying to the client was interrupted. Another remains due because completion could not be established. The represented neighbour stayed intact across all twelve leases and eight boots. Each return left zero pages and tables, no index, context or route. On debt, the five tables, index (6, 86), context and route remained allocated. The last invalidation sequence was 2 on debt, 5 after a successful first withdrawal and 10 after the second. Queue commands and acknowledgements are modelled.

## Executed path

The private `ethernet-oem-autonome-ram` profile runs on x86_64 Q35 with one vCPU and no external network interface. The Ring 3 driver hosts NovaNet in PID 1. Its client in PID 4 uses the actual Endpoint and kernel IPC. Negotiation, configuration readback, the acquired port, private receipt, kernel deposit, held lease, pages and journal belong to one allocation. There is at most one outstanding operation per direction. The supervisor selects the profile while preserving OEM addresses and filtering. The broker checks slots, lengths and family status. A notification alone cannot settle a loan.

- NovaDrivers uses `Port::disponible_rx_oem` and the RX loan path independently of TX collection. The actor uses the same PORTAL operations for both frame sources.
- NovaNet connects `servir_autonome`, `reception_seule` and `client_autonome` to RX, release, statistics and close. Application release requires a complete client copy.
- The peer schedules offers separately from TX responses. The kernel tracks the holder and absolute RX rank. The harness injects one arrival only after observing a real block. Outside the scheduler guard, the supervisor checks the link and the RAM controller writes the descriptor. The kernel deposit processes the notice. Identity, thread and wait are checked again before delivery. No IPC wait occurs under `UNITES`.
- Commands, causes, authority and controller observations are represented. Processes, scheduling, PORTAL, RECEIVE and copies execute in the guest. The internal peer has no external connection. The offline reader has no role in the broker's decisions.

## Lengths, ranks and capacity

Seven UDP/IPv4 datagrams arrive from peer port 43,000 to port 42,001. Lengths include Ethernet headers and exclude the FCS. The first offer uses the known lab address before DHCP. The stack then exchanges ARP, IPv4, IPv6/NDP, DHCPv4/v6, DNS A/AAAA, UDP and TCP. Further UDP echoes bring TX to rank 513.

| RX | TX already submitted | Bytes | Observation |
|---|---:|---|---|
| 1 | 0 | 1,514 | First offer ready. The second offer is refused without replacing it. |
| 22, 23, 24 | 26 | 97, 96, 95 | Second offer retried after thread 2 blocked, a ready transition, message delivery and two more arrivals. |
| 26, 27, 28 | 27 | 191, 192, 193 | Three consecutive arrivals at the second copy boundary. |

One peer slot and one outstanding loan per direction are profile limits. Pressure produces an explicit refusal and requires the peer to retry. The deferred event demonstrates progress during a real wait under an imposed schedule. It establishes no hardware timing. Each long dialogue recorded 45,948 TX bytes, 47,958 RX bytes, 707 and 729 data fragments, 1,027 notices sent and received, one wake from a blocked wait and eight available credits at close. The observed counts do not imply that every future completion has a separate notice.

| Absolute TX and RX ranks | Indices in each ring | TX lengths | RX lengths |
|---|---|---|---|
| 255, 256, 257 | 254, 255, 0 | 95, 96, 97 | 104, 95, 96 |
| 511, 512, 513 | 254, 255, 0 | 95, 96, 97 | 104, 95, 96 |

RX 514 used index 1. In both directions, obsolete notice requests for 1 and 257 were rejected as 257 and 513 reused slot zero. Privileged tracking supplies the absolute rank. An identical descriptor image cannot establish the origin of a physical completion. TGP uses 16-byte descriptors. ALX uses 8-byte RFDs and 16-byte TPDs and RRDs. The readers reconcile ranks, contents, status, geometry, profile FCS handling, notices, copies and settlements.

**Boundary check correction.** The initial check in `abe19e27` assumed that a slot's entire tail retained its original sentinel. A shorter frame can legitimately leave part of the preceding frame on reuse. The new profile checks the sentinel on the first pass, then compares the suffix through byte 2,047 with an image taken before each submission. Two 2,048-byte images and two eight-byte ranks require 4,112 bytes of tracking. The permanent `queue_apres_reemploi_plus_court` test covers reuse and a corrupted tail. Short controls retain the original check.

## IPC interruptions and outstanding loans

`OEMSVC02` carries up to 96 payload bytes in a 128-byte message. Its private header checks the key, offset, total length, incarnation and epoch. A 1,514-byte frame requires 16 fragments. The client refuses 1,515 before transmission and the service checks rejection of this size on input. Host tests cover multiples of 96 and adjacent sizes within 60 through 1,514. This is IPC segmentation. IP fragmentation was outside the test.

- **TX.** The lab marker `CUT1` replaces the second fragment of a 342-byte DHCP discovery. Only 96 bytes crossed. No TX descriptor 27 was submitted. Totals stayed at 26 TX and 21 RX with 38 and 48 data fragments.
- **RX.** The 97-byte RX descriptor 22 was already settled. The interruption after one fragment left 22 service inputs and 21 application releases. The client received 21 complete frames. The incomplete copy remained private and the slot was held until closure. Fragment totals were 37 and 49.
- **New session.** Both interruptions are explicit private protocol injections. After close, link loss and return, certain withdrawal and collection, PIDs changed from 1/4 to 5/8. Incarnation and epoch advanced from 1 to 2. SEND changed from `4611686018427387905` to `4611686018427387911`. A new grant after negotiation at 100 Mbit/s allowed 26 TX and 21 RX with 37 and 48 fragments. Old requests were refused. There is no claim of in-place recovery or process death between fragments.
- **Absent frame.** A separate scenario dropped the link during RECEIVE with one outstanding RX and no TX. One wait was cancelled, no pending bit needed purging, and there was no notice or RX settlement. The allocation remained held and readmission failed.

## Remaining scope

The profile covers client reception without a local TX, pressure and ordered interruptions. Multiple operations in flight, concurrent physical arrivals and measured throughput remain outside this result. [NET4](../v025-net4/README.en.md), [OEM ring ranks](../v025-rangs-oem/README.en.md) and [late events](../v025-tardif/README.en.md) keep their own revisions and scope.

Further software work must connect progress to native transport observations, IRQ routing and verified idle and drain conditions under admitted authority. Matching bits alone cannot identify an old completion. The historical MSI 3/4 case remains unresolved. Boot authenticity, exclusivity, continuous control, authenticated identity binding and non-interference with Dynabook NVMe and MSI SATA require applicable platform evidence. The boot canaries here use VirtIO-blk. Version 0.25.0 stays open and physical mandate 3 has not started.
