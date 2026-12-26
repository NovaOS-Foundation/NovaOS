# Version 0.26.1 trials

[Français](essais-v0.26.1.md) · [Changelog](../../CHANGELOG.md) · [0.26.0 trials](essais-v0.26.0.en.md)

As of 26 December 2026. QEMU does not replace a trial on a real machine.

## Tried on a PC

Nothing yet. The trial image is ready.

## Tried under QEMU

The simulated PC boots from the USB key, then NovaOS takes the USB controller. After each scenario the key is compared sector by sector: only the announced slot has changed.

| Part | Scenarios |
|---|---|
| Consent, refusal, key without an authorised keyboard, locked session | s1, s2, s3, s9 |
| Another key, write-protected key, damaged table, CD drive, 4096-byte sectors | s4, s7, s8, s11, s12 |
| Eight slots filled, nothing erased | s5 |
| Key larger than the image, with the files macOS and Windows add | s13 |
| Four removals during writes with BOT, one with UAS | s6, u1 |
| Simulated keys lying about their size, replies or content | m1, m2, m3 |
| Key that is also a keyboard, very slow key | m4, m5 |
| UAS over USB 3 with streams, then lying enclosures over USB 2 | u1, u2 |
| Hostile driver asking for the log without consent | h11 |

The 18 scenarios of 0.26.0, keyboards, hubs and attacks, pass as well.

## Limits of the trials

No real UAS enclosure and no real malicious key have been tried. A lying USB 3 enclosure with streams has not been simulated. ARM has no USB stack.
