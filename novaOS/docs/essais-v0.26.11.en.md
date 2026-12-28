# Version 0.26.11 trials

[Français](essais-v0.26.11.md) · [Changelog](../../CHANGELOG.md) · [Permanent DMA protection](protection-dma-permanente.en.md) · [0.26.10 trials](essais-v0.26.10.en.md)

One kernel change: each card on a VT-d unit gets its own interrupt route.

## Tried on a PC

On 29 December 2026, with a trial image of the same code that still displayed 0.26.10. **Successful** according to Théo. Read from the logs kept on the USB stick:

| PC | Boots | USB controllers | Interrupt |
|---|---|---|---|
| Dynabook | 1 | `0068` and `00a0` | both; `00a0` had none before |
| MSI | 3 | `00a0` only | yes, as before |

No VT-d refusal. Windows still starts on both PCs. These boots also complete the 0.26.10 trials on the MSI:

- YubiKey enrolled, then used to log in and to unlock the screen, also when plugged in from the start;
- screen locked when the YubiKey is removed, and after a time without typing;
- after `usb --unblock`, an external keyboard stays blocked until Ctrl+O, then works.

The first write of the accounts after a boot took 1.5 s on both PCs, against 12 to 44 ms otherwise. The USB stick itself is the likely cause, not proven.

## Tried under QEMU

x86_64, full stick image.

| Part | Result |
|---|---|
| Two USB controllers on the same VT-d unit, boot stick on one and keyboard on the other | both have their interrupt; only one with 0.26.10 |
| Accounts, and blocked USB ports | passed |

On the development computer, the 119 VT-d library tests also check a full table, an altered table, a lost flush, and closing one route while the others serve.

## Not tried

- the network card and USB on the same unit: the ordinary kernel has no network driver;
- on a PC, devices plugged into both Dynabook controllers at once, with no precise record;
- ARM, which has no VT-d.
