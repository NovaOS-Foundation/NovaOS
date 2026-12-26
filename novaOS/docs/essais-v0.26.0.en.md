# Version 0.26.0 trials

[Français](essais-v0.26.0.md) · [Changelog](../../CHANGELOG.md) · [0.25.3 trials](essais-v0.25.3.en.md)

As of 26 December 2026. QEMU does not replace a trial on a real machine.

## Tried on a PC

Two trial images, with an external USB keyboard. The second was used on the MSI only:

| Part | Dynabook | MSI GE62 |
|---|---|---|
| Ordinary kernel, DMA protection, all processors | passed | passed |
| USB controller handled by the driver outside the kernel | passed | passed |
| Keyboard accepted with the six-digit code | passed | not taken in the first trial, passed in the second |
| Keyboard accepted with `Ctrl+O` | not tried | passed |
| Typing text on the USB keyboard | passed | passed |
| Other devices refused | webcam and card reader | one internal device |

On the MSI, the code was not taken in the first trial. The fault did not come back in the second, on the same port. **Its cause is still unknown.** `Ctrl+O` on the internal keyboard remains available.

The trial images included the `etapes-ecran` option, which the ordinary kernel does not have.

## Not tried on a PC

These parts were tried under QEMU only:

- several keyboards at once, and the delay after wrong codes;
- `Ctrl+N` and `Ctrl+L`;
- external hubs;
- the ten simulated attacks: hostile driver, silent or crashed driver, forged keystrokes, forbidden memory accesses;
- replacing a crashed driver;
- the published ordinary kernel, without trial options.

No real malicious USB device has ever been tried. ARM has no USB stack.
