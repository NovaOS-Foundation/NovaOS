# Ethernet page coverage across EFI, Limine and the BSP · v0.25.0

13 December 2026 · [Français](README.md) · [Recipe, revisions and binaries](reproduire.md) · [Per-boot measurements](resultats.json)

**Four final eligibility checks passed and 38 expected rejections occurred** in 42 boots of the private `ethernet-oem-amont-ram` profile. Both simulated families used the same binaries. The guest checked its actual Ring 3 owner in a closed domain. Every allocation remained reserved. There was no DMA context or interrupt route publication for the allocation, programming, activation, traffic or release.

## The maps changed between observations

| Q35 x86_64, one BSP, no NIC | Boots | Passed / refused | Nominal descriptors before StartImage → delivered by Limine | First reserved frame in nominal run |
|---|---:|---:|---:|---:|
| 384 MiB, TGP | 16 | 1 / 15 | 123 → 128 | `0x13f26000` |
| 384 MiB, ALX | 16 | 1 / 15 | 123 → 128 | `0x13f26000` |
| 4 GiB, TGP | 5 | 1 / 4 | 119 → 123 | `0x14003f000` |
| 4 GiB, ALX | 5 | 1 / 4 | 117 → 121 | `0x14003f000` |

Both upstream readings agreed in each boot. Observed EFI maps had a 48-byte stride and descriptor version 1. At 384 MiB the two stages reported 5,904 and 6,144 bytes. At 4 GiB the first boot showed 5,712 and 5,904 bytes. The next nine started at 5,616 and reached 5,808 whenever the loader map was examined. Neither the cause of the global differences nor a family dependency can be inferred.

In **24 comparisons** between the PE and Limine, a single EFI type 10 descriptor covered both 4,096-byte pages from `0x06100000` with unchanged raw attributes `0x0f`. The record occupies the first page. The witness starts at `0x06101000`. The generic BSP map reports ACPI NVS for the same 8,192 bytes and exposes no EFI attributes. At 4 GiB, a reserved frame exceeded the 32-bit address range. Both NVS pages remained low.

## How page coverage gates attachment

1. **EFI.** The [private application](../../../tests/efi_cooperation/src/amont.rs) reserves two pages, loads Limine and issues two `GetMemoryMap` calls before `StartImage`. [Each observation](../../../tests/efi_cooperation/src/amont_carte.rs) retains geometry, an intermediate key, a digest and both ranges. [Format v2](../../../tests/efi_cooperation/liaison.rs) distinguishes `NETAM002` and `NETOB002`. Bytes 160 through 239 encode two 40-byte records in usage order, each carrying a usage tag, type, target page, descriptor base, length in bytes and full 64-bit attributes. SHA-256 covers the first 240 bytes. All bytes after offset 271 must be zero. The exit callback checks both pages and only marks the witness. It calls no EFI service. The [previous edition](../v025-amont-efi/README.en.md) retains its own reader and recipe.
2. **BSP import.** NovaKernel extends the guard of the single `EfiMemoryMapRequest` in `boot.rs` to the private profile. `memory/firmware.rs::remise_oem::importer` consumes the attempt before copying. The revision 0 response must precede loader reclamation, with base revision 3 and only the BSP online. The raw pointer, the 40-byte object with 36 meaningful bytes and the map are bounded. Both extents must be disjoint, uniquely covered by reclaimable loader memory, outside the image and outside network pages. The header and contents are read again. Checked operations cover addition, multiplication, the 48-bit physical mask, alignment and length. Accepted strides range from 40 to 256 bytes in steps of eight. Each map has a private 512 KiB implementation budget inherited from the PE. Excess or allocation failure stops import. A larger budget would require coordinated PE and reader changes.
3. **Permissions and coverage.** The BSP walks its tables before and after the read through a supervisor-only, read-only, NX window and checks removal. The loader's direct alias remains supervisor RW/NX. The NVS pages must have no such alias. RO/NX refers to the read window. The destination buffer is writable private memory. All three views must uniquely cover each entire page. Reordering, merging and splitting between the two pages are allowed. Full EFI attributes must agree for each page. The PE and loader maps can differ elsewhere. Split layouts were exercised on hosts.
4. **Decision.** [The BSP](../../../tests/vtd_natif/amont_bsp.rs) can only retain an origin with an accepted import, the launch challenge and a complete 16/32-byte boot pair. The [supervisor](../../../tests/vtd_natif/titulaire_ferme.rs) consumes it once for the actual process, SEND channel and unit. It retrieves the same receipt entrusted to `Domain.oem` under `UNITES`. The [closed check](../../../tests/vtd_natif/registre_ferme.rs) retains the serialized decision and title check on return. No IPC wait occurs under this lock.

