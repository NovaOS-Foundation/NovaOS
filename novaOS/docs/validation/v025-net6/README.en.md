# Ethernet 6 · Revocation and reuse on Q35

10 December 2026 · [Français](README.md) · [TGP and ALX contracts](contracts.md) · [Sources](sources.md) · [Replay](reproduire.md)

**Lab decision.** Each new uncertain shutdown retains all eight active lease frames. Only the nominal reuse control establishes safe reuse within its profile. No Live access. A8 stays closed and v0.25.0 remains open.

| Dépôt / Repository | Base | Mesure / Measurement |
|---|---|---|
| NovaOS | `d18fdc5204225166734e3f1bcb13ee58e666bf46` | `bbbac7f02d47738dac532e555632b2ad81035af2` (F), `f1db5cb7443b8a71768d373b53edff1da4c8a6ed` (I, G) |
| NovaKernel | `4a5d294a654b3bebbdd731ca517b6f25d7015f4f` | `5cb1b9cda7321dd27bfe0ffed4037068e754ed13` |
| NovaDrivers | `b45d81074acc65425c54c52d57370d24b0d0ab0e` | = |
| NovaNet | `2ec802c3eac30bafda509eaa32a383b2714567de` | = |

| SHA-256 | Objet / Object |
|---|---|
| `88b92ea1471d79e8a08427a032f0fe4f1c50ef0cfe917b00d0553fac97f1b3e3` | novakernel.lock.json |
| `2189e4dbbe60f33d53c533c0f36112c78a6f71b6dd5eb53e9454bbc6c5272fbe` | F/I Cargo ELF |
| `6ddc7a009ddf3a3fa932a60c8a8cd14d63e6b893360236903f5fc974931af02e` | F/I 82574-natif.elf |
| `51b5ee7def74cff14efd4f16f34336d282b2dc3ea31804b3eca1f2bd813f32df` | F/I NOVAOS.ELF |

[F](resultats.json) · [I](trace.json) · [G](temoins.json) · [SHA-256](SHA256SUMS)

Only the Kernel lock changed, in two steps through `a8c8bea2afec9cf54617b30e1e96b2f54325b1cb`. Changes cover the Q35 broker and harness, selection of the driver exit path, collectors and readers. The review tip adds this dossier and recipe. Measurements belong to the revisions above. Two exploratory boots at b03b54f3 and three at a906105b are excluded from final counts.

## Emulated 82574L

QEMU 11.1.4, Q35 x86_64, one vCPU, VT-d, Ring 3 driver and local peer. F covers 12 historical profiles, three new ones and ten memory variants. I repeats only the three new ones at 384 MiB with four model trace events enabled through QMP. The images match. Log prefixes, memory and table reads, peer traffic and neighbour counters bound observations. Neither DD nor MSI carries the software incarnation.

### Death before DD · passed for an unconsumed submission

In `multi-attente` the privileged fixture keeps TX disabled from setup with RX enabled. PID 1, incarnation 1, epoch 2 submits and actually exits through an invalid instruction. TDT and RDT reach 1, heads remain 0. No DD, wire traffic, IRQ or credit return. The RX loan remains outstanding. The trace shows the tail write followed by TX Disabled and no TX descriptor read. Both other controls observe TX and RX fetches. Owner loss revokes rights, clears bus mastering, acknowledges IRQ invalidation at WAIT 8 and retains domain 1. Quarantine blocks readmission and release.

**Not run between TX fetch and DD.** In this model version consumption and normal writeback use the synchronous transmit path. The bench provides no reproducible suspension there. DD was never cleared or reconstructed. Whether data had already left in that window remains untested.

### After sealing · passed for the specified stimuli

The logical seal in `multi-scelle` follows revocation, settlement of both DD results, queue shutdown, masking, bus cutoff and PCIe check, IRTE removal, IEC WAIT 8 and APIC check, context and IOTLB invalidations at WAIT 9 and 10, with the domain absent. IRQ accounting moves from draining to closed. Port and unit locks remain held. The owner slot, vector and pages remain reserved pending the return decision.

- Between stages 13 and 14 an actual TARD frame enters through the local peer. No further RX fetch or delivery observed. Separately the guest harness calls `signaler(true)`. This software injection after sealing sets a sticky incident without increasing the count (2 in F, 4 in I). An extra check denies release, exit 12. The final false IEC flag refers to the second purge. The first was acknowledged.
- In `multi-pendant-msix`, **before** sealing, strict drain counts reach 2 then 4. Vector 0 is masked and the fixture requests TXQ0 through ICS. The emulated PBA goes from 0 to 1 and stays pending. Announcement without additional remap or IRQ. Denial at stage 17, close denied, exit 5. Context retained. The bench latches the pending condition with `IRQ.bloquer()` at the first positive read. The PBA cannot be singled out as the sole cause of the entire quarantine.
- The historical `retard` control receives after revocation but before cutoff, count 2 to 3. **Not run** for a prior DMA transaction or hardware IRQ actually completing after sealing. No such operation survives the verified purges in this fixture. A final incident check offers no guarantee against a source still capable of acting later. Any counterexample to exclusion would suspend dependent reuse.

