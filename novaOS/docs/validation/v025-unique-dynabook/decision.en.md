# Decision brief · First passive TECRA A50-J diagnostic

[Report](README.en.md) · [Français](decision.md)

**Defer the physical diagnostic.** Laboratory results cover manual input and rejection of an unrelated machine. No physical PC, USB or firmware action was authorized.

| Item | Condition |
|---|---|
| Lab candidate | NovaOS `ed2436978f81c92deff28fd7dbe985f52081e23b`, one x86_64 BOOTX64.EFI, 37,888 bytes, no embedded certificate |
| File SHA-256 | `6adc8ad9fd10c121cea8777977a5e41490bf75464f22e529836e33131dd97b8b` |
| Missing fact | The TECRA’s current loading decision for this exact file on the intended path, including applicable revocations |
| To proceed | Establish acceptance, review fallback risks and the return procedure, then obtain separate owner approval naming the machine, firmware, medium, digest and scope |

The [older record](../v025-passif-cible/resultats/README.md) reports Secure Boot off during that test and back on afterwards. The present state and decision on this file remain unknown. The digest identifies the artifact. If the policy requires authorization, establish that this image already qualifies. A different authorized edition would need qualification of its final bytes. Stop on uncertainty or refusal. Keep Secure Boot, keys and settings unchanged.

## Reading the screen after separate authorization only

- Review [entry conditions](../v025-passif-cible/operateur.md) and the [approved return procedure](../v025-passif-cible/recuperation.md). BIOS 2.90, I219-V13, Ethernet cable disconnected, no network activation, EFI keyboard and text console of at least 80 × 25. Stop if firmware behavior could conflict with these conditions.
- Wait for “LAB 6”, release all keys, briefly press **D** at the first prompt and **V** at the second. Escape cancels. Inactivity times out. Any error, incomplete screen or repeated prompt ends the test without retry.
- Take one private photo during “Photo 15 s”. Record the first reason, product, BIOS and PCI stage. Depending on progress the screen may report function locations, paths, DMAR units, bus mastering, neighboring device class and observed memory coverage. Unknowns stay unknown.
- The application returns to firmware even on a match. Firmware may try another boot path or display another prompt. Do not confirm again. No continuous protection, handoff, control over storage or Ethernet takeover is established.
