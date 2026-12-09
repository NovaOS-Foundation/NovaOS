# Ethernet PCIe v0.25.0 · NovaOS guest on Q35

[Français](README.md) · [Both PCs](machines.en.md) · [Locks and tools](entrees.json) · [Reproduction](reproduire.md) · [Filtered observations](observations.json) · [Hashes](SHA256SUMS)

**9 December 2026. 12/12 expected outcomes on emulated 82574L. A8 remains closed and v0.25.0 remains open.** The Ring 3 driver, broker and applications come from the Foundation assembly. This work covers the harness, completion measurements and replay. No changes to drivers, kernel, boot, ABI, rights or provider locks.

## Responsibilities

- In `msix` the guest driver builds NVT1 with 16 boot correlation bytes. It submits descriptors through the port, checks NVR1 and requests closure. The privileged broker validates submission, manages queues, checks bytes and interrupts and decides withdrawal. QEMU’s e1000e model consumes descriptors and performs virtual transfers.
- The supervisor’s Python peer outside the VM receives the request over a Unix socket pair and builds NVR1. The QEMU filter captures traffic. The supervisor reconciles capture, peer journal, guest serial output, IRQ traces and QMP reads. These observations share the harness. No second guest, cable or independent trusted party. Correlation provides no authentication.
- In ICMP and UDP4 the driver serves the guest service and client through the Ethernet channel. The suite adds the SDK UDP application and guest TCP server, both exiting 0. Peer and lossy link remain external. The [NV25 model](../v025-echange-nv25/README.en.md) remains separate.

## Candidate observations

| Path | Findings |
|---|---|
| MSI-X | Invalid submission refused, valid submission admitted. Independent read of four pages in IOVA order at port close entry. Both 60-byte frames match peer and PCAP. TX DD and RX DD/end present, four IRQs and successful withdrawal. |
| No reply | The peer receives NVT1 and withholds its reply. At terminal stop the TX descriptor has DD and bytes match. RX remains free. Collection fails, the route is removed and pages remain quarantined. Emulated device completion can occur even when joint collection fails. |
| IP suite | 930 frames across both directions, 611 transmissions with ordered completions, 608 deliveries past the loss filter. TX positions 7, 8 and 25 each have local DD. Replay compares the post-loss capture and indices by direction through wraparound. 1,153 observed remappings. |
| ICMP and UDP4 | One round trip each. In UDP4 the observer distinguishes the harness’s dormant root from the new root. No conclusion for an unknown OEM root. |
| Driver loss, DMA fault, out-of-session IRQ | No restitution on driver loss even with two visible frames. DMA fault attributed to source 0038, hex page 5000, cause 6. The unexpected IRQ yields no session notification. Refusals retain the affected frames. |
| Neighbours | SATA, NVMe and xHCI refused before admission, no traffic. In `multi-faute` the network domain fault is expected. The neighbouring route and domain remain consistent. Data disk reads continue after the fault without writes or additional flushes. The internal witness remains unchanged. Terminal success records containment in this scenario. |

All four normal withdrawals completed eight WAITs, left no Ethernet context or route and returned eight marked frames to the CPU. On these four paths and timeout the VM resumed after the terminal verdict. Two samples at least two host seconds apart show BME clear, stable tables, hashes of eight pages, capture, traced event count and disk counters. Quarantine retains some pinned mappings. The guest parks after the verdict. The window covers these witnesses and sampling points only. It cannot rule out every transient transaction or establish resistance to a fresh active access after withdrawal.

## Provenance and fixes

Base `22f0da147b16d42d6440089daaf8cfad025fda77`. Comparison build at `0faad4a45f20faabd2da3ab6f3eba025c1c2a503`, final campaign at `68ab2631c3437c3228d15f214c6423e516a1426c`, tree `cde1bf29735ad2db3f62a776be5f47f65a08be23`. Review additions are documentation only. Nine unchanged locks. Receipts reflect integrator revisions and their ancestry evidence.

Two builds at the same path with fresh Cargo targets, bare-metal x86_64 profile `vtd-natif-q35`. Matching 187 distinct system paths in `novaos.d` (directories compared recursively) and 45 output entries including embedded ELF files. Same working ELF `5fd73605b274f220c508107173b1b098a2e4d70b49d520fdce2ace98b67c500e`. Same stripped ELF in each staging area `2d116b0cb5f011607f5b0df0887e72a9720cbc49fd35327819c59e80b5a48e7a`. Warnings retained, including rust-objcopy SIGABRT on the host build script (missing libLLVM.dylib). Cargo completes and explicit stripping with llvm-objcopy succeeds.

Two defects originated in the first adapter at `0faad4a4`.

1. The PID reader still looked for the lock under the historical relative root. Refused before VM start, unchanged copy removed. `a2fa09c3200ab5df9dfaf8d7ee40750372fe07ec` points the reader to the shared lock and adds a regression.
2. The twelve runs at that revision are retained separately. Creation, VM openings, trust checks and removal held the lock, but the parent also read the copy hash outside the lock. No content discrepancy or concurrent access observed. The candidate removes that read. The parent supplies the initial hash and subsequently the previous journal hash. Under lock the child checks the approval bound to the observed hash, image and scenario and checks the copy around every use. All twelve openings were repeated on this revised chain.

The first suite had 934 frames, 615 TX and 612 deliveries. The count difference is four fewer outbound TCP ACKs without payload on the candidate, two per IP family. The exact timing cause remains unknown. Both runs retain three sets of 96 rounds and the same loss positions. Neighbour read counts also vary, with two more reads after the fault in each run.

One inactive 5M copy per campaign. PK, KEK, db, dbx and policy checked. Only special initialisations permitted were `certdb=04000000` and `VendorKeysNv=01`. Original checked, removal confirmed under lock, lock released. Five reconciliation and adapter tests, four synthetic lock tests and ten rejected replay alterations. Interceptions before opening do not count as boots.

## Limits

Q35 TCG, one CPU, 384 MiB. Table walks and frame checks in this harness are bounded to that RAM. No runs or credit at 4, 16, 32, 64 or 128 GiB. No changes to common guest paths or memory settings. No new ArmVirt/GICv2, Rosetta, menu, ABI, registry or record campaign. The [thirteen historical scenarios](../v025-courtier-ethernet/qualification.md), including extended and nominal dual-domain runs, retain their original scope. New refusals and exchanges have their own observations. No physical test, active TGP or ALX, throughput qualification, installation or boot authorisation.
