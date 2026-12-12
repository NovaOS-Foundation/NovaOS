# v0.25 · Ethernet withdrawal gated by an NVMe or AHCI neighbour

**Both nominal runs on the corrected candidate released the network allocation only after the third autonomous storage read and delivery of its QMP measurement to the kernel. All ten negative runs retained the allocation.** The twelve boots used Q35 x86_64, one vCPU and 384 MiB. The driver process, PORTAL and RECEIVE calls, frames and accounting journal ran in the guest. The TGP/ALX controller, guard and acknowledgements were represented in RAM. QEMU executed the NVMe or AHCI commands on synthetic volumes. The storage lease remained reserved in every run.

## Read and release sequence

The supervisor opens storage using the PCIe 2 EFI/NVS handoff. Generation 17 identifies withdrawal of the educational target in that handoff. The supervisor assigns generation 1 to the single storage series opened during the boot. The designation also binds the boot, driver, SEND title and network lease incarnation. The network RAM unit uses SID 8, DID 1, index 6, vector 86 and destination 1. Emulated storage uses segment 0, SID 48, DID 3, Q35 unit `0xfed90000`, index 3, vector 227 and destination 0. The kernel checks the storage NVS pages, BAR and route and checks that the network frames and tables are separate. The cross-check can veto network release. Storage I/O authority comes from the EFI/NVS handoff.

| Read | Observed boundary | Command, destination and data |
|---|---|---|
| Reference | After private reservation and before network publication | LBA 13, IOVA `0x5200`. The count rises from five EFI reads to six. |
| During the lease | After network model arming, before withdrawal | LBA 13, fresh command and destination `0x5400`. The count reaches seven. |
| Final | After the accepted PORTAL close has blocked new network operations, before the release decision | LBA 14, destination `0x5600`. Eight reads, 4,096 bytes in total, including the kernel’s 1,536 bytes. |

NVMe uses NSID 1, SQ 1 and CIDs `0x201`, `0x202` and `0x203`. The controller also executes two administration commands. AHCI uses port 0 and slot 0 for three successive READ DMA EXT commands. The kernel checks interrupt, status and all 512 bytes for each completed read. An independent QMP reader checks the NVMe SQE and CQE or the AHCI command header, FIS and PRDT. It compares all 512 transferred bytes with the LBA pattern and identifies both block nodes and their attachments. Both synthetic backing files retained their hashes. The observed nominal interval had zero writes or flushes on the target and zero I/O on the reserved second volume.

The path is `campagne_voisin → Session::progresser → Bail::essayer/lancer → Lecture::conforme`. The supervisor consumes the storage series before the final measurement. QMP stops the VM to inspect it, resumes it and delivers the response through that instance’s private UART. The kernel checks the identities, rank and counters. The terminator checks the veto at `BorneActive::Fin(Rendre)` before serializing release with close. From the final measurement to that decision, network submissions are closed and the storage series has been consumed. The supervisor performs the reads outside Core and UNITES. These are ordered operations. General concurrent load was outside the qualification.

| Scenario, run on both transports | Evidence available to the guest | Network decision |
|---|---|---|
| Three complete reads | Correct node measurement accepted at rank 3 | One release, zero frames and tables remaining |
| Third command omitted | Last accepted measurement at rank 2 | Retain |
| Last byte of LBA 14 changed | Command completes, data comparison fails | Retain |
| Final measurement withheld | Read completes, guest receives the missing-measurement marker | Retain |
| Prior response replayed | Rank and timestamp do not match the final command | Retain |
| Reserved volume supplied | Foreign node identity and counters | Retain |

Each of the twelve drivers settled two TX and two RX operations independently. At each veto the guest retained the allocation after returning the Port locally and refused dependent readmission. It retained 258 TGP frames or 259 ALX frames, five tables and the index reservation. The terminal ledger shows that the model’s route and contexts had been removed. The offline reader rejected twenty mutations of the archived evidence. [Results and product hashes](resultats.json) · [Recipe](reproduire.md)

## Closure matrix