## Rejections and controls

- At 384 MiB, seven original faults per family in the record, challenge, generation, map, usage or exit signal stopped import before comparison. Two substitutions targeted the domain or holder. Two revocations targeted the decision or return. In the latter case the intermediate decision passed and the final eligibility check failed.
- At both sizes, four injections per family withheld the local response or altered only the extracted witness projection after reading, by changing XP, type or coverage. The actual loader map was never modified. The raw comparison precedes all changes to that projection. The recipe documents the XP issue reproduced on hosts and its correction.
- Each independent boot used PID 1, channel `4611686018427387905` and incarnation 1. A second process got a different channel and could not reuse the original title. TGP retained 258 pages, ALX 259, both retained five tables, with zero submissions and the modeled neighbor intact. The log names the outer frames. The registry checks intermediate frames. The [offline reader](../../../tests/vtd_natif/lire_continuite_nvs.py) checks the printed observations and decisions. Uniqueness over the full maps depends on the PE and kernel.
- The [BSP-only control](../v025-remise-invite/README.en.md) was rerun on its own binary at 384 MiB, with two eligible and 24 refused. The [three EDU controls](../v025-retrait-efi/README.en.md) yielded FERME_RAM for case 0 and QUARANTAINE for cases 7 and 13. These 29 boots exercise separate paths.

## Remaining admission requirements

The observations establish agreement at sampled boundaries. They cannot detect a change reversed between reads. The last key accepted by `ExitBootServices`, authenticated firmware identity and custody before boot remain unknown. The transported map does not establish which map was accepted. The kernel fixture still provides the PI/GCD projection and five protections for the child. Its key 40 is synthetic.

| Platform and offline refusals | First external evidence | Targeted prerequisites |
|---|---|---|
| Dynabook Tecra A50-J, TGP/I219 `00:1f.6`, 40 refusals | Platform producer's authenticated DMA/IRQ custody starting before first exposure | Exclusive PI/GCD transfer of the function and BAR, end of Boot uses, exclusion of ME/SMM and other agents, boot binding and NVMe `58:00.0` continuity on the shared unit |
| MSI GE62 6QC, ALX/E2400 `03:00.0`, 30 refusals | The same initial custody and platform provenance for this boot | Child title, aliases, local/DMI/PEG paths both ways, GM107 non-interference, masked INTx, boot binding and distinct AHCI `00:17.0` lease |

**Proposed next software step.** The [test designation](../../../tests/vtd_natif/remise_invitee.rs) and [manager state](../../../tests/vtd_natif/projection_fermee.rs) are still assembled on the BSP. Transport an independent upstream designation of the lab child with its parent, function, segment, BAR, extent, attributes and owner for each page. Compare that with state held by the manager before `Etat::transferer`, `Suivi::confronter` and `Observation::avec_remise_mac`. Reject a second owner, foreign page or epoch break before any MAC read. Retain all five independent protections and the Live refusal. This separate scope needs approval. No physical test was started. A8 and physical mandate 3 remain closed. The v0.25.0 milestone remains open.
