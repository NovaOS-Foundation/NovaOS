# Decision sheet · First passive Dynabook diagnostic

[Report](README.en.md) · [Français](decision.md)

**Recommendation — defer physical media until the loading chain is established.** The lab validated the interaction and screen. Physical operations remain unauthorized. The Q35 CD has been deleted.

## Conditions before authorization

- Exact TECRA A50-J, BIOS 2.90, I219-V13. Require an EFI text console of at least 80 × 25 and a firmware-recognized keyboard.
- Firmware would have to accept both the parent and its in-memory `LoadImage` with no child file path. Neither tested PE contains a certificate. Establish an existing trusted path for **both** or qualify a separate build signed by an already recognized authority, child first, then parent. Recompute the digests and qualify the exact build. Stop on uncertainty or rejection. Leave keys and Secure Boot unchanged.
- Have the return to the boot manager and the possibility of automatic fallback to another OS reviewed. Obtain separate approval for media, its digest and testing. This document does not authorize launch.

## Proposed interaction only after approval

1. Check the approved product banner. Release all keys. **Escape** cancels before confirmation. Residual input may cause immediate refusal.
2. At the first prompt tap **D** and release it. Wait for the second prompt before tapping and releasing **V**. Do not press Enter. Each prompt lasted up to about 12 seconds in the lab.
3. Leave the keyboard untouched. Photograph the whole screen during the requested 15 seconds once `Retour au parent / EFI_ABORTED` appears. Include the heading, first refusal and final line. Do not share screens unrelated to the diagnostic.
4. If firmware displays the prompt again, let it expire without confirming. Report any fallback or display change separately.

**Stop the test** if a setting change is requested, security policy rejects the image, the product is unexpected, the screen is too small, an error occurs, output scrolls, text is incomplete or exit is unusual. Do not modify firmware, repeat the gesture or override a refusal.

**Expected reading.** Refusal before any EFI exit attempt is normal. Depending on progress, the display reports the first target mismatch or current PCI and DMAR observations. `DRHD UC?` counts candidate pages. `abs`, `typ`, `acc` and `con` indicate missing pages, type, access and conflicts. The screen establishes no continuity, NVMe control or Ethernet takeover. A match never allows activation.