In all three denials no new generation runs. Four translation frames and four ring or buffer frames remain identified and reserved, zero of eight returned. No transferred credit. The VirtIO neighbour progresses (134, 134, 136 final reads in I in waiting, sealed, pending order) and completes withdrawal. Witnesses intact, no additional write or FLUSH. An early working reader mixed six cold returns with the active balance. Two separate assertions corrected it before delivery. No prior product defect attributed. Offline readers reject 30 historical alterations, 42 new ones and three QMP chronology mutations. Checking the 42 again on I does not double coverage.

### Live owner · denial passed

In both `multi-neuf` closes, after safe page release but before returning to the living caller, the privileged fixture re-enters the actual admission gate. Owner slot still held, rights cleared, denial before PID reservation or installation. An actual repeated Ring 3 PORTAL close (4) receives REVOKED (10). Exit, join and owner release precede PID 2, incarnation 2, epoch 4 and a fresh exchange. The broker rejects the old title. This serialized test introduces no second concurrent owner. The former process did not retry stale TX or RX.

## Decisions at each boundary

The [broker reader](../../../tests/vtd_natif/relire_tardif.py) and [QMP checks](controle.py) track the same frames from the initial domain. In all three denials PID 1, incarnation 1, epoch 2 loses its right. Readmission returns Quarantined, withdrawal and collection return Denied. No old event then encounters a new holder. Denial prevents credit transfer. Sorting two active generations remains untested. Balances follow operations, descriptors and release decisions. No hardware credit counter is assumed.

| Profile | Before stop | Decisive boundary | After decision and neighbour withdrawal |
|---|---|---|---|
| waiting | TX posted, RX offered | Death without DD or frame | Route removed, domain retained, final WAIT 11 |
| sealed | NVT1 and NVR1 settled | Incident between 13 and 14 | Route and domain removed, pages still held, final WAIT 13 |
| MSI-X pending | NVT1 and NVR1 settled | PBA observed, harness latches block, denial on reread | Route removed, domain retained, final WAIT 11 |
| fresh | Two DD before normal close | Holder present without rights | After exit, another incarnation on distinct pages |
| reuse | Two DD before normal close | Purges, withdrawal, rights ended and marks checked | New traffic on the same eight frames |

Final WAIT values include neighbour withdrawal. The global fixture frame count does not measure release of the eight Ethernet frames. No case changes DD bytes to manufacture a pending operation. Restart on distinct frames also requires admission authority.

## Controls and limits

- At 384 MiB and 4, 16, 32, 64 and 128 GiB, two cycles return eight frames each. No shared frame in `multi-neuf`, all eight with checked CPU marks in `multi-reprise`. This varies page assignment. Targeted denials use 384 MiB since neither protocol nor allocator has a size variant here. Large memory results do not extend to denials.
- At 4 GiB on reuse, MSI shows 3 guest IRQs at DD for 4 remaps in cycle one, then 2/2. Cause unknown. Check origin, destination, interval and 0 < IRQ ≤ remaps. MSI-X still requires four IRQs and draining at 2 then 4. No contradiction to bounded nominal reuse observed.
- ICMP, UDP4 and the network suite including ARP, NDP, IPv4/IPv6, DHCP4/6, DNS, UDP and TCP. In the suite, 930 frames, 611 local TX and 608 delivered after three forced peer losses. Local completion does not guarantee delivery.
- G replays eight NVMe and eight AHCI cases at 384 MiB, including two verified nominal autonomous reads per controller, expected errors and denials. No concurrent load test. The larger storage matrix and pre-transfer retain only their [PCIe 2](../v025-pcie-autonome/README.md) scope, with unchanged specialized paths.
- G replays [Ethernet 4](../v025-net4/README.md) at 384 MiB on Q35 Ring 3 and ArmVirt/GICv2 EL0, ten generations 10 through 19 and 1,771 BAIL lines per ISA on RAM representations of TGP/ALX. No ArmVirt 82574L. Both controls cover shared process configuration. ALX performance was outside scope.
- Darwin ARM64 native and x86_64 Rosetta hosts. Per ISA, resources 11, tables 1, dialogue 2, base 7, automatic 16, configuration 9, TCP 15, UDP 10, ordinary driver tests 48, readback 8, handover 5, unit 51. Two private entries excluded from 48 and checked separately on inventories. All 70 paths remain denied for unproven aliases. That first reason leaves the other conditions unresolved. Nine locks, two successor chains, nine common checks, nine ABI tests, 899 paths, 257 functions, 17 domains, 48 selectors, 12 FR/EN pairs and five sheet tests. No new right. No general menu campaign or physical test in this targeted lot. No merge.

## Proposed decision

In the lab, connect the privileged final state of each queue to loans, full ring turns and IRQ causes, then to the family return check. Require an independent observation across wrap and notification loss. Keep denying release when a boundary is missing. This step awaits a decision. Separately, TX qualification after consumption would require a model exposing a pause between fetch and writeback with both boundaries observable.

Dynabook still needs guard coverage from first allocation, PI authority and BAR exclusion beyond the LGMR snapshot, control of persistent agents, NVMe preservation and MAC/PHY idle with SWFLAG return. MSI needs bidirectional ACS/P2P separation and GM107 non-interference, SATA preservation and MSI control with INTx masked. Both require bounded UEFI handover and demonstrable withdrawal before a separately authorized physical exchange. The official roadmap is unchanged.
