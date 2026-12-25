# PCIe lot 2 · autonomous reads after UEFI exit

10 December 2026 · [Français](README.md) · [Replay](reproduire.md) · [PCIe proposal](roadmap.en.md) · [Measurements](mesures.json) · [Controls](temoins.json)

**Reads resumed after a controlled pause** on separately emulated NVMe and SATA/AHCI controllers. Boot services have ended. NovaKernel rebuilds queues, submits new commands, handles interrupts and compares data. This terminal single-BSP fixture has no persistent block service. No outstanding command crosses ownership. A8 stays closed and v0.25.0 stays open.

[Hashes of measured kernels, EFI applications and traces](identites.json).

## Revisions and ownership

| Repository | Input | Measured revision |
|---|---|---|
| NovaOS | `cbac2d3da94683979d83eb0f5b7497ae2df34302` | `b20858a0a8deb0161288deecc7cae19ae0a8ea8a` |
| NovaKernel | `9cc9c69281eee7779f35d799af0bd381fbe0d322` | `8f20c7d3343b677b14e77ed3fcb4fbda40269d5c` |
| NovaDrivers | `b45d81074acc65425c54c52d57370d24b0d0ab0e` | unchanged |
| NovaNet | `2ec802c3eac30bafda509eaa32a383b2714567de` | unchanged |

Only the [Kernel lock](../../../../components/novakernel.lock.json) advances through three direct children and seven replaced paths in total. Lock SHA-256 `07a394404655e2f2f60bfa82c9aeb84760681fdaa113480a79d5f88c530bc763`. No additional imports. Review material follows the measured revision.

Under NovaKernel `novaOS/kernel/src`, `main.rs` requires closure of the RAM loan, EFI exit, sealing and the expected tables. `memory/firmware.rs` restricts new supervisor views of NVS to admitted queue and data pages. `arch/x86_64/interrupts.rs` installs gate 227 only for this profile. `hardware/mod.rs` checks the function, BAR, capabilities, idle state, route, notification and transport response. In `hardware/driver_resources.rs` a shared synchronous series blocks before each attempt and reopens only on validation. Closure consumes the series and grants no release authority. Checked u64 exhaustion stops before transport.

## Executed path

1. On Q35 TCG, OVMF and the fixture managers execute the [previous withdrawal](../v025-pcie-voisins/README.en.md). Five 512-byte sectors at LBA 8–12 are read before the pause. Engines, bus mastering and notifications are stopped before Limine. Boot media reside in RAM.
2. After EFI exit and handover the autonomous kernel checks the record and reads back sector 12 from memory. Boundaries J and K establish the starting point. The privileged fixture keeps domain 3 of 00:06.0 and interrupt remapping entry 3 to BSP vector 227. Only the closed fixture transport is reactivated. No boot service is called after handover.
3. The kernel reads LBAs 13 and 14 into separate ranges prefilled with A5. Byte j must equal (19 × LBA + 7 × j) modulo 256. Sector 12 stays intact. The [reader](relire.py) reconciles logs, descriptors, complete data, VT-d traces, controller state, handled IRQs, completions and QMP counters at L and M. Nominal reads advance from 5 to 6 to 7, and bytes from 2,560 to 3,072 to 3,584.
4. NVMe uses two queue creation commands and two reads on NSID 1. Phase, CID, SQID, head and status are checked. Four MSI-X notifications are handled. AHCI issues two READ DMA EXT commands on port 0. The kernel checks CI, errors, FIS and byte count. Two MSI notifications are handled. Nominal completion parks the engines again.
5. The two EDU functions remain distinct. The withdrawn target loses its domain and route. Neighbour 00:05.0 retains domain 2, vector 226 and its memory marker. Tables and acknowledgements are checked at boundaries and transactions in the engine trace. A second logical volume on **the same controller** (NSID 2 or port 1) receives no I/O. Backing hashes match before and after. Neighbour reads, writes on both volumes and FLUSH counts stay zero at observed boundaries including the SATA overlay. Concurrent storage load and two simultaneously active storage controllers remain untested.

