# Dynabook I219-V13 · Stop before the first EFI exit attempt

13 December 2026 · [Français](README.md) · [Recipe](reproduire.md) · [Reader](relire.py)

**The private x86_64 EFI diagnostic builds. On an exact target match, the first blocker is DMA and interrupt protection at takeover.** The application uses the inherited console and returns `EFI_ABORTED` to its caller. It never attempts `ExitBootServices` (EBS). A separate ELF stops if another loader invokes it. No PE to BSP handoff took place. No bootable media have been qualified.

Physical acquisition remains untested on both the Dynabook TECRA A50-J I219-V13 and MSI GE62 E2400. Software admission conditions remain unsatisfied and hardware feasibility is undetermined. MSI is outside this selection. The passive observations from 7fde4fa2 retain their original scope.

## Responsibility and risk

The experimental policy assumes earlier firmware trust only on the exact target. Prior activity may go undetected. The assumption establishes neither integrity, delegation nor actual protection. The [stricter policy](../v025-garanties-admission/README.md) retains its original requirement.

Tracing begins at PE entry. Responsibility would start at the earlier of effective control over a resource or protection and entry into the **first** EBS call. Bounded use of EFI services, temporary buffers, PCI queries and console output leave platform control with firmware. This program leaves the watchdog alone and never exits Boot Services. Firmware decides what happens after return, including any subsequent boot choice. NovaOS initiates no fallback, photo delay or watchdog expiry. Screen persistence after return is unknown.

In Limine 10.8.5 as prepared by the [existing recipe](../../../boot/preparation-a8/chargeur.sh), the x86_64 entry thunk clears its return address. The non-returning `uefi_entry` in `common/entry.s3.c` disables the watchdog before loading the kernel. The [historical inventory hook](../../../boot/preparation-a8/limine.patch) is too late for a normal return. The standalone program precedes Limine. Only the pinned picoEFI headers are used. Existing loaders are unchanged.

Services might be partly shut down on the first attempt. A stale key would neither restart earlier trust nor allow ordinary inventory work to resume. The prepared `common/lib/misc.c` checks the map call failure only for `retries == 0`. This diagnostic does not use that loop. A future transition needs preallocated capacity, retries restricted to a rejected key, restoration of buffer capacity and validation at every map call, a distinction between accepted and transformed maps, and uninterrupted protection through return. No retry ran here.

## Implementation

- The [PE](../../../boot/dynabook-remise/prequalification.c) requires `NOVA_DYNABOOK_REMISE_V1=1`. EFI system and Boot Services tables must match the known 64-bit sizes, signatures, revisions and CRC32. CRC32 provides no cryptographic authentication. Service pointers rely on the firmware ABI. A console is required. `selection` compares the image options to `dynabook-remise-v1` encoded in UTF-16 including exactly one final NUL, 38 bytes. A generic launch without this option fails.
- `identite`, `unique` and `lire_champ` require one SMBIOS provider, one type 1, one type 0, distinct handles, valid string indices and exact strings terminated within readable memory. The temporary map bounds reads only. The [local fixture](../../../tests/fixtures/hardware/dynabook-tecra-a50-j/inventaire.json) records `TECRA A50-J` and `Version 2.90`. Raw firmware spelling has not been measured here. Any other spelling fails. The application exports no source string, raw record, sensitive identifier or firmware address.
- Only after that match does `ethernet` locate every PCI I/O handle. It checks handle, interface and location uniqueness using a heap sort over temporary keys. There is no second bus pass. Only `0000:00:1f.6` may reach `configuration`. At most three 32-bit reads are issued, once per byte offset in order 0, 8 and 12. The expected values are `0x15fc8086`, `0x02000020` and zero under `0x00ff0000`, following the [prior check](../../../boot/passif-cible/sonde.rs). Stop on the first error. No Command/Status, BAR, capability, MAC or PHY read. A network revision establishes neither PCH stepping nor D3 history.
- Private working budgets follow the passive reader. One MiB covers the map including four spare strides. A separate one MiB covers the PCI list and keys after EFI returns the list. Map version 1 uses aligned strides of 40 to 1,024 bytes in multiples of eight. Each SMBIOS record is bounded to 65,535 bytes in a single descriptor. Any shortage blocks a match. EFI allocates its handle list internally before the size check. Each successful allocation gets one release request. A release error blocks acceptance.
- The kernel feature `dynabook-remise` is off by default and limited to `x86_64-unknown-none` with `live-video-6a`. The private `kernel/src/main.rs::nova_start` calls `boot.rs::nova_dynabook_refus`, the inherited video diagnostic and local park. No MP request or scheduler shutdown path from panic. A Keep IOMMU response never establishes isolation. The ELF accepts no positive handoff format. No SMBIOS or PCI result reaches the BSP. Missing video cannot change the terminal outcome.

## Evidence

