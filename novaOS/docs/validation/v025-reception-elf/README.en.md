# v0.25.0 — Acceptance review of six ELF products after OEM ring programming

11 December 2026 · [Français](README.md) · [Recipe](reproduire.md) · [Segments and hashes](segments.json) · [Measurements](mesures.json)

**Acceptance is limited to the scenarios executed.** All twelve rebuilt raw ELF files and ten stripped counterparts match the archived SHA-256 values. The previous archive contained hashes only for those binaries. This run preserves its own rebuilt files separately. Only `modele.elf` is byte-identical across revisions. The [mandate 2 host results](../v025-programmation-oem/README.en.md) retain their original scope.

## Inputs and attribution

Baseline followed by measured candidate. Documentation tip `b1066bc96943259a2795ada759b64ce464e5bea2` adds eight report files. Both assembly receipts match their archived copies byte for byte. Only NovaKernel changes among nine locks.

| NovaOS | NovaKernel |
|---|---|
| `75660c0872477d5db949e64617e9b04d4b05af7f` | `ecffd2ac6f36e5bd0c86c276f683efe614f26202` |
| `71ef01bc2332e98efe9422043973636f9819fe10` | `a16d0ebd3c67c7d98f4183cd90e7621a23c30fa3` |

NovaDrivers `e166f119f2294446e3767ccb8ce14d7d8847be97` · NovaNet `2ec802c3eac30bafda509eaa32a383b2714567de`.

Raw SHA-256 prefixes and different bytes at fixed offsets. Each kernel has four PT_LOAD segments in RW, RX, R, RW order. Both writable segments match. All three model segments match. ELF type, architecture, entry point, file offsets, virtual and physical addresses, file and memory sizes, permissions and alignment match by pair. Each stripped product preserves its raw load segments.

| Product | Baseline → candidate | RX | R | Source sites |
|---|---|---:|---:|---:|
| modele.elf | 3398651977e4 → 3398651977e4 | 0 | 0 | 0 |
| arm | e4a9ffce3dd5 → 948077a0fb6c | 0 | 58 | 57 |
| x86 | 100068ebcdd7 → 50a16639586e | 3 227 | 66 | 64 |
| q35 | 8bf3c90ceabd → 51176ac17601 | 0 | 134 | 100 |
| live-admission-a8 | 0934ec6da274 → 13d11f9c9ca2 | 4 129 | 66 | 64 |
| photo-decodeurs | fd1a84be5922 → 115d3074d5ba | 4 077 | 66 | 64 |

- **Read-only data.** All 349 changed records contain a file pointer, length, line and column. Only the line changes. The referenced source lines match byte for byte between Git revisions. The shifts are +8 in `sched/process/ipc/mod.rs`, +246 in `hardware/physical_dma/natif.rs` and +34 in `hardware/physical_dma/port_oem.rs`. Profiling and panic reporting can expose source locations (`sched/gate.rs`, `sched/profile.rs`, `main.rs`). Matching source sites cannot establish that the data are unobservable or that every output is identical.
- **Executable code.** In x86, `Recu::annuler_pour` and `Unite::verifier` change order. In both passive profiles, `Memory::release_page` and `Memory::allocate_page` also move. Function sizes match. Pairing instructions by symbol and position accounts for every changed instruction through a 32-bit relative displacement. Decoded destinations correspond, including RIP-relative operands followed by an immediate. Changed calls and RIP-relative data accesses respectively number 32 and 6 for x86, 76 and 14 for live-admission-a8, 53 and 14 for photo-decodeurs. Raw comparisons precede this analysis. No binary was normalized. No logic change was identified in these differences. Indirect references, observable addresses, diagnostics and unexecuted paths limit the conclusion.
- **Attribution.** Both rebuilds at the original location matched the original hashes. The order of functions differs across revisions. The measurements do not identify a compiler-internal cause. Both builds reported the rust-objcopy/libLLVM warning. Explicit llvm-objcopy processing succeeded.

## Guest runs

Twelve sequential boots on QEMU 11.1.4 TCG at 384 MiB, ten Q35 and two ArmVirt. Loaded SHA-256 prefixes are `948077a0fb6c` for arm, `3a78ed4e514d` for x86 and `085f9e5fc967` for the eight q35 cases. NET4 uses `7cd52c8f1397` on Q35 and `1a60f7ea7035` on ArmVirt. Inactive variable stores, per-boot PK, KEK, db and dbx checks, removal under lock. The x86 guests used checked stripped kernels. ArmVirt GICv2 loaded the raw kernel.

