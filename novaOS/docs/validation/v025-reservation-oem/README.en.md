# Private Ethernet reservation · 11 December 2026

[Français](README.md) · [Recipe and revisions](reproduire.md) · [Checks](resultats.json) · [ELF comparison](produits.json)

**The broker can reserve, inspect and cancel an OEM batch under the unit lock.** The operation ends before publishing a context or route. Darwin tests represent the remapper in RAM. Both PCs still fail admission.

## Ownership and lifetime

The Kernel lock replaces only `novaOS/kernel/src/hardware/physical_dma/natif.rs`. Production installation through `installer` still requires the existing protected handoff. The host fixture supplies an initial root, an active storage neighbour and a closed Ethernet domain. It exercises these production functions.

1. `ouvrir` issues a token for the current epoch. `reservation::reserver` checks kernel boot identity, group, owner, incarnation, epoch, one recognized PCI identity and a single SID. The privileged caller must already maintain exclusive custody and protection. This safety obligation is outstanding on both PCs.
2. Under `UNITES`, the domain retains its DID. The existing router and the reservation share `vecteur_occupe`, `index_libre` and `destination_valide`. Ethernet vector ownership spans units. Indices are local to a unit. Occupancy survives route removal and quarantine. Different DIDs can use the same IOVA with different frames. Production frame exclusivity relies on `Frame::allocate` removing pages from the buddy allocator through `memory::pin_dma`.
3. `plan` checks disjoint ranges and counts distinct prefixes. `construire_prive`, shared with `preparer`, pins, initializes and checks private tables. Cache maintenance leaves the active root unchanged. Only the historical path continues to `publier_contextes`. A reservation sets `irq` and `destination_privee` with no route, present context, engine or recipient. It writes no context, IRTE, BME, BAR, MAC, hardware queue or doorbell.
4. `Recu::vue` checks identity, published structures, private words, leaves, frames, IOVAs and rights. It returns a target, intended destination and borrowed `Mapping` slice in handoff format. The receipt owns the description. The registry owns frames. No PORTAL call, hardware wait or external callback occurs under the lock. The snapshot describes that boundary. Later use requires revalidation.
5. `annuler` requires exclusive access to the receipt and a current token. Frame return, IRQ release and retirement of the token are serialized. The closed domain retains the DID. Opening again advances the epoch. Losing the receipt releases nothing. A foreign request cannot cancel a valid reservation. Detected divergence with the current receipt blocks the domain. Common failure disables the unit. Partial failure only releases allocations from the empty starting state after checking published structures. There is no global cleanup.

## Bounds and host checks

| Origin | Check and consequence |
|---|---|
| Existing private profile | One queue and 256 buffers of 2 KiB per direction, 128 device-readable TX pages and 128 device-writable RX pages. TGP has two mixed rings. ALX reads TPD and RFD, writes RRD and requires a common high address. The 8-byte RFD stride reserves a full page. Another geometry would require a revised and qualified profile. |
| Translation format | 4 KiB pages, four levels, admitted unit width. Reject zero, misaligned, overlapping, out-of-width and overflowing ranges. DID per CAP. Broker vector 0x56. The 256-entry IR table search begins at 5 and wraps through 0. Physical xAPIC destination below 255 or x2APIC excluding all ones. Encoding alone cannot prove CPU availability. |
| Existing domain budget | Data and ring pages, private tables and five service pages are charged. Standard layouts require 258 or 259 useful pages and five private tables, totalling 268 or 269 including service. The high-IOVA fixture needs nine tables and exactly 273 pages. No production quota increased. Exhaustion denies exposure. |
| Test boundary | Native source bytes and private types from the controlled assembly. The harness replaces frame allocation, register views, boot identity and locking. Any write to preexisting pages including the neighbour fails the test, even if the value stays unchanged. Host memory is coherent. |

