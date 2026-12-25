# Dynabook · Removable boot in the lab · Stage 7

[Français](README.md) · [Decision](decision.en.md) · [Recipe](reproduire.md) · [Trace reader](relire.py) · [Stage 6](../v025-unique-dynabook/README.en.md)

**13 December 2026. Q35 started the exact stage 6 file from the sole ESP of an emulated USB disk.** This closes laboratory media preparation. The TECRA A50-J firmware was not tested. No field medium was produced.

## Provenance and contents

| Item | Value |
|---|---|
| NovaOS rebuild | `66e4e69a53bcce70437810c34970455e04bb7b3e` |
| Generator and harness | `057410c7a4d745eaa2833ae609fb823a863dec7c` |
| Reader fix and run | `35d326b5ca259282ccd1448fbe71ad4437fe5bff` |
| EFI/BOOT/BOOTX64.EFI | 37,888 bytes, SHA-256 `6adc8ad9fd10c121cea8777977a5e41490bf75464f22e529836e33131dd97b8b` |
| LICENCES.TXT | 278,433 bytes, SHA-256 `cb3cccc75709db3704a1e401a96c4243d142d3afb77b220f4faad2703df156a3` |
| Raw disk | 71,303,168 bytes, SHA-256 `67150890450aeee2f323102f11b120b69d5ae8ff042437eb98d912bfccc7253f` |
| ESP | SHA-256 `57e9c53ad42fa782cb4a38f80ba2f397f31016f2a760b4635b2641f56c3a8070` |
| Private evidence | `OS-archives/v025-amovible-dynabook-1312`, 36 files, manifest SHA-256 `7c7e2f097b68a0c36510b0b50ea36179ba3e46de5a4b66827f873ac64e9510aa` |

The [builder](../../../boot/dynabook-remise/amovible.py) reuses the GPT layout and FAT32 volume from the [5N passive media tool](../../../boot/diagnostic-5n/support.py). This fixture uses 68 MiB and 512-byte sectors. Its only partition covers LBAs 2,048 through 69,631 inclusive, or 33 MiB. All space outside the partition and tables is zero. No log volume. Sizes and GUIDs identify this test edition and impose no driver limit. The harness requires an unambiguous new file in a private directory and passes the same regular file opened read-only.

The [independent parser](../../../boot/dynabook-remise/lire_amovible.py) validates the protective MBR, both GPT headers and arrays, CRCs, FAT copies and service sectors, entries, chains and free space. Both extracted files match the passive reader as well. A single PE occupies 12 pages in memory and has no embedded certificate. No additional loader, OS or fallback. The banner remains **LAB 6**. Structural checks and binary identity preserve the scope of the standalone diagnostic evidence from stage 6.

## Measurements

- Darwin ARM64 and x86_64 under Rosetta. Eager import of `tomllib` in `qualifier.py` prevented the reader tests from starting on Python 3.9.6. The original error is in `import-initial`. Only Cargo checks now import the module. The disk stayed identical throughout the fix. On each architecture [regressions](../../../boot/dynabook-remise/essai_amovible.py) rejected 24 corrupted copies and seven output or selection errors. Each offline reader run rejected 16 trace mutations. The rebuild reproduced the stage 6 PE traces on both architectures.
- One Q35 TCG x86_64 boot, 384 MiB, one CPU, no NIC, SATA, CD or physical device passthrough. Changing the medium leaves the PE allocation rules and kernel intact. No higher memory points, Live, A8 or physical takeover tests on Dynabook or MSI. Earlier evidence retains its original scope.
- The [harness](../../../boot/dynabook-remise/laboratoire_appel.py) captured QMP state and serial output. OVMF loaded and started `Boot0001` from `PciRoot(0x0)/Pci(0x5,0x0)/USB(0x0,0x0)`. The virtual topology shows qemu-xhci, USB MSD on port 1 and a single read-only removable data volume. 65 reads, 560,640 bytes. No recorded writes, failed or invalid writes, flushes or discards. Extraction and hashes were unchanged after shutdown.
- The application waited at 2.747 s. The virtual keyboard pressed D at 3.854 s then V at 6.142 s after the second prompt at 5.038 s. Both keys were released. One decision, product and BIOS mismatched before diagnostic PCI access. 41 identical 1,280 × 800 frames over 14.585 s for a requested 15 s. Prompts, result and timeout matched stage 6 pixel for pixel. The return screen now identifies USB.
- At 22.265 s OVMF reported the expected `EFI_ABORTED` return. Firmware invoked the application again. Without input this prompt expired at 35.407 s and OVMF reported no bootable option. No second diagnostic, image loading, reboot or exit from Boot Services by the program. Firmware fallback is specific to this run.

## Integrity and cleanup

Nine unchanged locks. NovaKernel `1125e002`, NovaDrivers `af574708`, NovaNet `bf3f5920` unchanged. One inactive 5M variable store copy under the exclusive lock. Originals and PK, KEK, db, dbx checked before and after. Permitted OVMF initializations were `certdb=04000000` and `VendorKeysNv=01`. Copy removed under lock, then lock released.

Sampled peak of 2,549,108 KiB. Three verified assemblies (9,488, 9,491 and 9,491 files). Open files, consumers and dependencies checked within this run’s scope, excluding unrelated projects. Assemblies, disk and other run temporaries removed. Private evidence added 1,280 KiB, bringing archives to 89.005 GiB. Free space on the shared volume was 389.298 GiB initially and 389.062 GiB at sealing. That global change includes other activity.
