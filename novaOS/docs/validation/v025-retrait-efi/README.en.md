# Cooperative UEFI withdrawal and buffer retention

10 December 2026 · [Français](README.md) · [Qualification and commands](reproduire.md) · [Measurements](mesures.json) · [References](sources.md)

**Two model closures and thirteen quarantines.** Limine started a standalone NovaKernel ELF in each of fifteen x64 Q35 boots at 384 MiB. The kernel found both reserved pages after EFI exit, including on refusal. All pages stayed outside the allocator. This bench has no Ethernet device.

## What ran

1. Before loading the test driver the application reserves two consecutive ACPI NVS pages at 96 MiB. One holds the handover record. The other carries a pattern checked across all 4,096 bytes. The fixed address and generation 17 apply to one lease in a fresh VM.
2. OVMF loads one image with two DriverBinding instances. Two distinct private controllers open the same child. The first binding also has an auxiliary opening. The application checks callback ranges and records Block I/O openings. DisconnectController targets the first parent and child. The second binding and edge must survive. The image stays loaded.
3. At four boundaries (before, child Stop, parent Stop, return) an EFI allocation at the payload address must fail. The bench rereads the contents, surviving parent and storage openings. A fifth allocation must still fail after accounting. The three observed Block I/O handles count interfaces. The virtual disk is read-only and hashed before and after each boot.
4. The driver reads the borrowed page and requests its return. The private custodian replies NOT_READY. FreePool actually releases the CPU descriptor holding address and generation in 14 cases. Case 14 retains the descriptor too. Case 3 moves the request and descriptor release to the first Stop. The custodian retains the payload. No firmware service is intercepted.
5. The relay checksums the 32-word record, keeps a separate late-event witness and starts Limine. An ExitBootServices notification checks the pattern. The dedicated kernel profile requires the Keep IOMMU response and lab scenario. After memory initialization it checks exclusive NVS coverage in the Limine map and reads both pages through temporary RO/NX mappings. It checks the single notification, contents, checksum and counts. An external reader reconstructs the record from debugcon and compares all 32 words with kernel serial output.

## Standalone results

| Case | Observation | Decision |
|---|---|---|
| 0, 3 | Target detached, normal or early return deferred, both model balances closed | Model closed, pages held |
| 1 | Child detached, parent Stop DEVICE_ERROR, dispatcher NOT_FOUND, two openings left | Quarantine |
| 2, 11 | Success with two or all three openings left | Quarantine |
| 4, 5 | Pending model DMA transaction or IRQ notification | Quarantine |
| 6, 12 | Neighbour route or DMA generation changed transiently and restored in the model | Persistent quarantine |
| 7 | Deliberately corrupted in-memory checksum | Kernel refusal |
| 8 | Auxiliary opening survives success | Quarantine |
| 9, 10 | Stale generation or duplicate request | Quarantine |
| 13 | Bench injects late request after sealing, original record intact | Kernel refusal |
| 14 | No return request or descriptor release | Quarantine |

Case 3 also passed at 4, 16, 32, 64 and 128 GiB with identical image bytes. This checks low reservation at boot. Memory pressure was outside scope.

## Security limits

Producer and driver cooperate inside the same privileged EFI environment. The kernel is a separate executable. The reader depends on recorded observations. Checksums do not authenticate the producer or firmware. Opening snapshots surround Stop without continuous observation through Limine. Pattern checks sample integrity. The late counter covers instrumented callbacks. The constant generation provides no cross-boot freshness.

Translations, routes, neighbour reservations, transactions, interrupts and acknowledgements are **RAM models**. An observed loss remains recorded after restoration. Neither VT-d programming nor physical MSI delivery was established. The Limine response cannot certify isolation. There was no active driver handover, page recycling or physical FreeBuffer call. An OEM driver able to free pages outside the private pool remains inadmissible. Refuse before Stop unless allocation has been controlled from the start.

The stale EFI key path ran separately. The standalone handover makes no claim about retries inside Limine. Historical cold and dormant paths, Live requirements and public ABI remain unchanged.

## Driver impact

TGP and ALX actors now check absolute series counts before offering a balance. For N completed series this RAM IPC profile requires TX [N,N], RX [N,N+1] and last delivered sequence N. A matching lease can still request shutdown on mismatch. The actor withholds the balance. The outstanding RX loan remains in the broker ledger. This private rule imposes no one-to-one MSI requirement on silicon. Ring 3 and EL0 runs are separate from EFI handover.

## Machine decisions

**Dynabook Tecra A50-J, I219-V13.** The [nine pages](../v025-p25-2b/resultats/README.md) motivate two bindings sharing an image and a child with multiple parents. The bench reproduces that minimal pattern. Resolve outside openings of B117 and other agents, preserve H72/NVMe and root H406. Establish PI/GCD authority, BAR exclusivity, decoder and alias coverage, persistent agent limits and continuous DMA/IRQ custody from the earliest pages. Identify actual SNP/PXE allocators and demonstrate retention before callbacks, then MAC/PHY quiescence, SWFLAG handling and terminal invalidations. All 40 directions remain refused.

**MSI GE62 6QC, E2400.** The operator attributes the [tenth photograph](msi.txt) to MSI. Running Dynabook-only P25-2B here departed from protocol. The expected STOP HORS CIBLE DYNABOOK refusal is confirmed on page 1/1 with a verified checksum. The message alone cannot identify the machine. A displayed shutdown request cannot confirm shutdown. Written image, media checks, menu, BIOS, Secure Boot, cable, timing, incidents and return remain individually unconfirmed. No further manager observation. Retain the [P25-2 findings](../v025-p25-2/resultats/README.md), H219/B72, H23 and SATA. Resolve B51 dependencies, aliases, decoders and bidirectional ACS/P2P isolation including GM107. Require controlled MSI delivery with INTx masked, continuous custody and drainage. All 30 directions remain refused and the GM107 veto stands.

**Proposed decision.** Prioritize a producer controlling actual allocation before the first loan and preventing reuse through Stop and EFI retries. Compare the broker page ledger with installed translations and completed invalidations in the lab while preserving storage. If the original owner or allocator escapes custody, require a different demonstrable handover chain. Then qualify chip-specific acquisition and withdrawal before separately requesting a bounded exchange with peer reconciliation and return. No new physical trial is proposed.

A8 closed. v0.25.0 open. Freeze 33bfa7c6 retained. No publication or merge.
