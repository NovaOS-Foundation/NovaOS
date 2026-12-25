# Dynabook · Manual EFI invocation and single-screen result · Stage 5

[First passive test decision](decision.en.md) · [Français](README.md) · [Replay](reproduire.md) · [Independent reader](relire.py) · [Stage 4](../v025-appel-dynabook/README.en.md)

**One Q35 boot, two parent entries and a single diagnostic.** After the first return OVMF invoked the parent again. Without fresh input it timed out before loading the child. The complete result fits the host fixture’s 80 × 25 grid. Firmware acceptance of both applications and the return policy still need to be established for the PC. No physical test on either the Dynabook or MSI. No medium for PC use.

## One interaction per invocation

The [parent](../../../boot/dynabook-remise/appel.c) requires explicit laboratory and [manual confirmation](../../../boot/dynabook-remise/manuel.h) selections. It checks the current console with `QueryMode`, the cursor origin after clearing and mode stability before invocation and on return. Below 80 × 25 it requests a three-second delay and displays a short refusal if the width permits. Without reliable dimensions it returns without launching. No video mode change.

Each invocation starts with no saved state. Before D, between D and V and after V, 40 polls at 25 ms intervals must remain quiet. Each prompt permits up to 480 polls. A key on the first poll, an ambiguous code, another key, a repeat, Escape, an error or a timeout invalidates the attempt. The caller checks the input again immediately before setting child options. A residual event after loading results in unloading without execution. EFI Simple Text Input reports events. It cannot prove physical key release or distinguish a user from an automated input source.

The [builder](../../../boot/dynabook-remise/construire_appel.py) pins the child digest and verifies a single embedded copy. The parent checks CRC in memory, the loaded image protocol, parent identity and vacant options. It supplies the terminated 38-byte UTF-16 `dynabook-remise-v1` selection itself. There is one call site for `StartImage`. No alternative load attempt. The photo delay requested through `Stall` is 15 s under unchanged EFI watchdog policy. Neither application calls ExitBootServices, writes persistent state, reboots or launches an OS.

## Products and loading limits

NovaOS candidate `c1c2b6190b391459efe689f83aae67113b122a0b` over `51fab581e40c6cdffcf9416198c7b333f895ad03`. The two assemblies passed checks for 9,470 and 9,472 files with all nine locks unchanged.

| Product | SHA-256 |
|---|---|
| Rebuilt historical PE, excluded from the CD | `a09faa2978c1712d38d07c4525c9cd57ecdfcd8d7130efaf176704b03d111467` |
| Compact diagnostic embedded at offset 3,600 | `379658b9f3717a77affe74ce3ca8b612e333c9f296e33345373c0e02932a1b6f` |
| Manual BOOTX64.EFI | `95b6c68db4ad4abba6423e61c84dd83e3a94bcb1091399d3193c2fc32a9bc3cf` |
| Temporary Q35 CD, removed | `ad083e0fb78f81f99ef29828e09c6b2de0f6d5f1bb80c16d1fef7b0dafa522b6` |

The [runner](../../../boot/dynabook-remise/laboratoire_appel.py) boots the parent from the CD’s EFI fallback path. The parent gives `LoadImage` a memory buffer without a file path. Both PE certificate directories are empty. Checksums confer no rights. Acceptance of the parent and of its child buffer under current TECRA policy remains unknown. The [earlier passive test](../v025-passif-cible/resultats/README.md) reported Secure Boot off during that test and restored afterward. It establishes nothing about the current pair. No settings change is proposed. For a separate signed edition, sign and verify the child before embedding it and signing the parent. Qualify both, including memory loading. Stop if existing policy rejects either.

## Results on 13 December 2026

| Execution | Findings and scope |
|---|---|
| Darwin ARM64 and Rosetta x86_64 | Per ISA, [53 parent cases](../../../boot/dynabook-remise/essai_appel.c), 48 selection cases and 88 plan cases compared across both presentations, optimized and under UBSan. Same reason checks, service counts and return. Preprocessed target sources match outside the title and two display function bodies |
| [Host display](../../../boot/dynabook-remise/essai_photo.c) | The previous child’s 23 lines plus parent messages could scroll. Only the photo edition condenses [title and status](../../../boot/dynabook-remise/prequalification.c) and [report](../../../boot/dynabook-remise/inventaire.h). The synthetic sharing case replayed character by character through the parent fits in 74 columns by 23 rows including the return. The end message uses row 24 after the delay. Boundary tests reach 79 characters with checked CRLF |
| Q35 x86_64 TCG, QEMU 11.1.4, 384 MiB, one CPU | No NIC, spoofed identity or host disk. One QMP pair, D at 3.457 s and V at 5.730 s following their prompts, with releases. Product and BIOS mismatch, no diagnostic PCI inspection, trust assumption unused. Actual `EFI_ABORTED` return |
| 1,280 × 800 display | 41 identical frames from 6.892 to 21.417 s, spanning 14.525 s. No continuity inferred between samples. Minimum console size and a matching target were exercised only on the host |
| Firmware fallback | End of delay and BdsDxe failure for Boot0001. A fresh D prompt with no further QMP input. Timeout observed at 35.184 s followed by the OVMF manager prompt. QMP stop at 36.335 s. Physical firmware may make another choice |
| Independent checks | Ten trace changes rejected per ISA. Temporary CD, 331,776 bytes read, no writes. One inactive 5M copy checked before and after the boot under the shared lock. PK, KEK, db, dbx and Secure Boot settings unchanged. Normal journal entries and two allowed initializations, unchanged originals, copy removed |

Early builds exposed a compiler flag list overwritten by a loop and an invalid implicit return from a renamed test entry point. The final build separates flags and integrates the parent test directly. First failures retained. A preliminary command missing a Python import was corrected before qualification. The included historical suite also ran its inert management subtest during development. The candidate skips that subtest for display comparisons. No new continuity model or VT-d reader. No additional memory sizes or guest profiles because the change concerns input and display. Live, A8 and 7fde4fa2 remain unchanged.

**Decision limit.** A first on-target photo might locate the actual refusal and available PCI and DMAR observations. The [stage 3](../v025-etat-boot/README.en.md) unknowns remain. No authorized state handoff from the Boot owner, continuous DMA/IRQ protection, delegation or Ethernet takeover authorization. No USB or physical test.

Private archive `OS-archives/v025-manuel-dynabook-1312`, 42 verified records. Manifest SHA-256 `69eba4a008c3f15435ceccb85f74e946e9ee02ff2090ca840a62a9853ba70fec`. See `serie.log`, `controle.json`, `vue-6.png`, `vue-10.png`, `cas-arm64`, `cas-x86_64` and both replay reports. Sampled temporary peak 1,741,528 KiB. Temporary media, intermediate products and assemblies removed after dependency checks. Bench released.
