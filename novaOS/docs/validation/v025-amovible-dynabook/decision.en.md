# Decision · TECRA A50-J, reference BIOS 2.90

[Report](README.en.md) · [Français](decision.md)

**Laboratory media preparation is complete. No physical test is authorized.** The x86_64 reference file has no embedded certificate, measures 37,888 bytes and has SHA-256 `6adc8ad9fd10c121cea8777977a5e41490bf75464f22e529836e33131dd97b8b`.

| Question | Evidence |
|---|---|
| Does the removable path work? | Yes on Q35 with inactive OVMF 5M. Emulated USB boot, deliberate input, off-target refusal and return were observed. |
| Will the current TECRA firmware admit the file? | Unknown. A decision for this exact file and path under the current policy, including revocations, is missing. The [earlier run](../v025-passif-cible/resultats/README.md) recorded Secure Boot disabled and later re-enabled. The file hash grants no trust. |
| Will the diagnostic run on that PC? | Unverified. After D then V the program checks the loaded image and memory map. Exact product and BIOS checks precede PCI selection. File acceptance alone cannot predict those outcomes. |

## Deciding on a load-only observation

If existing records cannot settle admission, the project owner could limit a future observation to the **LAB 6** prompt. First review [scope](../v025-passif-cible/operateur.md) and [recovery](../v025-passif-cible/recuperation.md). Medium preparation and a single attempt on the named machine require separate approval including firmware version, digests and path. Firmware can initialize devices, invoke the application again or boot the next disk. Defer if those risks, required network inactivity or recovery are unresolved. A known refusal rules out a trial. No policy changes.

If later authorized for loading alone, the observation ends at the prompt. No D or V input. Timeout returns to firmware. A prompt attributable to the verified file would establish entry into the program. Its memory map would remain unverified. Missing or ambiguous output does not establish a Secure Boot rejection. Refusal, anomalies or another invocation end the observation without a retry. The [manual diagnostic](../v025-unique-dynabook/decision.en.md) requires a separate project owner decision. No I219 takeover or traffic.

## Next independent development

Compare each descriptor counted by [pages_boot](../../../boot/dynabook-remise/pages_boot.h) offline against the MMIO branch of `NovaKernel 1125e002, novaOS/kernel/src/hardware/physical_dma/lecture.rs::decrire` before any future borrow in [inventaire.h](../../../boot/dynabook-remise/inventaire.h). The filter counts UC-capable pages without read protection. Native access requires UC alone and additional constraints for Runtime, including an exact title and restricted attributes. In a separate revision, require a reason per unit and exclude ambiguous cache attributes or Runtime pages without a title from native candidates. Preserve the qualified PE. Independent decoding, an effective UC method under the Boot owner and continuous DMA/IRQ protection at handover remain [provider obligations](../v025-etat-boot/README.en.md) before takeover.
