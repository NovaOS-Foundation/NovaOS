# NovaNet over automatic OEM rings · 12 December 2026

[Français](README.md) · [Revisions and reproduction FR/EN](reproduire.md) · [Measurements, identities and SHA-256](resultats.json)

**Accepted in the private Q35 lab profile `ethernet-oem-novanet-ram`.** Ten boots of candidate `6a279ac0`, one x86_64 ELF across both families, 384 MiB, one vCPU and `-nic none`. The isolated driver hosts the NovaNet service. A separate Ring 3 process runs the station and calls the service through IPC. Guest pages, descriptors, process capabilities, PORTAL, RECEIVE and kernel accounting are real. Partner advertisements, link, controller, guard and invalidation completions are represented in RAM. The peer is internal. No external traffic or throughput measurement.

## Acceptance matrix

Each complete dialogue covers DHCPv4 and DHCPv6, A and AAAA DNS records, ARP and NDP, IPv4 and IPv6 with ICMP echo, UDP and TCP on each IP family. One complete dialogue transfers 26 TX and 20 RX frames, 2,698 and 2,330 Ethernet bytes including padding and excluding FCS. Service and client read the current link in bit/s, checked statistics and closed the session. The kernel checked the RAM neighbour at each decision.

| Scenario per family | Full duplex link | TGP/I219 | ALX/E2400 | Disposition per family |
|---|---|---|---|---|
| `nova-mille` | 1,000 Mbit/s | complete | complete | 1 release |
| `nova-cent` | 100 Mbit/s | complete | complete | 1 release |
| `nova-dix` | 10 Mbit/s | complete | complete | 1 release |
| `nova-reprise` | 1,000 → down → 100 Mbit/s | 2 complete | 2 complete | 2 successive leases, one release each |
| `nova-due` | 100 Mbit/s then down | RX 1 due | RX 1 due | retained, readmission denied |

Local capabilities stay fixed on port 71. The partner advertisements vary. `lien_oem.rs` and the existing copper mode selection code drive the proposal, MAC readback and single activation after copying the response. No multigigabit mode is attributed to these OEM devices.

In `nova-reprise`, the first driver/client PIDs are 1/4, incarnation and lease epoch 1, SEND capability `4611686018427387905`. The old lease rejects new submissions even after link recovery. After its release the PIDs are 5/8, incarnation and epoch 2, capability `4611686018427387911`. Same boot and RAM unit `13ef2000`, new pages, old capability and stale notification rejected, empty receive queue. The command queue advances from 1–5 to 6–10. [NET4SVC1](../v025-renegociation/README.md) exercises in-place renegotiation separately.

## Path and evidence

1. NovaKernel `thread_probe.rs::installer_client` allocates the channels. The driver owns the lease capability. NovaNet `backend.rs::oem` uses the service `Endpoint` and handles NEGOTIATE, OPEN and SET_LINK internally. The private `OEMSVC01` client has TX, RX and observation only. The existing channels carry fragments. The client cannot access DMA slots.
2. NovaDrivers `Port::reseau_oem`, `confirmer_oem`, `silicium::trame_oem` and [station_oem](../../../tests/ethernet_pci/net2/station_oem.rs) bind the lease policy separately from NET2. Station and peer addresses are `52:54:00:12:34:56` and `02:4e:56:00:00:01`. TX broadcast ARP/DHCPv4 and solicited NDP or DHCPv6 groups are limited to the required exchanges. Direction, port pairs, protocol fields, 60–1,514 byte lengths and zero padding are checked. Previous defaults are preserved.
3. `acteur.rs::invite_oem` uses the same Port, `Depot<RecuPrive>`, persistent holder and rings. One outstanding operation per direction. [Regie::traiter](../../../tests/vtd_natif/invite_oem.rs) reads the TX slot and calls a [separate internal peer](../../../tests/vtd_natif/pair_novanet.rs). Only in this variant, byte 120 of the TX operation 3 reply indicates a pending response. It grants no credit. A silent TX creates no RX loan. Completion and settlement still require descriptor and journal checks. IPC waits occur outside `UNITES`.
4. The [reader](../../../tests/vtd_natif/lire_novanet_oem.py) derives the best common mode from the offers and reconstructs frames independently in Python. It compares peer and delivery bytes, sequence numbers and indices, TX before DD and RX after controller completion. TGP reports length without FCS and DD/EOP. ALX uses 8-byte RFDs and 16-byte RRDs with a four-byte length adjustment. The client decodes replies. Service and client cumulative hashes with length prefixes match (`947150a358daf691`, `29f3f28d011b47e2`), supplementing byte comparisons.

