# Q35 82574L — From interrupt to lease withdrawal

11 December 2026 · [Français](README.md) · [Procedure](reproduire.md) · [Filtered observations](resultats.json)

## Executed path

At `470c46a8` the TGP/ALX model published from the peer in `thread_probe.rs`. The emulated 82574L already used interrupt remapping and an Ethernet vector counter. Its driver harvested through PORTAL without receiving a notification. These changes apply to the x86 Q35 bench and its native actor only. The peer, QEMU, ABI, permitted routes and LAPIC handler remain unchanged.

1. From the admitted port, NovaKernel binds the process and PORTAL key, incarnation, SID 56, remapping index and MSI or MSI-X mode. It installs a private receive-only root in configuration slot 11. The driver has no send right on this endpoint.
2. The port samples the counter immediately before the TDT doorbell. QEMU processes descriptors and raises interrupts. On the BSP, the existing handler checks vector 0x56 and ISR state, updates the atomic count and issues EOI. It takes no additional port or IPC lock. EOI before deferred processing follows from code order on this BSP. The reader does not independently probe the EOI write.
3. The submission path and the parent awaiting driver termination check this progress. A parent pass with no progress publishes nothing. Deferred processing retains identities and counters without DMA queue pointers. Under scheduler exclusion it validates state before `add_notification`, `signal_heads` and `flush_ipc`. For MSI-X the bench defers publication until the thread blocks on the matching IPC cookie and checks that it becomes ready. This software barrier does not delay device MSI-X generation.
4. The Ring 3 driver calls `receive_for(config(11), 2500)` and checks type, bit 1 and all other fields. A notification prompts queue inspection. It identifies no descriptor. The broker rejects premature and repeated harvests on paired exchanges. Only a successful PORTAL 3 after DD, index and cause checks settles the operation. In the network suite the notification covers TX. Separate RX harvesting through PORTAL 6 checks its own progress. Device acknowledgement, EOI and bit consumption are distinct.
5. Normal close requires no outstanding submission, notification, bit or wait on the root. The broker closes it and checks removal before existing device withdrawal. On death, process cleanup purges the destination. Purging never authorizes DMA release by itself. Freeze, queue, route, domain and invalidation checks still apply. This endpoint profile requires at least one settled operation for normal close.

Measured provider sources under `novaOS/` include NovaKernel `kernel/src/hardware/physical_dma/port_82574.rs`, `kernel/src/sched/process/ipc/liaison_ethernet.rs` (module `avis`), `ipc/mod.rs` and `syscall.rs` under `kernel/src/sched/process/`, and NovaDrivers `user/ethernet-pci/natif.rs`. The explicit `irq82574` observation profile keeps the historical `bail5` profile separate.

## Evidence and limits

For both generations of the two-cycle profiles, TCG stops observe registers, the 160-byte message, the privileged counter and prefixes of serial, QEMU and capture logs. The reader reconciles these with observed routes and the lot 5 and 6 checkpoints. Stops perturb timing. No performance inference follows. Previous-generation rejection is an internal deferred delivery call during the next submission. The first driver repeats close and tries receiving on its old right before exiting. No capability transfer or old holder survives into the second lease.

| Dépôt / Repository | Révision mesurée / Measured commit |
|---|---|
| NovaOS | `ef834e2ea041f020f3eba5ad908b073146604091` |
| NovaKernel | `a419c3b953520d7e4a10a2dd74a0ae15193342de` |
| NovaDrivers | `e166f119f2294446e3767ccb8ce14d7d8847be97` |
| NovaNet | `2ec802c3eac30bafda509eaa32a383b2714567de` |

| SHA-256 | |
|---|---|
| Foundation | `60577e6a1149f54508a8e643af315d6dce610f1c48ae023e9599286c45faf8d4` |
| ELF NovaKernel | `f822512bb236eeb4c6bad6b47787cd6a406be93c29f3e98dc239912c36dd7358` |
| NovaKernel chargé / loaded | `c3c3589af5ed6a810e221f80e6c6e4e1a9c19dc75ce3c39964a0e78a76a4af58` |
| ELF Ring 3 | `d832fa3fbdbbbb6656bf5ee32ef2dbf10a64a613fcfd7dc7f310222d186b2814` |

This revision ran 25 Q35 x86_64 TCG boots, including 12 main and 3 late profiles at 384 MiB. The ten other boots replay both frame policies at 4, 16, 32, 64 and 128 GiB using identical verified binaries. Configured RAM establishes neither pressure nor use of all high pages.