Bus mastering is already allowed at the very start of this EFI profile. Evidence starts with the fixture guard and cannot cover earlier firmware allocations. The supervisor stops both Ethernet witnesses after observation, with SIGTERM recorded. Storage boots use the private Q35 exit.

## Measured results

26 new-profile boots, 13 per transport. One nominal run per size (384 MiB and 4, 16, 32, 64, 128 GiB), five disruptions or errors and two preliminary refusals at 384 MiB per transport. Large configurations exercise fixture addressing without stressing all RAM. Incidents target the second read.

| Case | Independent observation and decision |
|---|---|
| n · nominal | Two accepted reads, engines parked. Four validated attempts on NVMe including queue creation, two on AHCI. |
| e · error | LBA 16,384 exceeds the 8 MiB volume. One invalid read counted, no data accepted. NVMe reports a CQ error. AHCI signals TFES with CI still set. Three post-handover remaps and two handled IRQs on this AHCI path. Cause undetermined. |
| m · absent IRQ | Deliberate source masking. Data and completion are visible without a second read notification in the interval. Refused. |
| d · deadline | QEMU throttles reads to 512 bytes/s. At expiry no recognized completion and first word A5A5A5A5. Later the entire sector appears with little-endian first word 1F18110A. NVMe shows CSTS=2 without a valid second read completion. AHCI shows completion cause with CI clear. QMP pauses can advance backend processing. Exact timing relative to disabling bus mastering is unknown. |
| s · service interruption | Injected abandonment after actual notification and before consuming the response. Storage runs in the kernel. No separate storage driver process was killed. |
| c · integrity | Deliberately different last byte of sector 14. The command completes and the comparison rejects the data. |
| EFI 11 and 15 | Three lingering associations despite EFI success, or missing final WAIT despite equal indices. No autonomous command and no K boundary. |

Only the first read is accepted in the five incidents. The kernel stops new submissions, masks notifications and retains pages, queues, translations and reservations. PCI Command reads back as 0x402. No recycling even on nominal closure. The 250 million TSC cycle deadline is a fixture bound. Expiry proves no drainage. The two samples show why final data alone would mislead.

## Controls and limits

- 598 altered trace copies rejected on the new profile. Four reader regression tests. During development the oracle calculated 4 instead of 1 for SQ creation, conflated the expiry buffer with the final snapshot and expected zero invalid reads even in the out-of-range case. Corrections require the distinct observations. These reader mistakes predate its first commit. A nested build location was refused and corrected without changing the rule.
- Six additional historical PCIe boots at 384 MiB retain decisions 3, 11 and 15. Two further boots exercise Ethernet lot 4 at 384 MiB in Q35 Ring 3 and ArmVirt/GICv2 EL0. Ten generations, 1,771 matching BAIL lines and 783 + 30 rejected alterations per ISA. TGP/ALX queues remain modelled. Previous performance results retain their original scope.
- Native Darwin ARM64 and x86_64 under Rosetta. Eleven resource tests including three series tests, one table test and Ethernet and handover checks per ISA. Nine locked providers, two chain tests, nine common tests, registry and FR/EN sheets, 257 functions and 48 selectors retained. All 70 PCIe refusals match. No NovaSDK or public ABI change.
- Preparatory runs at `88c95521` and `697584f1` are kept separately. The latter compares expiry and post-observation state. Counts above refer only to the final technical candidate. No full boot menu, UTM, earlier Ethernet profile, large Ethernet RAM or Arm guest storage sweep. The new path is x86 Q35 only. Menus, Live profiles and Ethernet transport are unchanged. Physical boot validation remains required before any affected integration.

One BSP, one storage function, eight NVMe entries without wrap or one AHCI slot, one operation at a time and 512-byte sectors bound this reproducible experiment. No production capacity or other geometry is admitted. Server service requires discovery, bounded quotas, concurrency and recovery qualification. No physical test, USB media, firmware change, publication or merge. Freeze `33bfa7c6` retained.