## Protocol and release checks

The [station](../../../tests/ethernet_pci/net2/pile.rs) uses the assigned DHCP addresses and DNS server on the synthetic network. It verifies A/AAAA answers for `nova.test`, resolves the neighbour and rejects repeated processing of the ICMP echo. Decoders reject the same valid replies with a foreign expected DHCP XID or DNS ID before processing the right ID. No external server participated. Deliberate UDP loss returns WOULD_BLOCK followed by a fresh request. The duplicate enqueue fails. Extra 16 and 256 byte payloads use IPv4. Both TCP connections wait out the logical retransmission timeout following first SYN loss, retransmit, exchange the 11 bytes of `novanet-tcp` and close. Silent TX ranks are 6, 8, 12, 18, 20 and 24. No TX/RX bijection is assumed.

- Per completed dialogue, 46 notices sent and received with a controlled blocked → ready transition on RX 1. A notice cannot certify descriptor completion or clear a debt. Rejections include third parties, obsolete capabilities, wrong destination, length 2,049 and duplicates. Host checks also cover foreign groups, pre-agreement loans, capacity, FCS and length discrepancies.
- In `nova-due`, link loss occurs during blocked RECEIVE. The OEM ledger records one settled TX and one outstanding RX. Purge cancels the wait and both processes exit with an aborted transaction and no completed service exchange. The neighbour is unchanged. The kernel retains 258/259 pages respectively, five tables, context, route, index 6 and vector 86.
- Across 12 leases, 10 single releases and two retained lots. Totals for submission, completion and settlement are **TX 262/262/262 and RX 202/200/200**. The offline reader rejected 1,526 field changes, 2,378 byte changes and 1,286 ordering changes.

## Failures and limits

Candidate `7f489631` failed at the first boot, `nova-mille-tgp`. Sentinels from the earlier 60 and 157 byte frames did not protect the unused suffix of the 342 byte initial DHCP frame. Operation 3 retained the lot at `[1,1,0,0,0,0]`. The exit assertion panicked after exits 255 and 12. The nine other prepared images never booted. `6a279ac0` initializes both 2,048 byte slots in each of 128 data pages per direction before exposure and checks the whole unused suffix, leaving the rings untouched. [Regression](../../../tests/vtd_natif/bords_novanet.rs) covers boundaries, mutations and excluded pages. The actor is identical in both candidates.

The first aggregate verifier compared the source loader directly with the enrolled copy. Its [regression](test_verifier.py) checks the source separately and verifies each copy with the configuration BLAKE2b. All 19 Q35 copies, including the failed boot, were compared byte for byte before removal. A host manifest path typo was also corrected in the private recipe. The [reproduction notes](reproduire.md) cover other incidents.

**v0.25.0 remains open.** More software tests could cover mid-fragment disruption, frame sizes and ring wraps within these sessions. The peer provides at most one reply per TX. Unsolicited general RX, performance, general SMP behaviour and physical devices remain unqualified. Boot guard, authenticated identities, targeted BAR handoff, MAC/PHY effects, IRQ attribution, drainage and NVMe/AHCI continuity on the PCs require their own evidence. The [historical MSI 3/4 discrepancy and old completions](../v025-tardif/README.md) retain their limitations. A8 closed. Physical mandate 3 remains unstarted.