| Check | Result and scope |
|---|---|
| [Same C entry](../../../boot/dynabook-remise/essai.c) on Darwin ARM64 and Rosetta | 48 cases per architecture. 37 with no PCI read, two with one, two with two and seven with three. The matching case used four SMBIOS queries, three map calls, three synthetic locations, three reads and four balanced allocations. Zero EBS attempts, retries, PCI writes, watchdog changes or image starts. Text checked in memory only. |
| BSP | Five refusals per architecture on the extracted Rust body with controlled inputs. Native ELF and MIR inspected. The first call rejects handoff, followed by display and local park. No kernel execution. |
| Separation | Both C builds without the exact private option fail. The build script refuses 92 other feature choices and the ARM target. Default, video, A8 and photo ELFs lack private markers and symbol. The private ELF build produced 501 warnings, mostly unused code and three deprecations. |
| Earlier policy on host | Per architecture, 73 reservation, 75 Ethernet, 20 cold checks and two selected upstream tests. Suites overlap. Two Ethernet tests and one cold test ignored under the original recipe. The broker accesses are intercepted. The model's 458 interruptions do not qualify EBS. No new storage campaign. |
| Historical decisions | 40 Dynabook and 30 MSI case-file refusals, GM107 veto and 48 selectors retained. Five private and six historical trace mutations rejected. |

The initial reader compared integrator history as part of provider identity, rejecting two valid assemblies. It now verifies the commit conveyed by each history proof separately and rejects substitution of the earlier history. All nine locks were checked. Only the NovaKernel lock changed.

An independent rebuild of the base did not reproduce all previous hashes. The linker script path alone did not explain the inventory actor difference. The candidate contains the previous binary version of that actor and both Ethernet drivers. Between the local assemblies, both passive kernels match in `.text`, `.data` and Limine requests. With the inventory actor fixed, `.rodata` differences cover eleven embedded ELFs and nine or eleven diagnostic line numbers. Symbol tables differ too. Global equivalence of embedded programs has not been established.

## Next decision

The insertion point is in `nova_prequalification`, after the final release and before any exit or loading step that could change protection. An owner must already maintain translation and interrupt isolation for every master of the shared unit including NVMe. The earlier TES observation only describes that instant. DMAR 05h, Secure Boot, a successful key and an inventory cannot cover the transition.

The next decision concerns an actual protection handoff at that point. A concrete development would connect an identified EFI manager or platform monitor to period tracking, keeping owner, unit, scope, tables, routes, neighbour and incidents under guard. The `Surveillance`, `Chronique` and `Mesure` contracts in NovaKernel describe tracking obligations. They supply no such owner on this machine. If none exists, establishing protection in NovaOS would move responsibility earlier and requires a separate decision. Later observations cannot fill the gap.

Future acceptance requires demonstrated overlap before the first attempt, across every retry and through BSP revalidation and return. A recorded loss stays terminal. D2 through D5 remain mandatory, including PI/GCD delegation of all pages, EFI users and NVMe continuity, ME/SMM and Runtime, power history and MAC/PHY idle state. Physical acquisition and release remain unauthorized.

## Provenance

Read-only local Linux `97d73c8251226cf27cc6656b4c542869bb8c69fa`. The files `drivers/firmware/efi/libstub/efi-stub-helper.c` and `pci.c` show map refresh on key rejection and optional bridge bus mastering restrictions outside bus zero. Those restrictions cannot establish protection of I219 on bus zero. In `drivers/iommu/intel/iommu.c`, the `platform_optin_force_iommu` policy differs from actual state. Some `init_dmars` branches can interrupt existing translation. `drivers/net/ethernet/intel/e1000e/netdev.c` and `drivers/pci/pci.c` distinguish memory enabling from bus mastering. No GPL code copied or such hardware action taken. Five hashes are in `linux.sha256`.

- NovaOS `36a0a3e1608dc098989b0f83299a6cf7d17c6917` → measured `381175b21e2fb6ddf33d55dc9f13fa4da44aa196`. NovaKernel `f9591d7c5e3cbd6f89192380a088a116da606844` → `1125e002c50faa0c605ce2cf6ac429963b076989`. NovaDrivers `af5747080584ada2f88130b2bdcec0f74b793dea` and NovaNet `bf3f5920e43b8e17a1a4924e844ef6739a362742` unchanged.
- PE `8117d5ff37c0e646f0eaff5c44c473f8437cd39a9c32a9af5b0008c584ca6e6f`. ELF `a30094f1ff6754d6036d74d8248109454bdfb115be630037417dddc8cd71183e`. [Build](../../../boot/dynabook-remise/qualifier.py). No PE execution, VM or guest RAM series. No PC, USB, image, real storage or traffic.
- `OS-archives/v025-dynabook-remise-1312/MANIFESTE`, 52 verified entries, SHA-256 `463e6f9edd92ae71a6db4bd584f93afbcfb9c9f177b210986ab6edb209a95380`. This archive uses 1,620 KiB. Overall archives 89.00 GiB. Observed work peak 2.713 GiB. Free space 389.54 GiB initially, minimum sampled 384.72 GiB, 387.37 GiB after cleanup. These measurements cover the entire volume. Both checked assemblies (9,434 and 9,437 files) and only this run’s temporary products were removed. Bench idle, no lock acquired.
- NovaOS, NovaKernel, NovaDrivers and NovaNet respectively have 68/54/9/5 local branches and 17/6/7/4 working trees. Local origin references 1/1/1/0. GitHub was not queried. One active task here, no new tree. Unpublished and suspended work awaits authorized review.
