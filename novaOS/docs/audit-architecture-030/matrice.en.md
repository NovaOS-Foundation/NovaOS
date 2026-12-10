# Dependency and evidence matrix

[FR](matrice.md) · [EN](matrice.en.md) · [Plan](README.en.md)

Each prerequisite precedes the exit criterion for its row. Preparation can start earlier. IDs are local to this proposal.

| Area | Depends on | Proposed target | Priority | State | Review | Person-weeks |
|---|---|---|---|---|---|---|
| [PF](#pf) ACPI and Device Tree | - | 25 | P0 | I | P | 5-12 |
| [MEM](#mem) Memory, reclaim and OOM | - | 25→30 | P0 | I | P | 8-20 |
| [PCI](#pci) PCI, bridges and BARs | PF | 25 | P0 | I+P | E | 4-10 |
| [IRQ](#irq) Interrupts and routing | PCI, MEM | 25→30 | P0 | I+G | E | 6-14 |
| [DMA](#dma) IOMMU and DMA loans | PCI, MEM, IRQ | 25 | P0 | I+G | E | 8-22 |
| [EFI](#efi) UEFI handover | DMA | 25 | P0 | I+G+P | E | 6-18 |
| [DRV](#drv) Driver lifecycle | IRQ, MEM, IPC | 25→30 | P0 | I+M+G | E | 5-13 |
| [BLK](#blk) NVMe and SATA continuity | DMA, EFI, DRV | 25→30 | P0 | I+G | E | 9-22 |
| [TGP](#tgp) Dynabook I219-V13 | EFI, DRV, BLK | 25 | P0 | I+G+P | E | 6-18 |
| [ALX](#alx) MSI E2400 | EFI, DRV, BLK | 25 | P0 | I+G+P | E | 8-24 |
| [NET](#net) End-to-end NovaNet | TGP, ALX | 25 | P0 | I+G | E | 5-15 |
| [PM](#pm) Power, reset and hot plug | PCI, DRV | 25→30 | P2 | I | P | 5-16 |
| [CPU](#cpu) SMP, SMT and NUMA | PF, MEM, IRQ | 30 | P1 | I+G | P | 14-36 |
| [FP](#fp) FPU and SIMD | CPU | 27→30 | P1 | I | P | 3-9 |
| [TIME](#time) Clocks, RTC and synchronisation | PF | 26 | P1 | I | P | 5-12 |
| [RAS](#ras) Hardware errors | PF, IRQ | 30 | P2 | ? | P | 5-16 |
| [WD](#wd) System watchdog | TIME, RAS | 30 | P2 | ? | P | 3-8 |
| [FS](#fs) NovaFS, VFS and file contracts | BLK, MEM | 28 | P1 | I+G | P | 10-25 |
| [USB](#usb) USB and xHCI | DRV, DMA, PM | 30 | P1 | I | P | 12-30 |
| [LINK](#link) Required connectivity | USB, NET, AUTH, CR | 30 | P1 | S | P | 22-60 |
| [FW](#fw) Routing and firewall | NET, TIME | 26 | P1 | S+I | P | 7-18 |
| [RNG](#rng) Entropy | PF | 26 | P1 | I | P | 4-10 |
| [KEY](#key) NovaKeyStore | RNG, DMA, MEM | 26→30 | P1 | S | E | 12-30 |
| [AUTH](#auth) Identity, permissions and sessions | KEY, TIME, FS, VFS | 26→30 | P1 | I+G | P | 9-24 |
| [CR](#cr) Mandatory cryptography | RNG, KEY, AUTH | 26→30 | P1 | S+M | P | 14-35 |
| [IPC](#ipc) Capabilities, processes and threads | MEM | 25→27 | P0 | I+G | E | 6-16 |
| [SVC](#svc) Supervision, configuration and scheduling | IPC, FS, TIME | 26→30 | P1 | I+G | P | 7-16 |
| [LOG](#log) Logs and audit | SVC, AUTH | 26→30 | P1 | I+G | P | 4-12 |
| [SSH](#ssh) Remote administration | FW, CR, SVC, LOG | 26.1 | P1 | S | P | 10-24 |
| [BOOT](#boot) Verified boot | CR, EFI | 28 | P1 | I+G | P | 8-20 |
| [BACK](#back) Backup and restore | FS, KEY, AUTH | 28 | P1 | I | P | 6-16 |
| [INST](#inst) Native installation and rescue | BLK, FS, BOOT, BACK | 28 | P1 | I+G | P | 9-24 |
| [UPD](#upd) Packages, updates and rollback | INST, ABI, LOG, EXEC | 28 | P1 | S+I | P | 9-24 |
| [ABI](#abi) ABI, SDK and documentation | IPC | 27→30 | P1 | I+G | E | 10-25 |
| [CLI](#cli) Shell, console and utilities | ABI, SVC, AUTH | 27→29 | P1 | I+G | P | 10-28 |
| [POS](#pos) POSIX subset | ABI, FS, TIME | 27 | P1 | S | P | 8-24 |
| [TOOLS](#tools) Native Rust, C and C++ | ABI, POS, FP, FS, EXEC | 27→30 | P1 | S | P | 30-90 |
| [SELF](#self) Self-hosting | TOOLS, INST, UPD, CLI, BUILD | 29→30 | P1 | S | P | 8-24 |
| [PROTO](#proto) Server services and protocols | SSH, FW, LINK, TIME, FS | 29 | P1 | S | P | 55-170 |
| [EXIT](#exit) Autonomous operation | SELF, PROTO, LOG, BACK, CPU | 30 | P1 | S | E | 10-28 |
| [GUI](#gui) Graphics outside assembly | - | — | P3 | I | P | 3-8 |
| [COMP](#comp) Extended compatibility | ABI | post | P3 | S | P | 2-6 |
| [VFS](#vfs) File identity and permission recovery | FS, IPC | 26→28 | P1 | I+S | P | 7-20 |
| [EXEC](#exec) ELF loading, streams and packages | ABI, AUTH | 27.1 | P1 | I+G | P | 7-20 |
| [BUILD](#build) Provenance and assembly | - | 25→30 | P1 | I | E | 3-10 |

## PF

**ACPI and Device Tree**

MCFG/DMAR/IORT and SRAT/SLIT structures checked. Virt FDT covers one direct host. Bind sparse segments and resources to actual owners and reject the rest.

[NovaKernel/novaOS/kernel/src/hardware/acpi/tables.rs L26](https://github.com/NovaOS-Foundation/NovaKernel/blob/2c0514f9728c33ad496d31cd902027ce5a7c259c/novaOS/kernel/src/hardware/acpi/tables.rs#L26) · [NovaKernel/novaOS/kernel/src/hardware/virt_dtb.rs L195](https://github.com/NovaOS-Foundation/NovaKernel/blob/2c0514f9728c33ad496d31cd902027ce5a7c259c/novaOS/kernel/src/hardware/virt_dtb.rs#L195)

## MEM

**Memory, reclaim and OOM**

Frames, loader reclaim, pinning and shortage probe. Exercise concurrent pressure, kernel reserves, quotas, clean page return and uncertain page retention. No global OOM verdict.

[NovaKernel/novaOS/kernel/src/memory/mod.rs L427](https://github.com/NovaOS-Foundation/NovaKernel/blob/2c0514f9728c33ad496d31cd902027ce5a7c259c/novaOS/kernel/src/memory/mod.rs#L427) · [NovaKernel/novaOS/kernel/src/memory/mod.rs L488](https://github.com/NovaOS-Foundation/NovaKernel/blob/2c0514f9728c33ad496d31cd902027ce5a7c259c/novaOS/kernel/src/memory/mod.rs#L488) · [NovaKernel/novaOS/kernel/src/heap/probes.rs L236](https://github.com/NovaOS-Foundation/NovaKernel/blob/2c0514f9728c33ad496d31cd902027ce5a7c259c/novaOS/kernel/src/heap/probes.rs#L236) · [NovaOS/novaOS/docs/principes-extensibilite.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/novaOS/docs/principes-extensibilite.md#L1)

## PCI

**PCI, bridges and BARs**

Inventory, capabilities, passive reads of seven bridges. Require BAR ownership, windows, aliases and decoders both ways. General dynamic assignment unproven. All 70 refusals stand.

[NovaKernel/novaOS/kernel/src/hardware/pci_inventory.rs L100](https://github.com/NovaOS-Foundation/NovaKernel/blob/2c0514f9728c33ad496d31cd902027ce5a7c259c/novaOS/kernel/src/hardware/pci_inventory.rs#L100) · [NovaOS/novaOS/docs/validation/v025-trajets/README.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/novaOS/docs/validation/v025-trajets/README.md#L1) · [NovaOS/novaOS/docs/validation/v025-bar-inactives/README.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/novaOS/docs/validation/v025-bar-inactives/README.md#L1)

## IRQ

**Interrupts and routing**

Q35 exercises remapped MSI/MSI-X. Arm virt has distinct GIC paths. Verify origin, INTx mask, affinity, drain and late events per incarnation. MSI 3/4 remains unexplained. No extrapolation to either NIC.

[NovaKernel/novaOS/kernel/src/arch/aarch64/gicv2.rs L1](https://github.com/NovaOS-Foundation/NovaKernel/blob/2c0514f9728c33ad496d31cd902027ce5a7c259c/novaOS/kernel/src/arch/aarch64/gicv2.rs#L1) · [NovaKernel/novaOS/kernel/src/arch/aarch64/gicv3.rs L1](https://github.com/NovaOS-Foundation/NovaKernel/blob/2c0514f9728c33ad496d31cd902027ce5a7c259c/novaOS/kernel/src/arch/aarch64/gicv3.rs#L1) · [NovaKernel/novaOS/kernel/src/hardware/net_q35.rs L157](https://github.com/NovaOS-Foundation/NovaKernel/blob/2c0514f9728c33ad496d31cd902027ce5a7c259c/novaOS/kernel/src/hardware/net_q35.rs#L157) · [NovaOS/novaOS/docs/validation/v025-courtier-ethernet/qualification.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/novaOS/docs/validation/v025-courtier-ethernet/qualification.md#L1)

## DMA

**IOMMU and DMA loans**

Domains, invalidations and quarantine exercised on Q35 profiles. Establish protection from first loan, actual routes, acknowledgments and retention on uncertainty. Check each architecture and group separately.

[NovaKernel/novaOS/kernel/src/hardware/physical_dma.rs L114](https://github.com/NovaOS-Foundation/NovaKernel/blob/2c0514f9728c33ad496d31cd902027ce5a7c259c/novaOS/kernel/src/hardware/physical_dma.rs#L114) · [NovaKernel/novaOS/kernel/src/hardware/net_q35.rs L136](https://github.com/NovaOS-Foundation/NovaKernel/blob/2c0514f9728c33ad496d31cd902027ce5a7c259c/novaOS/kernel/src/hardware/net_q35.rs#L136) · [NovaKernel/novaOS/kernel/src/hardware/physical_dma/tables.rs L285](https://github.com/NovaOS-Foundation/NovaKernel/blob/2c0514f9728c33ad496d31cd902027ce5a7c259c/novaOS/kernel/src/hardware/physical_dma/tables.rs#L285) · [NovaOS/novaOS/docs/validation/v025-garde-efi/README.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/novaOS/docs/validation/v025-garde-efi/README.md#L1)

## EFI

**UEFI handover**

Passive graph on PCs, cooperative stop in the lab. Resolve shared images, persistent rights, partial Stop, generations and EFI exit retries. An observed open proves no lasting exclusivity.

[NovaOS/novaOS/docs/validation/v025-retrait-efi/README.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/novaOS/docs/validation/v025-retrait-efi/README.md#L1) · [NovaOS/novaOS/docs/validation/v025-p25-2b/resultats/README.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/novaOS/docs/validation/v025-p25-2b/resultats/README.md#L1) · [NovaOS/novaOS/docs/validation/v025-p25-2/resultats/README.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/novaOS/docs/validation/v025-p25-2/resultats/README.md#L1)

## DRV

**Driver lifecycle**

Bounded generic broker tested on a model. Isolated processes and IPC revocation in guests. Tie death to privileged loan accounting, drain and readmission on each device.

[NovaKernel/novaOS/kernel/src/hardware/driver_resources.rs L186](https://github.com/NovaOS-Foundation/NovaKernel/blob/2c0514f9728c33ad496d31cd902027ce5a7c259c/novaOS/kernel/src/hardware/driver_resources.rs#L186) · [NovaDrivers/novaOS/user/device_lifecycle.rs L1](https://github.com/NovaOS-Foundation/NovaDrivers/blob/e947bc16119084809d6d51dbcbb82fbca7d7943e/novaOS/user/device_lifecycle.rs#L1) · [NovaKernel/novaOS/kernel/src/sched/process/ipc/thread_probe.rs L942](https://github.com/NovaOS-Foundation/NovaKernel/blob/2c0514f9728c33ad496d31cd902027ce5a7c259c/novaOS/kernel/src/sched/process/ipc/thread_probe.rs#L942)

## BLK

**NVMe and SATA continuity**

Lot 1 reads before handover then parks on Q35. Proposed next gate is a fresh autonomous read on each controller with matching IRQ and counters, zero writes, fault stop and recovery. Later require durability and power loss recovery for the server.

[NovaOS/novaOS/docs/validation/v025-pcie-voisins/README.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/novaOS/docs/validation/v025-pcie-voisins/README.md#L1) · [NovaOS/novaOS/docs/validation/v025-pcie-voisins/valider.py L1](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/novaOS/docs/validation/v025-pcie-voisins/valider.py#L1) · [NovaKernel/novaOS/kernel/src/hardware/nvme_domain.rs L190](https://github.com/NovaOS-Foundation/NovaKernel/blob/2c0514f9728c33ad496d31cd902027ce5a7c259c/novaOS/kernel/src/hardware/nvme_domain.rs#L190) · [NovaDrivers/novaOS/user/nvme_driver.rs L1](https://github.com/NovaOS-Foundation/NovaDrivers/blob/e947bc16119084809d6d51dbcbb82fbca7d7943e/novaOS/user/nvme_driver.rs#L1)

## TGP

**Dynabook I219-V13**

Passive physical graph and RAM port. Prove BAR exclusivity, NVMe safety, initial protection, persistent agent limits, PHY/MAC idle and SWFLAG. Connect the actual broker without implicit rights.

[NovaDrivers/novaOS/user/ethernet-pci/phy.rs L28](https://github.com/NovaOS-Foundation/NovaDrivers/blob/e947bc16119084809d6d51dbcbb82fbca7d7943e/novaOS/user/ethernet-pci/phy.rs#L28) · [NovaDrivers/novaOS/user/ethernet-pci/port.rs L237](https://github.com/NovaOS-Foundation/NovaDrivers/blob/e947bc16119084809d6d51dbcbb82fbca7d7943e/novaOS/user/ethernet-pci/port.rs#L237) · [NovaOS/novaOS/docs/validation/v025-p25-2b/resultats/README.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/novaOS/docs/validation/v025-p25-2b/resultats/README.md#L1)

## ALX

**MSI E2400**

Passive physical graph and RAM port. Require two-way isolation, GM107 veto clearance, SATA safety, MSI delivery with INTx masked and timeout stop without uncertain reuse. Hardware feasibility open.

[NovaDrivers/novaOS/user/ethernet-pci/silicium.rs L107](https://github.com/NovaOS-Foundation/NovaDrivers/blob/e947bc16119084809d6d51dbcbb82fbca7d7943e/novaOS/user/ethernet-pci/silicium.rs#L107) · [NovaDrivers/novaOS/user/ethernet-pci/port.rs L498](https://github.com/NovaOS-Foundation/NovaDrivers/blob/e947bc16119084809d6d51dbcbb82fbca7d7943e/novaOS/user/ethernet-pci/port.rs#L498) · [NovaOS/novaOS/docs/validation/v025-trajets/README.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/novaOS/docs/validation/v025-trajets/README.md#L1)

## NET

**End-to-end NovaNet**

Lot 2 dual stack lab path. Bind services and broker to the same actual queue. Exercise link, renewal, loss and saturation then confirm on both PCs under separate approval.

[NovaNet/novaOS/user/ethernet/net_stack.rs L133](https://github.com/NovaOS-Foundation/NovaNet/blob/2ec802c3eac30bafda509eaa32a383b2714567de/novaOS/user/ethernet/net_stack.rs#L133) · [NovaNet/novaOS/user/ethernet/udp_session.rs L191](https://github.com/NovaOS-Foundation/NovaNet/blob/2ec802c3eac30bafda509eaa32a383b2714567de/novaOS/user/ethernet/udp_session.rs#L191) · [NovaNet/novaOS/user/ethernet/tcp_stream.rs L400](https://github.com/NovaOS-Foundation/NovaNet/blob/2ec802c3eac30bafda509eaa32a383b2714567de/novaOS/user/ethernet/tcp_stream.rs#L400) · [NovaOS/novaOS/tests/ethernet_pci/net2/pile.rs L217](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/novaOS/tests/ethernet_pci/net2/pile.rs#L217) · [NovaOS/novaOS/docs/reconciliation-v0300/connectivite.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/novaOS/docs/reconciliation-v0300/connectivite.md#L1)

## PM

**Power, reset and hot plug**

Closed profiles and family-specific idle checks. Freeze population or stop for .25. Decide dynamic removal, shared reset domains and resume reinstallation for servers. No general manager located.

[NovaKernel/novaOS/kernel/src/hardware/pci_inventory/lab_resources.rs L103](https://github.com/NovaOS-Foundation/NovaKernel/blob/2c0514f9728c33ad496d31cd902027ce5a7c259c/novaOS/kernel/src/hardware/pci_inventory/lab_resources.rs#L103) · [NovaDrivers/novaOS/user/ethernet-pci/variante.rs L121](https://github.com/NovaOS-Foundation/NovaDrivers/blob/e947bc16119084809d6d51dbcbb82fbca7d7943e/novaOS/user/ethernet-pci/variante.rs#L121) · [NovaOS/novaOS/docs/validation/v025-pcie-voisins/roadmap.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/novaOS/docs/validation/v025-pcie-voisins/roadmap.md#L1)

## CPU

**SMP, SMT and NUMA**

Sparse identities, software cap of 16 CPUs and u64 mask. SRAT/SLIT parsed. Replace arrays and masks, qualify SMT placement, classes, locality, contention, removal and acknowledgments to at least 1,024 CPUs.

[NovaKernel/novaOS/kernel/src/smp.rs L5](https://github.com/NovaOS-Foundation/NovaKernel/blob/2c0514f9728c33ad496d31cd902027ce5a7c259c/novaOS/kernel/src/smp.rs#L5) · [NovaKernel/novaOS/kernel/src/hardware/acpi/tables.rs L32](https://github.com/NovaOS-Foundation/NovaKernel/blob/2c0514f9728c33ad496d31cd902027ce5a7c259c/novaOS/kernel/src/hardware/acpi/tables.rs#L32) · [NovaKernel/novaOS/kernel/src/sched/equite.rs L1](https://github.com/NovaOS-Foundation/NovaKernel/blob/2c0514f9728c33ad496d31cd902027ce5a7c259c/novaOS/kernel/src/sched/equite.rs#L1) · [NovaOS/novaOS/docs/fusion-smp-v0.17.0.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/novaOS/docs/fusion-smp-v0.17.0.md#L1) · [NovaOS/novaOS/docs/reconciliation-v0300/cpu-prestable.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/novaOS/docs/reconciliation-v0300/cpu-prestable.md#L1)

## FP

**FPU and SIMD**

XSAVE or FXSAVE64 on x86, 528-byte Arm base state. Check preservation, migration, signals and rejection of unsupported extensions with native compilers.

[NovaKernel/novaOS/kernel/src/arch/x86_64/fpu.rs L86](https://github.com/NovaOS-Foundation/NovaKernel/blob/2c0514f9728c33ad496d31cd902027ce5a7c259c/novaOS/kernel/src/arch/x86_64/fpu.rs#L86) · [NovaKernel/novaOS/kernel/src/arch/aarch64/fpu.rs L3](https://github.com/NovaOS-Foundation/NovaKernel/blob/2c0514f9728c33ad496d31cd902027ce5a7c259c/novaOS/kernel/src/arch/aarch64/fpu.rs#L3)

## TIME

**Clocks, RTC and synchronisation**

Monotonic ticks and per-ISA RTC reads. No trusted network synchronisation located. Bound drift, jumps, missing dates and deadline recovery. Separate lease time from civil time.

[NovaKernel/novaOS/kernel/src/sched/mod.rs L22](https://github.com/NovaOS-Foundation/NovaKernel/blob/2c0514f9728c33ad496d31cd902027ce5a7c259c/novaOS/kernel/src/sched/mod.rs#L22) · [NovaKernel/novaOS/kernel/src/arch/x86_64/rtc.rs L32](https://github.com/NovaOS-Foundation/NovaKernel/blob/2c0514f9728c33ad496d31cd902027ce5a7c259c/novaOS/kernel/src/arch/x86_64/rtc.rs#L32) · [NovaKernel/novaOS/kernel/src/arch/aarch64/rtc.rs L11](https://github.com/NovaOS-Foundation/NovaKernel/blob/2c0514f9728c33ad496d31cd902027ce5a7c259c/novaOS/kernel/src/arch/aarch64/rtc.rs#L11) · [NovaOS/novaOS/docs/novaauth-horloge-signataire-v0.24.0.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/novaOS/docs/novaauth-horloge-signataire-v0.24.0.md#L1)

## RAS

**Hardware errors**

Preparation parses AER. System-wide MCA/APEI/ECC handling unestablished. Decide platforms, page containment, fatal events, diagnostic persistence and safe stop.

[NovaOS/novaOS/boot/preparation-a8/extensions.rs L90](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/novaOS/boot/preparation-a8/extensions.rs#L90) · [NovaKernel/novaOS/kernel/src/arch/aarch64/exceptions.rs L1](https://github.com/NovaOS-Foundation/NovaKernel/blob/2c0514f9728c33ad496d31cd902027ce5a7c259c/novaOS/kernel/src/arch/aarch64/exceptions.rs#L1)

## WD

**System watchdog**

One diagnostic disarms the UEFI timer. No persistent hardware supervision located. Decide independent source, threshold, transaction retention and restart limit.

[NovaOS/novaOS/boot/diagnostic-5w/entree.rs L81](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/novaOS/boot/diagnostic-5w/entree.rs#L81) · [NovaKernel/novaOS/kernel/src/smp.rs L149](https://github.com/NovaOS-Foundation/NovaKernel/blob/2c0514f9728c33ad496d31cd902027ce5a7c259c/novaOS/kernel/src/smp.rs#L149)

## FS

**NovaFS, VFS and file contracts**

P9 engine is separate from the service. Experimental T6 transactions. Decide VFS, stable identities, concurrency, exhaustion, repair and migrations. No implicit P10 change.

[NovaFS/src/engine.rs L1](https://github.com/NovaOS-Foundation/NovaFS/blob/f38b6404a2b0a7b14dabf732706744b76b408ebc/src/engine.rs#L1) · [NovaFS/src/engine/admission.rs L1](https://github.com/NovaOS-Foundation/NovaFS/blob/f38b6404a2b0a7b14dabf732706744b76b408ebc/src/engine/admission.rs#L1) · [NovaFS/docs/vfs-architecture.md L1](https://github.com/NovaOS-Foundation/NovaFS/blob/f38b6404a2b0a7b14dabf732706744b76b408ebc/docs/vfs-architecture.md#L1) · [NovaOS/novaOS/user/novafs/files/transactions.rs L1](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/novaOS/user/novafs/files/transactions.rs#L1) · [NovaOS/novaOS/docs/reconciliation-v0300/dependances-p9.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/novaOS/docs/reconciliation-v0300/dependances-p9.md#L1)

## USB

**USB and xHCI**

Bounded Live log broker, HID input and inventories. Qualify shared native bus manager, hubs, removal, power budget and families. No media inspected.

[NovaKernel/novaOS/kernel/src/live_usb.rs L1](https://github.com/NovaOS-Foundation/NovaKernel/blob/2c0514f9728c33ad496d31cd902027ce5a7c259c/novaOS/kernel/src/live_usb.rs#L1) · [NovaDrivers/novaOS/user/input/hid.rs L1](https://github.com/NovaOS-Foundation/NovaDrivers/blob/e947bc16119084809d6d51dbcbb82fbca7d7943e/novaOS/user/input/hid.rs#L1) · [NovaOS/novaOS/docs/reconciliation-v0300/connectivite.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/novaOS/docs/reconciliation-v0300/connectivite.md#L1)

## LINK

**Required connectivity**

Partial wired base. Deliver USB-A/C Ethernet, PCIe and CNVi WPA2/3 Wi-Fi, Android and paired iPhone tethering, multiple interfaces, selection and failover. Inventory firmware and rights per variant.

[NovaOS/novaOS/docs/reconciliation-v0300/connectivite.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/novaOS/docs/reconciliation-v0300/connectivite.md#L1) · [NovaNet/novaOS/user/ethernet/config_hub.rs L1](https://github.com/NovaOS-Foundation/NovaNet/blob/2ec802c3eac30bafda509eaa32a383b2714567de/novaOS/user/ethernet/config_hub.rs#L1)

## FW

**Routing and firewall**

Lab table and filters. Qualify persistent bidirectional stateful policy, expiry, fragments, ICMPv6 and lease renewal across link changes.

[NovaNet/novaOS/user/ethernet/routing.rs L1](https://github.com/NovaOS-Foundation/NovaNet/blob/2ec802c3eac30bafda509eaa32a383b2714567de/novaOS/user/ethernet/routing.rs#L1) · [NovaNet/novaOS/user/ethernet/config_filter.rs L1](https://github.com/NovaOS-Foundation/NovaNet/blob/2ec802c3eac30bafda509eaa32a383b2714567de/novaOS/user/ethernet/config_filter.rs#L1) · [NovaOS/novaOS/docs/reconciliation-v0300/acceptation-serveur.md L32](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/novaOS/docs/reconciliation-v0300/acceptation-serveur.md#L32)

## RNG

**Entropy**

Boot epoch uses RDRAND or EFI depending on ISA. General cryptographic random service unestablished. Qualify health, unavailable sources, reseeding, clones and use separation.

[NovaKernel/novaOS/kernel/src/boot_id.rs L88](https://github.com/NovaOS-Foundation/NovaKernel/blob/2c0514f9728c33ad496d31cd902027ce5a7c259c/novaOS/kernel/src/boot_id.rs#L88) · [NovaKernel/novaOS/kernel/src/boot_id/efi.rs L120](https://github.com/NovaOS-Foundation/NovaKernel/blob/2c0514f9728c33ad496d31cd902027ce5a7c259c/novaOS/kernel/src/boot_id/efi.rs#L120) · [NovaOS/novaOS/docs/bootid-phase1-v0.21.0.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/novaOS/docs/bootid-phase1-v0.21.0.md#L1)

## KEY

**NovaKeyStore**

Two imported contracts. No qualified custody. Build memory/DMA isolation, distinct read/use/admin rights per key, service and operation, non-export and policy-bound restore. No implicit root right.

[NovaKeyStore/novaOS/docs/novakeystore/contrat.fr.md L1](https://github.com/NovaOS-Foundation/NovaKeyStore/blob/435c7db3051354460eed9dd3ee752c371e109763/novaOS/docs/novakeystore/contrat.fr.md#L1) · [NovaKeyStore/novaOS/docs/novakeystore/contrat.en.md L1](https://github.com/NovaOS-Foundation/NovaKeyStore/blob/435c7db3051354460eed9dd3ee752c371e109763/novaOS/docs/novakeystore/contrat.en.md#L1)

## AUTH

**Identity, permissions and sessions**

NovaAuth policies and sessions, historical QEMU evidence. Preserve R2/H19. Complete custody, revocation, per-object ACLs, groups, extra protection and persistent recovery. Check incarnation and cache after restore.

[NovaAuth/novaOS/user/novaauth/service/src/sessions.rs L1](https://github.com/NovaOS-Foundation/NovaAuth/blob/f435bae92ba42df60faebb8021a97232b0546ce2/novaOS/user/novaauth/service/src/sessions.rs#L1) · [NovaAuth/novaOS/user/novaauth/src/policy.rs L1](https://github.com/NovaOS-Foundation/NovaAuth/blob/f435bae92ba42df60faebb8021a97232b0546ce2/novaOS/user/novaauth/src/policy.rs#L1) · [NovaOS/novaOS/user/novafs/files/policy_directory.rs L1](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/novaOS/user/novafs/files/policy_directory.rs#L1) · [NovaOS/novaOS/docs/novaauth-qualification-globale-v0.24.0.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/novaOS/docs/novaauth-qualification-globale-v0.24.0.md#L1) · [NovaOS/novaOS/docs/reconciliation-v0300/contrat-autorisations.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/novaOS/docs/reconciliation-v0300/contrat-autorisations.md#L1)

## CR

**Mandatory cryptography**

Audit and primitive measurements. Review before redesign. Require agility, ML-KEM-768 + X25519, ML-DSA-65 + Ed25519 for binaries and updates, PQ certificates, hybrid SSH and TLS 1.3 without downgrade. Preserve FIDO2, PIV and YubiKey. Recheck standards and identifiers before freeze.

[NovaOS/novaOS/docs/reconciliation-v0300/cryptographie/README.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/novaOS/docs/reconciliation-v0300/cryptographie/README.md#L1) · [NovaOS/novaOS/docs/reconciliation-v0300/cryptographie/mesures.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/novaOS/docs/reconciliation-v0300/cryptographie/mesures.md#L1) · [NovaOS/novaOS/docs/reconciliation-v0300/jalon-prestable.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/novaOS/docs/reconciliation-v0300/jalon-prestable.md#L1)

## IPC

**Capabilities, processes and threads**

Separate spaces and directional rights exercised. Inventory channel and wait limits, qualify revocation, fairness, backpressure and concurrent shutdown on SMP.

[NovaKernel/novaOS/kernel/src/sched/process/ipc/mod.rs L402](https://github.com/NovaOS-Foundation/NovaKernel/blob/2c0514f9728c33ad496d31cd902027ce5a7c259c/novaOS/kernel/src/sched/process/ipc/mod.rs#L402) · [NovaKernel/novaOS/kernel/src/sched/process/threads.rs L1](https://github.com/NovaOS-Foundation/NovaKernel/blob/2c0514f9728c33ad496d31cd902027ce5a7c259c/novaOS/kernel/src/sched/process/threads.rs#L1) · [NovaOS/novaOS/docs/reconciliation-v0300/contrat-rust-threads.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/novaOS/docs/reconciliation-v0300/contrat-rust-threads.md#L1)

## SVC

**Supervision, configuration and scheduling**

Instances, control and settings exist. Complete dependencies, bounded restart, metrics, authenticated per-user cron and service CLI. Check rights at every restart.

[NovaKernel/novaOS/kernel/src/sched/process/supervision.rs L28](https://github.com/NovaOS-Foundation/NovaKernel/blob/2c0514f9728c33ad496d31cd902027ce5a7c259c/novaOS/kernel/src/sched/process/supervision.rs#L28) · [NovaOS/novaOS/user/service_manager.rs L1](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/novaOS/user/service_manager.rs#L1) · [NovaOS/novaOS/user/services/configuration.rs L1](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/novaOS/user/services/configuration.rs#L1) · [NovaOS/novaOS/docs/cloture-v0.22.0.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/novaOS/docs/cloture-v0.22.0.md#L1) · [NovaOS/novaOS/docs/reconciliation-v0300/exigences-serveur.md L37](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/novaOS/docs/reconciliation-v0300/exigences-serveur.md#L37)

## LOG

**Logs and audit**

Log service and storage exist. Relate identity, epoch, reliable time and hardware incidents. Test exhaustion, retention, privacy and post-boot reads.

[NovaOS/novaOS/user/services/journal.rs L1](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/novaOS/user/services/journal.rs#L1) · [NovaOS/novaOS/user/novafs/files/journal_store.rs L1](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/novaOS/user/novafs/files/journal_store.rs#L1) · [NovaOS/novaOS/docs/journalisation-v0.22.0.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/novaOS/docs/journalisation-v0.22.0.md#L1)

## SSH

**Remote administration**

SSH server/client and SFTP criteria. Complete native path not located. Qualify peer identity, revocation, file rights and session recovery.

[NovaOS/novaOS/docs/reconciliation-v0300/exigences-serveur.md L55](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/novaOS/docs/reconciliation-v0300/exigences-serveur.md#L55) · [NovaOS/novaOS/docs/reconciliation-v0300/acceptation-serveur.md L35](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/novaOS/docs/reconciliation-v0300/acceptation-serveur.md#L35)

## BOOT

**Verified boot**

Bounded EFI diagnostics and distribution trials. Bind image, policy, keys and fallback refusal on both ISAs. Separate Secure Boot, package authenticity and initial containment. Fully PQ Secure Boot follows .30.

[NovaOS/novaOS/docs/secure-boot-5g/README.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/novaOS/docs/secure-boot-5g/README.md#L1) · [NovaOS/novaOS/docs/reconciliation-v0300/contrat-plateforme.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/novaOS/docs/reconciliation-v0300/contrat-plateforme.md#L1) · [NovaOS/novaOS/scripts/esp_installation.py L1](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/novaOS/scripts/esp_installation.py#L1) · [NovaOS/novaOS/docs/reconciliation-v0300/cryptographie/README.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/novaOS/docs/reconciliation-v0300/cryptographie/README.md#L1)

## BACK

**Backup and restore**

Partial export and recovery. Independently restore data, rights, allowed keys, policies and versions. Test refusal or re-enrolment for non-exportable secrets.

[NovaFS/src/secure_export.rs L1](https://github.com/NovaOS-Foundation/NovaFS/blob/f38b6404a2b0a7b14dabf732706744b76b408ebc/src/secure_export.rs#L1) · [NovaAuth/novaOS/user/novaauth/src/recuperation.rs L1](https://github.com/NovaOS-Foundation/NovaAuth/blob/f435bae92ba42df60faebb8021a97232b0546ce2/novaOS/user/novaauth/src/recuperation.rs#L1) · [NovaOS/novaOS/docs/reconciliation-v0300/acceptation-serveur.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/novaOS/docs/reconciliation-v0300/acceptation-serveur.md#L1)

## INST

**Native installation and rescue**

Historical UTM installation. Require unambiguous selection, neighbouring volume preservation, media-free boot, rescue and verified recovery on approved hardware.

[NovaOS/novaOS/docs/installer-v0.15.0.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/novaOS/docs/installer-v0.15.0.md#L1) · [NovaOS/novaOS/scripts/paquet_installation.py L1](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/novaOS/scripts/paquet_installation.py#L1) · [NovaOS/novaOS/docs/reconciliation-v0300/jalon-prestable.md L16](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/novaOS/docs/reconciliation-v0300/jalon-prestable.md#L16)

## UPD

**Packages, updates and rollback**

Package prototype and proposed distribution. Define system transaction, replay floor and signed recovery compatible with schemas and rights. Interrupt at every boundary and verify recovery.

[NovaOS/novaOS/user/novafs/files/package_lab.rs L1](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/novaOS/user/novafs/files/package_lab.rs#L1) · [NovaAuth/novaOS/user/novaauth/src/paquet_elf.rs L1](https://github.com/NovaOS-Foundation/NovaAuth/blob/f435bae92ba42df60faebb8021a97232b0546ce2/novaOS/user/novaauth/src/paquet_elf.rs#L1) · [NovaOS/novaOS/docs/reconciliation-v0300/proposition.md L62](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/novaOS/docs/reconciliation-v0300/proposition.md#L62)

## ABI

**ABI, SDK and documentation**

Historical Rust SDK, C interfaces and checked registry. Complete Rust/C/C++ SDKs, separate IPC contracts, FR/EN examples and errors. Replay older ELF binaries on both ISAs from .30. At least 24 calendar months for deprecation with migration.

[NovaSDK/novaOS/libs/nova-system/src/lib.rs L1](https://github.com/NovaOS-Foundation/NovaSDK/blob/df8e59aafca7ca75aa57413f09644721fd7a99ec/novaOS/libs/nova-system/src/lib.rs#L1) · [NovaSDK/novaOS/abi/native.rs L1](https://github.com/NovaOS-Foundation/NovaSDK/blob/df8e59aafca7ca75aa57413f09644721fd7a99ec/novaOS/abi/native.rs#L1) · [NovaOS/novaOS/docs/cloture-rust-v0.20.0.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/novaOS/docs/cloture-rust-v0.20.0.md#L1) · [NovaOS/novaOS/docs/api-publiques/contrat.fr.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/novaOS/docs/api-publiques/contrat.fr.md#L1) · [NovaOS/components/check_sdk_registry.py L1](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/components/check_sdk_registry.py#L1)

## CLI

**Shell, console and utilities**

nsh, vi, integrator nova-cli and imported commands. Check streams, Unicode, NovaTUI, bilingual help and least-privilege administration. Do not resume OD or suspended ports.

[NovaShell/components/shell/executor.rs L1](https://github.com/NovaOS-Foundation/NovaShell/blob/b9e283e801f67ebc536d7ae235f768375cd03da3/components/shell/executor.rs#L1) · [NovaCoreUtils/components/coreutils/cp.rs L1](https://github.com/NovaOS-Foundation/NovaCoreUtils/blob/543aeb997dc2edca011e4ed5123c615a3c9eeb27/components/coreutils/cp.rs#L1) · [NovaOS/components/libraries/lib.rs L1](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/components/libraries/lib.rs#L1) · [NovaOS/novaOS/docs/cloture-v0.23.0.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/novaOS/docs/cloture-v0.23.0.md#L1) · [NovaOS/novaOS/docs/reconciliation-v0300/inventaire-commandes.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/novaOS/docs/reconciliation-v0300/inventaire-commandes.md#L1)

## POS

**POSIX subset**

Catalogue mappings and source proposal. Derive minimum server and compiler subset, verify file, process, error and time semantics. Later extensions outside freeze.

[NovaOS/novaOS/docs/api-publiques/registre.csv L209](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/novaOS/docs/api-publiques/registre.csv#L209) · [NovaOS/novaOS/docs/reconciliation-v0300/exigences-serveur.md L67](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/novaOS/docs/reconciliation-v0300/exigences-serveur.md#L67)

## TOOLS

**Native Rust, C and C++**

Cross builds and host build.rs. No qualified native suite located. Bootstrap compilers, libraries, Cargo, assembler, linker, debugger and offline dependencies. Run three witnesses per ISA.

[NovaKernel/novaOS/kernel/build.rs L27](https://github.com/NovaOS-Foundation/NovaKernel/blob/2c0514f9728c33ad496d31cd902027ce5a7c259c/novaOS/kernel/build.rs#L27) · [NovaOS/novaOS/docs/reconciliation-v0300/exigences-serveur.md L33](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/novaOS/docs/reconciliation-v0300/exigences-serveur.md#L33) · [NovaOS/novaOS/docs/reconciliation-v0300/acceptation-serveur.md L122](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/novaOS/docs/reconciliation-v0300/acceptation-serveur.md#L122)

## SELF

**Self-hosting**

Eliminate implicit Python, generator, EFI and assembly host dependencies. Build from an identified revision and nine verified inputs on installed NovaOS, boot the product and repeat offline.

[NovaOS/components/novacoreutils.py L54](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/components/novacoreutils.py#L54) · [NovaOS/novaOS/docs/reconciliation-v0300/jalon-prestable.md L18](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/novaOS/docs/reconciliation-v0300/jalon-prestable.md#L18)

## PROTO

**Server services and protocols**

Approved matrix goes well beyond sockets. Highly uncertain family estimates. Qualify roles, interoperability, failures, certificates, revocation and recovery per row. Per-protocol inventory incomplete.

[NovaOS/novaOS/docs/reconciliation-v0300/acceptation-serveur.md L146](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/novaOS/docs/reconciliation-v0300/acceptation-serveur.md#L146) · [NovaOS/novaOS/docs/reconciliation-v0300/exigences-serveur.md L5](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/novaOS/docs/reconciliation-v0300/exigences-serveur.md#L5)

## EXIT

**Autonomous operation**

Replay S01–S16 on the same candidates, DOC, SVC, CRON, three languages, networking and restoration. Measure capacity and exhaustion. Daily use and explicit decision before any stable release.

[NovaOS/novaOS/docs/reconciliation-v0300/acceptation-serveur.md L42](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/novaOS/docs/reconciliation-v0300/acceptation-serveur.md#L42) · [NovaOS/novaOS/docs/reconciliation-v0300/jalon-prestable.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/novaOS/docs/reconciliation-v0300/jalon-prestable.md#L1)

## GUI

**Graphics outside assembly**

NovaUI, NovaWM and NovaGPU have local host sources. Private session, widgets and software target. Check cross-revisions before any port. Scoping estimate only. No native desktop inferred.

[NovaUI/src/widgets.rs L139](https://github.com/NovaOS-Foundation/NovaUI/blob/303e22692eb9739357115225773755124c454f42/src/widgets.rs#L139) · [NovaWM/src/lib.rs L63](https://github.com/NovaOS-Foundation/NovaWM/blob/cf27aeb40243bbb492da9d947131c32a517f6f98/src/lib.rs#L63) · [NovaWM/NovaUI.rev L1](https://github.com/NovaOS-Foundation/NovaWM/blob/cf27aeb40243bbb492da9d947131c32a517f6f98/NovaUI.rev#L1) · [NovaGPU/src/lib.rs L95](https://github.com/NovaOS-Foundation/NovaGPU/blob/8b336f02cadd2e4265cbd114059dfc2d3d886e68/src/lib.rs#L95) · [NovaGPU/README.md L1](https://github.com/NovaOS-Foundation/NovaGPU/blob/8b336f02cadd2e4265cbd114059dfc2d3d886e68/README.md#L1)

## COMP

**Extended compatibility**

Darwin, Win32 and broader POSIX remain proposals. Scoping estimate only. No foreign binary support promised.

[NovaOS/novaOS/docs/api-publiques/registre.csv L210](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/novaOS/docs/api-publiques/registre.csv#L210) · [NovaOS/novaOS/docs/api-publiques/registre.csv L211](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/novaOS/docs/api-publiques/registre.csv#L211) · [NovaOS/novaOS/docs/reconciliation-v0300/jalon-prestable.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/novaOS/docs/reconciliation-v0300/jalon-prestable.md#L1)

## VFS

**File identity and permission recovery**

Separate P9, namespace and policy. Decide identity across clone and restore, bind data and policy transactions. Verify private temporary storage, quota and revocation after failure.

[NovaOS/novaOS/docs/reconciliation-v0300/dependances-p9.md L11](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/novaOS/docs/reconciliation-v0300/dependances-p9.md#L11) · [NovaOS/novaOS/user/novafs/files/namespace.rs L1](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/novaOS/user/novafs/files/namespace.rs#L1) · [NovaOS/novaOS/user/novafs/files/tmp_store.rs L1](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/novaOS/user/novafs/files/tmp_store.rs#L1) · [NovaOS/novaOS/docs/contrat-tmp-prive-v0.21.0.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/novaOS/docs/contrat-tmp-prive-v0.21.0.md#L1)

## EXEC

**ELF loading, streams and packages**

Launch witnesses, snapshots and pipes. Bind signed manifest, mapped bytes, ABI version, instance and delegated rights. Test cancellation and backpressure before native debugging.

[NovaKernel/novaOS/kernel/src/sched/process/ipc/exec_snapshot_lab.rs L1](https://github.com/NovaOS-Foundation/NovaKernel/blob/2c0514f9728c33ad496d31cd902027ce5a7c259c/novaOS/kernel/src/sched/process/ipc/exec_snapshot_lab.rs#L1) · [NovaKernel/novaOS/kernel/src/sched/process/ipc/pipe.rs L1](https://github.com/NovaOS-Foundation/NovaKernel/blob/2c0514f9728c33ad496d31cd902027ce5a7c259c/novaOS/kernel/src/sched/process/ipc/pipe.rs#L1) · [NovaOS/novaOS/docs/lancement-generique-courtier-qemu.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/novaOS/docs/lancement-generique-courtier-qemu.md#L1) · [NovaOS/novaOS/docs/reconciliation-v0300/applications.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/novaOS/docs/reconciliation-v0300/applications.md#L1)

## BUILD

**Provenance and assembly**

Nine locks, receipts and private index. Plan offline store recovery, historical objects, notices and generators. Verify on a clean installation. A local digest provides no signature.

[NovaOS/components/novacoreutils.py L54](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/components/novacoreutils.py#L54) · [NovaOS/components/successor_lock.py L1](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/components/successor_lock.py#L1) · [NovaOS/components/consolidation/README.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/70d6012cc9c5affa91d93de408161cbc834d8d83/components/consolidation/README.md#L1)
