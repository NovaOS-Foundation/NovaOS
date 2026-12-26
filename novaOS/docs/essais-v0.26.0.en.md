# Version 0.26.0 trials

[Français](essais-v0.26.0.md) · [Changelog](../../CHANGELOG.md) · [0.25.3 trials](essais-v0.25.3.en.md)

As of 26 December 2026. QEMU does not replace a trial on a real machine.

## Tried on a PC

First trial image, with an external USB keyboard:

| Part | Dynabook | MSI GE62 |
|---|---|---|
| Ordinary kernel, DMA protection, all processors | passed | passed |
| USB controller handled by the driver outside the kernel | passed | passed |
| Keyboard accepted with the six-digit code | passed | **code not taken, cause unknown** |
| Keyboard accepted with `Ctrl+O` | not tried | passed |
| Typing text on the USB keyboard | passed | passed |
| Other devices refused | webcam and card reader | one internal device |

The trial images included the `etapes-ecran` option, which the ordinary kernel does not have.

## Not tried on a PC

These parts were tried under QEMU only:

- changes made after the first image: one code shared by several keyboards, port shown in the question, delay after wrong codes, count of digits received;
- `Ctrl+N` and `Ctrl+L`;
- external hubs;
- the ten simulated attacks: hostile driver, silent or crashed driver, forged keystrokes, forbidden memory accesses;
- replacing a crashed driver;
- the published ordinary kernel, without trial options.

No real malicious USB device has ever been tried. ARM has no USB stack.