| Scenario | Observation and decision |
|---|---|
| multi-msi | Two publications before waiting. At DD, 4 IRQs for 4 remaps then 2 for 2. Per-cycle rule of 1 through N for N remaps. |
| multi-msix | Two blocked-thread wakeups. Each cycle has two remaps on return from RECEIVE and four IRQs at completion. Drain at 2 then 4. One settlement per exchange. |
| multi-reprise, multi-neuf | Eight frames released per cycle. Eight common frames across incarnations in the first profile and none in the second at all six sizes. Identities 1 then 2, domains 1 then 3. At 384 MiB, WAIT 8/9/10 then 15/16/17. Repeated close denied (10), stale RECEIVE denied (5). |
| multi-piloteperdu, retard | Deliberate invalid instruction, actual Ring 3 process death. In each case one unread bit purged, zero settlements, eight frames held and readmission denied. In retard the count goes from 2 to 3 after revocation and before cutoff. |
| multi-attente | Bench disables TX, request submitted, no TX consumption, DD, notification or settlement. Actual death, eight frames held. |
| multi-pendant-msix | After settlement the bench masks the vector and requests TXQ0 via ICS. Emulated pending PBA before sealing, no new notification. Eight frames held. |
| multi-scelle | After settlement a peer frame and a separate software call to the tracker after sealing. Quarantine, eight frames held. No proof of an old hardware IRQ. |
| multi-faute, irqinattendue | DMA fault and unexpected interrupt without endpoint installation or delivery. |
| icmp, udp4, delai | Two successful exchanges. In the third case notification and TX DD, no RX DD, no combined settlement and no release. |
| suite | ARP, NDP, IPv4/IPv6, echo, DHCPv4/v6, DNS, UDP and TCP with the local peer. 611 TX settled, 608 delivered after filtering ranks 7, 8 and 25, 319 separate RX, 930 captured frames. |

The storage witness in multi-device profiles advances in 512-byte reads with no writes or additional FLUSH. Internal and boot volume counters remain unchanged at the observed boundaries. The two historical readers reject 30 and 42 mutations and the new reader rejects 24 offline counterexamples. A repeated collection call runs in the guest. The forged double settlement is an offline mutation.

On Darwin ARM64 and x86_64 Rosetta, per architecture, 54 tests passed. Two private checks excluded from that invocation were handled separately by the DMAR and path recipes. Readers compare 36 programming cases, 76 short withdrawals and 103 historical cases. Two chain tests, nine ABI tests and five catalogue checks pass. Nine locks checked, only Kernel and Drivers advanced. The registry retains 48 selectors and 12 pairs of reference sheets. The autonomous broker was also compiled.

### Corrections and provenance

The five preliminary boots at `3299a95ce37000a2f02e168774d526c1e59d6dc0` and 25 boots of the first candidate `ec2fe27240cbc01970922a5ea8d408b5acbeeb90` are separate from the final results. The first Kernel change `4e6a4fa6e64fb1a0bfe990cc03ab31ff59396992` shifted two generated links to `syscall.rs` (0x10043, 0x10045). The regeneration failure is retained. Moving the private command into `avis` restored the links without SDK changes. The recipe checks the registry before each group. The import collision between the host reader and lot 6's `campagne.py` was reproduced and fixed offline. The reader now checks the loaded path. A host build script stripping warning (`rust-objcopy`, missing libLLVM) did not prevent generation of the verified ELF files. No toolchain change.

## Closure scope

This advances the remapped interrupt, scheduling, receive and settlement path for the emulated 82574L. Historical [TGP/ALX](../v025-notifications/README.md) and [storage](../v025-pages-anneaux/README.md) evidence remains attributed to its own revisions. ArmVirt, autonomous storage providers, corresponding EFI modes and the common interrupt handler do not consume this Q35 adaptation. No fresh ArmVirt boots, autonomous NVMe/AHCI tests, physical menu tests or memory pressure campaign. No Arm MSI evidence.

Actual hardware MSI loss or duplication, death after TX consumption before DD and hardware completion of old DMA or IRQ after sealing remain unproved. The historical MSI 3/4 observation remains unexplained. A timeout alone never permits release. TGP still needs initial and continuous DMA protection, BAR ownership, agent and handover control, NVMe preservation and MAC/PHY/SWFLAG observations. ALX still needs bidirectional isolation, GM107 non-interference, SATA protection and MSI evidence with INTx masked. All 70 refusals, GM107 veto and absence of a Live path stand. A8 closed, v0.25 open.
