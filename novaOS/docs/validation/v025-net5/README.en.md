# Ethernet v0.25.0 · lot 5 · 82574L queues and interrupts

[Français](README.md) · [Contract](contract.en.md) · [Reproduction](reproduire.md) · [Measurements](resultats.json) · [Witnesses](temoins.json)

## Proposed decision on 10 December 2026

Accept three distinct Q35 outcomes. Following complete withdrawal, a second incarnation exchanges frames using eight fresh frames or the same eight frames. Following driver loss with outstanding work, the broker retains all eight and denies readmission. A8 stays closed, v0.25.0 open and `33bfa7c6` frozen.

The executed integrator is `b39113fa1681856cbb2a96434941ac2aa20699eb`, descending from `abebb41fda87e45f64ce6fd669034a4a238f2599`. Only the Kernel lock advances, by three children from `8f20c7d3343b677b14e77ed3fcb4fbda40269d5c` to `4a5d294a654b3bebbdd731ca517b6f25d7015f4f`. In NovaKernel, `hardware/physical_dma/banc_q35.rs` checks the token and tracks allocations. `port_82574.rs` checks loss of authority before cleanup and exposes a checkpoint after cutoff. Both allocation modes belong to the Q35 fixture. NovaDrivers `b45d81074acc65425c54c52d57370d24b0d0ab0e`, NovaNet `2ec802c3eac30bafda509eaa32a383b2714567de` and the six other locks retain their identities.

## Execution

Host macOS 27.2.1 ARM64, rustc 1.99.1 (58cf8f9c3). QEMU 11.1.4 TCG x86_64 runs OVMF with the inactive store, emulated VT-d and 8086:10d3. The isolated guest driver calls PORTAL. The broker programs queues, permissions and routes, handles interrupts and checks completions. A Python peer outside the guest handles the local AF_UNIX link. The supervisor pauses the guest at known boundaries, reads tables, pages and indices, and correlates prefixes of packet captures, serial output and QEMU events. Pauses affect timing. Observers share the emulator. No performance measurement.

In the measurements, `domaines` follows broker checkpoints and `files` records ring observations. A missing route with a present DID means the domain persists. IRQ counters are cumulative. At the second installation hardware indices can still show 1 before reprogramming while pages are clear and bus mastering is off. An index alone cannot date a completion.

The [reader](../../../tests/vtd_natif/relire_bail.py) distinguishes incarnation, epoch, PID, domain and route. It compares descriptors with peer bytes. Credit and loan accounting also depends on checked broker transitions. The driver receives a copy. The observer hashes whole pages without acknowledging ICR for the kernel. Eight frames comprise four tables and four pages (two rings and two buffers). Eight slots per ring and one operation per direction bound the short test. The 13-frame domain cap covers five service frames, four tables and four network pages. A fifth page would require 14. This fixture quota forces a local refusal before allocation without exhausting global memory. Review it for any larger geometry before admission.

## Twelve boots at 384 MiB

| Path | Before, withdrawal and subsequent observations |
|---|---|
| multi-neuf | After NVT1/NVR1 and release, the CPU witness holds all eight marked frames throughout the second exchange. Empty intersection. Marks intact before return to the allocator. |
| multi-reprise | The second token exists when the witness releases its eight frames, before the second queue is installed. The ordinary allocator supplies the same eight in the same roles with four cleared network pages. New exchange and second withdrawal. |
| multi-msi, multi-msix | Two cycles per profile. No common frames between the two network allocations in these runs. Intermediate CPU marks alone could not establish this. |
| multi-piloteperdu | Actual Ring 3 #UD at PC 0x1001b45. Both DD bits already set at death. Accepted submission, uncollected TX, offered and undelivered RX. Authority revoked before cleanup. Eight retained. |
| retard | Same fault. The harness delays peer processing until loss is observed. TX DD set, RX DD clear. The peer then replies normally. The controller writes RX and remaps MSI. Guest tracking rises from 2 to 3 by the post-cutoff checkpoint. No credit returned, no loan delivered, eight retained. |
| multi-faute | Emulated VT-d records a DMA fault. Six fault-profile frames retained. Neighbour progresses. |
| irqinattendue | Out-of-session LSC, denial and quarantine, zero packets. |
| delai | One transmission, TX DD, no reply or RX DD. Collection denied, quarantine. |
| icmp, udp4 | Two packets per IPv4 round trip, closure and bounded silence check. |
| suite | Guest stack and SDK applications on the emulated controller. ARP, NDP, IPv4/IPv6, echo, DHCPv4/v6, renewal and rebinding, DNS, UDP and TCP across both families. The peer recomputes responses. Of 933 packets, the guest sent 614 and the peer received 611. The link filter drops numbers 7, 8 and 25 after transmission. All three local credits are observed. |

### Release boundaries