- **Ordinary arm and x86.** One `smp-test` boot each with one vCPU, two IPC actors, 1,000 round trips and final rendezvous. No multicore or Ethernet conclusion from this test.
- **q35, emulated 82574L.** Two generations each for `multi-msi`, `multi-msix`, `multi-reprise` and `multi-neuf`. Two releases of eight frames per scenario, eight common frames for reprise and eight fresh frames for neuf. In `retard`, one pending wait purged, debt and eight frames retained, readmission denied. Peer observations and descriptor checks are separate. Historical MSI 3/4 remains unexplained.
- **q35, long exchange.** ARP, NDP, IPv4/IPv6, echo, DHCPv4/v6, DNS, UDP and TCP with the local peer. Of 930 captured frames, 611 TX settled, 608 delivered after deliberate filtering of TX numbers 7, 8 and 25, and 319 independent RX through PORTAL 6. The last TX notification observed 1,133 IRQs, followed by 1,135 at final RX DD. The 1,135 remappings are scenario-specific. No general one-to-one rule. Terminal check passed.
- **Separate NET4 builds.** Q35 Ring 3 and ArmVirt EL0 with `ethernet-net4-ram` and embedded actor. Ten cycles per ISA with 410 TX and 404 RX each, IPv4/IPv6, DHCP, DNS, UDP and TCP. Readers checked 8,140 collections and rejected 793 NET4, 30 isolation, 54 page and 20 notification offline mutations per ISA. These distinct ELF hashes cannot stand in for the ordinary kernels.
- **Passive profiles.** Compilation and static analysis only. The photo-decodeurs stack check reports 76,264 bytes excluding saved registers. Runtime impact remains open for both. The matching model ELF had no dedicated rerun. No run above 384 MiB, no change to allocations or address conversions in this review, no memory pressure measurement.

## Storage attribution correction

For the five Ethernet runs, `bail_q35.profil` maps `retard` to `multi-piloteperdu`. Recorded profiles and the checked Foundation adaptation of `banc.py::executer` establish the following arguments. The logs retain profiles and counters, without a complete argv snapshot.

```text
-machine q35,accel=tcg,smm=on,sata=off
-device virtio-blk-pci,addr=06.0,drive=interne,disable-modern=on,romfile=
-device virtio-blk-pci,id=stockage,addr=08.0,drive=donnees,disable-legacy=on,iommu_platform=on,romfile=
```

The `sata.raw` canary at 06.0 and the read witness at 08.0 are **VirtIO-blk**. Canary and boot medium counters stayed unchanged. Final read counts were 270 for multi-msi, 273 for multi-msix, 272 for multi-reprise, 273 for multi-neuf and 134 for retard, with no writes or additional FLUSH. Its domain and routes were checked at the observation boundaries.

**Targeted FR/EN erratum.** “SATA witness” in [owner, line 33](../v025-titulaire-oem/README.en.md#L33) and [publication, line 36](../v025-publication-oem/README.en.md#L36) means VirtIO-blk. Archived evidence at `c8edb6746e5705c8f5b26d6c0ba07007c235b88e` and `59a6b165937af3fbe66654ea8c1fc71240ab8a7d` confirms reprise, neuf and retard with the same device selection for both reports. Isolation and accounting results retain this scope. Historical reports and checksums remain intact.

The separate `sata` (ide-hd on ide.0) and `nvme` (nvme at 06.0) profiles reject “AHCI herite actif” and “propriete NVMe non remise” respectively. Zero frames, zero remappings and no takeover, additional writes or FLUSH. [PCIe lot 2](../v025-pcie-autonome/README.en.md) autonomous reads remain tied to NovaOS `b20858a0a8deb0161288deecc7cae19ae0a8ea8a`, Kernel `8f20c7d3343b677b14e77ed3fcb4fbda40269d5c`. Its separate voisin-nvme/ahci and suite-pcie profiles were not rerun.

No new OEM access, physical TGP/ALX evidence, change to the 70 refusals or GM107 veto. Death between TX consumption and DD and an old DMA/IRQ completing after sealing remain untested. Mandate 3 has not started. A8 closed, v0.25.0 open.