| Block | Qualified scope | Remaining implementation or connection | Missing physical evidence and next decisive action |
|---|---|---|---|
| Admission and handoff | Handoff checks, private refusals and resources bound to the lease on host. Q35 now tracks two distinct designations. | Supply authenticated boot coverage, handoff and active child title, including the authenticated link between the 16-byte and 32-byte identities. | Both PCs require DMA/IRQ protection from first exposure, exclusive BAR ownership and evidence of agent handoff. MSI also requires alias and GM107 non-interference evidence. Identify applicable evidence before activation. |
| MAC/PHY transport | Canonical register plan read back through the intercepted Port. Host PHY identification for words 2/3. Represented 1 Gbit/s full-duplex preparation in guest. | Connect actual MAC control, PHY observations and required link resolutions to an admitted authority. | Establish SWFLAG ownership and release on Dynabook, loaded ALX image and sustained INTx mask on MSI, then qualify the admitted resolutions. |
| Interrupts | Intercepted TGP ICR and ALX W1C captures, real Q35 IPC notification. Emulated storage uses its own vector 227. The 82574L has separate emulated-source evidence. | Connect each admitted OEM source to its route, synchronization and purge at the designated recipient. Reassertion of the same bit remains indistinguishable to the Port. | Establish source, mask and end of delivery on each PC. MSI 3/4, TX consumption before DD and a stale DMA/IRQ after sealing remain open. |
| Withdrawal and neighbour | New cross-veto executed on the guest OEM lease. Three autonomous reads, data and QMP counters correlated before release. Refusals and blocked readmission observed. | Connect observations from the actual Ethernet and designated storage controllers to the terminator. | Establish network idle, drainage and invalidations while preserving NVMe on Dynabook or SATA on MSI. Physical activation requires a separate mandate 3 decision. |

## Provenance and limits

- Initial candidate NovaOS `f4809952ab3421bd930a3c1798f1187d8d01b071`. Twelve boots produced two releases and ten retentions. Its receipt did not separately identify the storage series generation. Initial logs retain this limitation.
- Corrected and executed candidate NovaOS `9ec569f8de2ca60ee2ccec60bbbf471fa2a57c46`, NovaKernel `9c081dba47117914dde9b01c5d761d199eaad688`. Twelve fresh boots cover distinct generations and independent DMA readback. Two additional PCIe 2 witnesses at that revision each performed their historical two reads. NVMe delivered four IRQs including its two administration commands, AHCI delivered two. The historical verifier rejected 27 mutations per transport. OVMF loaded the PE directly. There was no VirtIO-blk boot disk in these profiles.
- NovaDrivers `623aa23274634f0c746f048121b37cbb0dbe33de`, NovaNet `2ec802c3eac30bafda509eaa32a383b2714567de`. Only the NovaKernel lock changed among the nine. All 51 handoff tests passed on Darwin ARM64 and all 51 under Rosetta. Four incompatible feature combinations failed as required. The ordinary and passive A8/photo profiles were built or inspected on the first candidate. The first standalone A8 command lacked the manager and Ethernet package inputs. The complete recipe passed using its required OS-build subdirectory. A Codex update interrupted assembly of the second candidate before VM execution. The initial runs and the interrupted assembly log were preserved.
- Only Q35 at 384 MiB exercised this composition. The change concerns attribution and release order. Network allocation sizes, stack and the ArmVirt path retain their earlier qualification. Runs at 4/16/32/64/128 GiB, the 513-frame series and memory pressure were outside this rerun. The 40 Dynabook refusals, 30 MSI refusals, GM107 veto and 48 ABI selectors remain in effect. A8 is closed, v0.25 remains open. [Earlier four-block qualification](../v025-quatre-blocs/README.en.md)

## Test bench and retention

The first phase used approximately 58 of the 180 authorised active minutes. Including this complement, verification and handover, the cumulative total is approximately 98 minutes. The complement ran 26 boots: 12 on the initial candidate, 12 on the corrected candidate and two separate PCIe 2 regression boots. PK, KEK, db and dbx were checked before and after each boot. Temporary firmware copies were removed and the QEMU lock was released.

Free space was 303.32 GiB at entry, 295.14 GiB at the lowest sample and 299.78 GiB after cleanup. The largest measured build footprint was 4.69 GiB, below the estimated 8 GiB. The exact ELFs, logs, witness sectors and QMP measurements are retained in the private `v025-voisin-autonome-1212` archive. Hashes, readers and dependencies were checked before the build directory and its images were removed. NovaOS, NovaKernel, NovaDrivers and NovaNet have 2, 2, 2 and 1 local branches respectively and one checkout each. This mandate used one development branch across the participating repositories. All 11 worktrees in the historical checkout and its suspended work were preserved. Current GitHub references were not queried.
