# Decisions by family

[Français](plateformes.md) · [Fixture](README.en.md) · [Previous assessment](../v025-cycle-froid/plateformes.en.md) · [Measurements](../v025-courtier-passif/physique.md) · [Topology](../v025-plateforme-ethernet/README.md)

Three passive boots per PC remain observations of their original image. No new physical observations. UEFI specifies service exit and retries after an invalid memory map key. PI describes window allocation. Neither normative scope proves continuous DMA exclusion or exclusive BAR handoff on these BIOS versions. The driver references below document software behaviour. Initialization, queues, interrupts and shutdown informed the checks. No third-party code or prose imported.

## Dynabook Tecra A50-J · BIOS 2.90 · I219-V13 TGP

Linux e1000e and FreeBSD em recognize the family, handle rings and conditionally flush before certain transitions. SWFLAG arbitrates local access. The FFLT_DBG clock bit cannot settle descriptors. The model requires three commands, MAC idle and continued ownership before returning SWFLAG. It also requires stable PCH status at +0xe4 with bit 8 clear. Missing, changing or flush-required status retains resources. No forced flush, extra descriptor, reset or D3. This conservative refusal applies even though other drivers also inspect TDLEN.

Before producing the privileged guard, establish filtering or inhibition and drain of every master from the first sensitive page, including EFI retries, for this boot. Establish PI relinquishment over all 32 BAR0 pages and exclusion of SMM, Runtime, ME, MAC and PHY agents. Cover population freeze, interrupts, invalidations, neighbours and storage through return. RTPS without TES on one unit leaves prior continuity unknown. PCH status semantics in operation and posted write completion still need corroboration. Admission denied.

## MSI GE62 6QC · E16J5IMS.11D · E2400 ALX B0

Linux alx stops queues before engines, waits and checks four busy states. FreeBSD alc also handles interrupts, DMA synchronization and deferred work. Its 128-byte DMA write burst choice for this family warrants checking applicability to B0 and actual configuration before transmission. No automatic change follows. The fixture keeps INTx masked, checks four commands and rejects each busy bit separately. Actual settling times and independent drain acknowledgement remain unknown. Timeout cannot release resources.

The same time coverage applies. Additionally establish bidirectional request and completion routing across PCH, DMI and PEG, including aliases and faults. A113 advertises ACS 000f with observed control 0000, failing 001d. No ACS/P2P exception. GM107 veto retained. Admission denied to protect storage and neighbours.

## Shared decision

Firmware-specific design evidence coupled to a verifiable handoff, or equivalent technical evidence covering the entire interval, could support evaluating the guard. No prescribed OEM certificate. A final photo or successful exchange cannot recover earlier history. No PC run requested. Proposed next software step subject to review, connect existing privileged lab acknowledgements to reservation ownership and verify retention if one is missing. Keep both profiles separate and Live closed.

## Reading references

- Linux 7.4-rc2, GPL, `97d73c8251226cf27cc6656b4c542869bb8c69fa`. Intel [netdev.c](https://github.com/torvalds/linux/blob/97d73c8251226cf27cc6656b4c542869bb8c69fa/drivers/net/ethernet/intel/e1000e/netdev.c#L3905) 934, 1235, 2935, 3894–3927, 4300–4360, 4648, 4764, 7772, [e1000.h](https://github.com/torvalds/linux/blob/97d73c8251226cf27cc6656b4c542869bb8c69fa/drivers/net/ethernet/intel/e1000e/e1000.h#L79) 79–80, [ich8lan.c](https://github.com/torvalds/linux/blob/97d73c8251226cf27cc6656b4c542869bb8c69fa/drivers/net/ethernet/intel/e1000e/ich8lan.c#L1883) 1883, 1946, 5034–5040. ALX [main.c](https://github.com/torvalds/linux/blob/97d73c8251226cf27cc6656b4c542869bb8c69fa/drivers/net/ethernet/atheros/alx/main.c#L1121) 164, 216, 944, 1121, 1350, 1362, 1882, [hw.c](https://github.com/torvalds/linux/blob/97d73c8251226cf27cc6656b4c542869bb8c69fa/drivers/net/ethernet/atheros/alx/hw.c#L376) 376–401, [reg.h](https://github.com/torvalds/linux/blob/97d73c8251226cf27cc6656b4c542869bb8c69fa/drivers/net/ethernet/atheros/alx/reg.h#L329) 329–341.
- FreeBSD releng/14.3, `833d39bd2e38421a14ea489a956261a0fa993fbc`. Intel [if_em.c](https://github.com/freebsd/freebsd-src/blob/833d39bd2e38421a14ea489a956261a0fa993fbc/sys/dev/e1000/if_em.c#L2361) 260, 955, 1411, 1528, 2361, 3007–3039, [e1000_ich8lan.c](https://github.com/freebsd/freebsd-src/blob/833d39bd2e38421a14ea489a956261a0fa993fbc/sys/dev/e1000/e1000_ich8lan.c#L1893). ALX [if_alc.c](https://github.com/freebsd/freebsd-src/blob/833d39bd2e38421a14ea489a956261a0fa993fbc/sys/dev/alc/if_alc.c#L1514) 131, 1514–1521, 1678, 3017, 3911, 4223, 4302–4454, [pci.c](https://github.com/freebsd/freebsd-src/blob/833d39bd2e38421a14ea489a956261a0fa993fbc/sys/dev/pci/pci.c#L4904) 295, 4904.
- UEFI Forum [UEFI 2.10 §7.4.6](https://uefi.org/specs/UEFI/2.10/07_Services_Boot_Services.html) · [PI 1.8 V §10](https://uefi.org/specs/PI/1.8/V5_PCI_HostBridge.html).