- In double cycles, PID/incarnation/epoch change from 1/1/2 to 2/2/4, DID from 1 to 3. After DD and collection the kernel closes submissions, masks and stops engines, checks indices and transactions, removes the route, synchronizes the vector and checks invalidations. WAIT for IEC, context still present then removed at 8/9/10 and 15/16/17. Ring 3 repeated close fails. The kernel directly checks the old collection token after installing the second queue. The original process has exited. In all four double cycles at 384 MiB both rounds carry byte-identical packets. Attribution depends on capture boundaries, new installations and drainage. Payload alone would be ambiguous.
- MSI at 384 MiB, guest counts at DD / remappings in each successive cycle. Reuse 2/2 then 4/4, fresh 4/4 then 4/4, MSI witness 4/4 then 2/2. The reader enforces source, destination, interval and a positive bound. The [historical 3/4](../v025-retrait-q35/README.md) remains unexplained. MSI-X requires four interrupts and draining at two then four.
- In retard, TDH/TDT/RDH/RDT change from 1/1/0/1 to 1/1/1/1. The end checkpoint follows bus cutoff and precedes software blocking and route invalidation. The exact side of the cutoff instruction on which completion occurred is unknown. The loss path checks IEC (WAIT 8), retained domain, Quarantined admission, Denied withdrawal and buffer access. No successor on this domain. Injection after sealing or during a valid successor and hardware TX still incomplete at death remain untested.
- In ordinary multi-device network admissions the five-page request returns Exhausted with a stable pinned count. The admissible request progresses. VirtIO neighbour reads rise from 133 to 135 after death in retard. Its domain and route persist until its own withdrawal. Stable boot and protected disk counters, no additional write or FLUSH. The boot volume already had six flushes in retard. NVMe and AHCI witnesses run separately.

## Scope and negative checks

Ten additional boots exercise both allocations at 4, 16, 32, 64 and 128 GiB, with QMP memory verification and the same loaded kernel `bc348bff3daa8e94b68917b86dd1270e29ff292b419a99221fb243839a693b2b`. Every size yields zero or eight common frames respectively. Faults, protocols and witnesses remain targeted at 384 MiB. The general allocator, common translation and physical boot paths are outside the change. Other menus, hardware and performance remain unmeasured.

Development passes at a6632028 and 04877285 are separate. At 9fe75da9 ten passes closed before suite was interrupted without a final journal and delai was omitted. Protected databases and originals were checked during recovery before closure under exclusion. The recovery check initially compared raw db bytes to a digest and then used the required digest. This incomplete run is excluded. An initial full matrix used a different loaded binary (3bd6b95e…). The paired reader rejects it. The first fixed-ELF preparation was refused before VM startup because I supplied only the kernel. The recipe also supplies the separate driver ELF and checks its unique embedding. The ten retained boots use the exact full-series executables and per-profile images.

The initial reader b39113fa accepted a decreasing read count between checkpoints and an impossible RX index before immediate loss. It only checked major counter samples and TX indices at that boundary. Offline correction aa3cbac5f3190da2a84f18350dcee68b3b7dcad1 followed at 6350cda0cbb9232e5ed54978ab17cb1afbc55aea by additional [negative checks](../../../tests/vtd_natif/test_relire_bail.py). All 30 mutations of copies are rejected, including four same-length serial substitutions with recomputed prefixes. Original observations retain their verdicts. These offline changes claim no new boots.

## Regression scope

- [PCIe 2](../v025-pcie-autonome/README.md), eight NVMe and eight AHCI boots at 384 MiB. For each, two accepted autonomous reads in nominal operation, five degraded cases and two prerequisite refusals as expected. The larger historical matrix applies to its own revision. No simultaneous load test.
- [Ethernet 4](../v025-net4/README.md), one Q35 Ring 3 and one ArmVirt/GICv2 EL0 boot at 384 MiB. Ten generations 10 through 19 and 1,771 matching BAIL lines per ISA. Rejected 783 and 30 mutations of copies per ISA. TGP/ALX use RAM representations in these guests. The 82574L path is specific to Q35. The historical ALX slowdown was not reproduced and its cause remains unknown.
- Per Darwin ISA, native ARM64 and Rosetta x86_64, resources 11, tables 1, dialogue 2, base 7, automatic 16, configuration 9, TCP 15, UDP 10, ordinary drivers 48, passive review 8, handover 5, unit 51. Two private entries skipped by the ordinary suite run separately through DMAR and route checks. All 70 refusals match.
- Nine assembled locks, two successor chains and nine common checks. Common checks reading HEAD saw aa3cbac5. Deliberately missing objects in negative copies trigger expected Git refusals. Verification index of 899 paths, nine ABI tests, 257 functions, 17 domains, 48 selectors, 12 bilingual pairs and five sheet tests. Public rights remain fixed.

## Next decision

- Dynabook I219-V13. Keep 40 refusals. Establish protection from first allocation, withdrawal of B117 while preserving H72/NVMe and H406, PI/GCD authority and exclusive BAR ownership despite aliases, decoders and persistent agents. Bind MAC/PHY idle, SWFLAG, IRQ and drainage evidence to TGP.
- MSI E2400. Keep 30 ACS/P2P refusals and the GM107 veto. Require bidirectional separation, withdrawal of B51 compatible with B72/H219, H23 and SATA, MAC/PHY idle, MSI delivery with INTx masked, timeout without IRQ and ALX drainage.
- Submit profile-specific queue closure checks bound to available observations. Retain quarantine whenever access termination is uncertain. Physical admission needs a separate decision. For the next increment check, per family, terminal indices, settled loans, residual causes and acknowledgements actually observable by the broker. Require a specific refusal for each missing item. Initial protection and routing remain independent constraints. The official roadmap retains its revision.
