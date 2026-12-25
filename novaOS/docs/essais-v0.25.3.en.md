# Trials of version 0.25.3

[Français](essais-v0.25.3.md) · [Changelog](../../CHANGELOG.md) · [DMA protection](protection-dma-permanente.en.md) · [0.25 closure](cloture-v0.25.0.en.md)

Status on 25 December 2026. QEMU does not replace a trial on a real machine.

The closure fixes of the same day change neither the x86_64 kernel nor the x86_64 programs tried below. They concern ARM and the network laboratories, exercised under QEMU only. [Table of trials](cloture-v0.25.0.en.md#trials-of-25-december-2026-under-qemu)

## Tried on a PC

| Part | Dynabook | MSI GE62 |
|---|---|---|
| Permanent DMA protection | passed | passed |
| Log on a USB stick | passed | passed |
| IOAPIC masking | effect not displayed | passed |
| Ordinary kernel, eight processors and keyboard | passed | **not tried on a PC** |
| Laboratory frames on the I219 network card | passed | **not tried on a PC** |

The Dynabook image also contained the `etapes-ecran` option, which the published kernel does not have.

## Not tried on a PC

These parts were only exercised under QEMU:

- refusals by `SYSCALL_FILTER` and `RANDOM_FILL`;
- blocking a hostile or hot-plugged card, for example on a Thunderbolt port;
- IOAPIC masking failures;
- the full Ethernet service, including NovaNet and the NovaDrivers packages;
- NovaAuth;
- NovaFS and storage on real disks;
- SDK 0.2.1 programs and their threads. On ARM, an application made with this SDK is now refused when the image is built;
- the whole ARM (AArch64) version, never tried on a physical machine;
- kernels compiled from the published revisions, whose code is identical to that of the tested images.