The nine [regressions](../../../tests/vtd_natif/reservation_cas.rs) cover both plans with a page walk, competing requests and historic entry points, geometry, failures after 0, 1, N−1, N and N+4 allocations, a changed table, an active Ethernet route, changed destination or boot, high IOVAs and unit loss. The storage neighbour retains index 5 and vector 0x51. The private index is 6. Requests are serialized. SMP contention was not measured.

Each Darwin ARM64 and x86_64 Rosetta run passed 23 tests including nine new cases, compile-time rejection E0502 for cancellation with an outstanding view, 51 VT-d tests, 32 passive tests and 55 ordinary Ethernet tests. Two private cases excluded by default run through their dedicated readers. The additional `prise_sous_remise` replay is included in the 55. The initial prototype attempted to call a Q35-only operation and treated warnings in the isolated dependencies as errors. The host test uses the available entry points. Warning allowances are limited to the two imported sibling modules in the harness. Both lock-chain tests pass, including expected missing-object failures. Eight other locks, 48 selectors, 40 Dynabook and 30 MSI denials and the GM107 veto remain unchanged.

## Regression scope

With the same comparison root for both builds in this increment, loadable segments and stripped outputs match for Arm, ordinary x86, the isolated model, live-admission-a8 and photo-decodeurs. Only Arm and the model match as full ELF files. Q35 loadable segments differ. Hashes from other build roots cannot be substituted. Cross-directory reproducibility remains open. The baseline already warns that automatic stripping by rust-objcopy fails because libLLVM.dylib is missing. Explicit llvm-objcopy succeeds. No tools or settings changed.

The shared preparation and routing functions serve `port_82574` and `block/temoin_vtd`. The replay ran 25 Q35 x86_64 TCG boots with identical executables across groups. Twelve main and three late cases at 384 MiB. Two more cases at each of 4, 16, 32, 64 and 128 GiB. Eight common frames after nominal retirement in multi-reprise and eight fresh frames in multi-neuf at all six sizes. No claim of memory pressure. Zero returned and eight retained in retard, multi-piloteperdu and the three late scenarios. The multi-device storage witness progressed without extra writes or FLUSH. TX DD alone on timeout acknowledges no reception.

MSI produced 2/2 then 4/4 guest IRQs/remaps. MSI-X produced 4/4 per cycle with drain counts 2 then 4. The earlier MSI 3/4 remains unexplained. Ethernet, IPv4/IPv6, DHCPv4/v6, DNS, UDP and TCP ran with the local software peer. The trace contained 930 frames, 611 TX settlements, 608 deliveries after filtering three positions and 319 separate RX operations. The 30, 42 and 24 negative reader cases ran offline. All three campaign copies were removed under lock, with trust stores checked around each boot.

No VM invokes the OEM reservation. ArmVirt excludes this x86 native module. The separate NVMe/AHCI autonomous relay in `hardware/mod.rs::relais` under `suite-pcie` uses neither this builder nor this router. No ArmVirt or standalone relay replay. Earlier results retain their original revisions and scope on those unchanged paths. No physical menu boot.

## Boundary

The snapshot grants no custody, BAR title or active batch. Neither the closed domain nor passive delegation can publish an OEM batch. No binding was made between the 16-byte kernel boot ID and the 32-byte evidence. Joint consumption by protected handoff and active authority requires authenticated custody. No physical PORTAL hookup, observed physical IRQ purge or MAC idle proof.

[Platform conditions](../v025-garanties-admission/README.md) remain mandatory. Dynabook needs continuous DMA/IRQ protection, exclusive BAR ownership, bounded agents and handoff preserving NVMe, then MAC/PHY idle and SWFLAG. MSI also needs bidirectional isolation including GM107, SATA preservation, ALX idle and MSI delivery and purge with INTx masked. Neither death after TX consumption before DD nor an old DMA/IRQ operation completing after sealing has been demonstrated. A8 closed, v0.25.0 open. Mandate 3 has not started.
