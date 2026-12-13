# Live x86_64 and an already protected NVMe owner

13 December 2026 · [Français](README.md) · [Recipe and hashes](reproduire.md) · [Reader](controle.py) · [Regression tests](test_controle.py)

**Dynabook TECRA A50-J I219-V13 — physical takeover untested. Software admission conditions unmet. Hardware feasibility undetermined.**

The contract permits keeping the existing storage owner. **The examined Live build cannot borrow its state.** The product includes the `UNITES` registry and cancellation code. We found no path that populates the registry from an owner of the current boot. Whether such an owner exists on the machine remains unknown. This delivery provides a reproducible check and a proposed handoff contract. It adds no unused production interface, constructor or favourable model.

## From the BSP to the first missing input

Measured Foundation revisions on `codex/ethernet-pcie-v025`. Kernel paths start at `novaOS/kernel/src` and 5U paths at `novaOS/boot/diagnostic-5u`.

| Repository | Revision |
|---|---|
| NovaOS | `00700964660cbb9390528881a559f902acab65e3` |
| NovaKernel | `ae396dff56ba9bb69fea199a77187011b7dcf70e` |
| NovaDrivers | `af5747080584ada2f88130b2bdcec0f74b793dea` |
| NovaNet | `bf3f5920e43b8e17a1a4924e844ef6739a362742` |

The [historical scope](../v025-relais-dynabook/README.en.md) and [neighbour report](../v025-voisin-froid/README.en.md) place I219 `00:1f.6` and NVMe `58:00.0` on unit `0xfed91000`. The NVMe function sits behind `00:1d.0`. Bridges `00:1c.0` and `00:1d.0` affect that unit. The historical records identify the target only. They supply no evidence for the current boot.

| Boundary | Code evidence | Missing fact |
|---|---|---|
| `main.rs` 170–180 and 216–218, `admission_a8.rs` 278–342 | Live `main_thread` calls `capturer`, then `capturer_avec_gel(None)`. Each PCI function has `titulaire: None`. `decrire_localise` can describe DMAR coverage. | The alias owner here is a PCI address. The domain owner, resource titles and custody require separate evidence. The local list of described units never populates `UNITES`. |
| `admission_a8.rs` 407–419, `hardware/pci_inventory.rs` 1003–1046 | With a verified bridge and inventory origins, `recenser_sans_stockage` passes `None` to `constater_passe`. Geometry may match. | An existing reservation must be borrowed before this pass. No Live caller of `recenser_avec_stockage` was found. The pass key and assignment evidence cannot outlive the callback. |
| `admission_a8.rs` 469–497, `memory/mac_passif.rs` 563 | If earlier checks permit the probe, `delegation exclusive absente` stops it before a MAC read. An inherited root is reported without walking its tables. | Exclusive PI/GCD child and page handoff is missing. No installation or takeover was attempted on a PC. |

Initial custody is required earlier than any of these boundaries. The conditional probe veto, the missing caller and the offline dossier rejections are separate results.

## Registry writers and readers

* `hardware/physical_dma.rs` 4–9 and `hardware/physical_dma/natif.rs` 131, 657, 739–797. The registry starts empty. The ordinary constructor path is `installer`, which binds a domain to the owner in the handoff. Its contract at 480–488 requires pre-existing exclusive authority, pinned views and, for a unit already held, neighbours under the same authority. Firmware tables cannot be adopted.
* Both direct calls found in kernel sources are in `banc_q35.rs` 656 and 688, outside Live. The bench rejects NVMe without a handoff (427) and handles VirtIO storage `1af4:1042` separately. The RAM constructor in `novaOS/tests/vtd_natif/invite_oem.rs` 200–221 and 293–299 is excluded. `hardware/mod.rs` 65 and `hardware/physical_dma.rs` 676 gate `nvme_domain` and `superviseur_nvme` on `nvme-lab`. The reservation at `hardware/nvme_domain.rs` 297 and the lab’s `vtd_lab` engine cannot populate Live. `hardware/pci_inventory.rs` 465–491, 836–875 requires a token and a bound reservation to receive a delegation. The test constructor is unavailable as a native source.
* `sched/process.rs` 522–529 and `sched/process/ipc/mod.rs` 420–446, 948–966, 1023. The OEM deposit starts empty. Only the bench call in `ipc/thread_probe.rs` 1233 hands over this receipt. On exit, `Child::join` can call `solder_oem`. Cancellation requires a matching process receipt and the required IRQ state after releasing Core. `reservation::Recu::annuler_pour` and `annuler` (`natif.rs` 4427–4428 and 4812–4830) look up and revalidate existing state under `UNITES`. This cleanup creates no unit or owner.
* `natif.rs` 320, 825–870 and 993. Lookup requires an existing group. Table checks depend on owned resources and hardware checks. Opening changes token state. None provides a passive reader of inherited state.

## Installation order outside Live

1. `installer` 480–573 calls `groupe_avec_ponts`. `groupes.rs` 12–83 runs `valider_titulaires` (`lib.rs` 215–225) before the parent and ACS checks. Unknown holders would yield `Refus::Alias`. This is conditional source analysis, without a hardware attempt.
2. The inventory class lookup, closed identities, handoff and overlap checks under `UNITES` precede `Region::map`. Vector selection after mapping admits `020000h` and `010000h`, excluding NVMe `010802h` and AHCI `010601h`. Calling this as a probe would already exceed read-only scope.
3. After boot identification, `perimetre_froid` (570) requires valid holders and `racine_neuve_possible` (`garde.rs` 49–52, `groupes.rs` 86–100). A relevant reservation or a bridge on the same unit can bar a fresh root even if group ACS checks passed.
4. Only then does lookup by base occur (573). A match requires `Origine::Froide` and the same scope among other checks. Fresh and dormant entries retain their own conditions. A populated registry would bypass none of these gates.

## Decision needed before integration

[Requirements D1 through D4](../v025-garanties-admission/README.en.md) and the [no-traffic milestone](../v025-affectation-stockage/parcours.en.md) require preserving the neighbour. A second driver is unnecessary under that contract. **Identify the authority already in charge and decide how to hand off a protected shared state.** Keep the path closed without that evidence. The following proposal changes no rights or Live policy.

1. The platform or its authenticated monitor must corroborate custody before first exposure, masters, aliases and persistent ME/SMM agents, EFI retries and overlapping protection through return. Delivery after boot services exit is possible if that history is verifiable. A late snapshot alone cannot establish it.
2. Before `admission_a8.rs:417`, the NVMe owner must supply a revocable borrow for the same boot and period, bound to its supervisor, function, token and titles over the full PCI extent. CPU views alone are insufficient. Compare within the `recenser_avec_stockage` callback and revalidate on return. [Assignment evidence](../v025-affectation-stockage/README.en.md) leaves origin and route unresolved.
3. The already protected unit and current domain need an authorised representation before comparison under `UNITES`. Check DRHD, SID, exact aliases, DID, contexts, owner, generation, ranges, titles and interrupt routes with their remapping entries. No implicit installation, adoption or insertion. Pin evidence before locking. No external callbacks, IPC waits or Core lock under `UNITES`. Release the registry before any Core decision on the holder and SEND.
4. Separately require exclusive PI/GCD ownership of the Ethernet child, an empty Ethernet domain and all other checks before `Port::lier` (`natif.rs` 6006–6060, `port_oem.rs` 263–303). This step would already read the MAC. Revalidate through return with continuous evidence. Loss, substitution, a foreign route, revocation or reuse remain disqualifying even if values return to their prior state. Read integrity under a network lease and after withdrawal remains a separate requirement (`remise_plateforme.rs` 764–826 and 1687–1727).

A future implementation must verify evidence from the actual owner at both ends and throughout the intervals, refusing before effects if it is missing. Another late inventory cannot change this decision.

## Qualification

* Controlled assembly of 9,419 files with nine matching locks. NovaOS readers `b7a4fa07070a5202a97a4db02244461f7f08f840`. Cross-check of sources, compiler dependencies, Live Rust intermediate representation (MIR) and both unstripped x86_64 ELF disassemblies. A separate compilation emits MIR. Both ELFs show `main_thread` reaching `capturer`, then `recenser_sans_stockage`. All five annotated references to `UNITES` in each ELF are in `annuler_pour`. These are static references. Direct-call checks alone cannot rule out all indirect calls. Optimisation and symbol names limit the reader to this edition.
* ELF `live-admission-a8` SHA-256 `75b9bdffaa661e3df47688710423862aa40c20cc6f140e5d5af04c481f3772ec`, `photo-decodeurs` `80106dfe5a664479aafdbd66752bd1723502f62ab68a7c89175d4b73e4ae7c47`. The `collecte-pci` feature graph was inspected without an extra build.
* Per Darwin ISA, ARM64 and x86_64 under Rosetta, 61 borrow tests, 70 cooperation tests and 14 5U tests passed. Four private-input cases were skipped per ISA in the selected suites. Sixteen expected compiler rejections including a borrow escape and 19 in-memory negative mutations per ISA. Offline recheck of 40 Dynabook and 30 MSI rejections for unresolved aliases matched the preceding results. GM107 veto and all 48 selectors retained.
* No boot, RAM sweep, storage command, active image, new collection, DMA/IRQ publication, takeover or transmission. Checks concern software and records. Live, closed A8 and product `e61efb0e` unchanged. **MSI GE62 E2400 — physical takeover untested. Software admission conditions unmet. Hardware feasibility undetermined.** Its AHCI neighbour remains separate.
* Private manifest `v025-detenteur-protege-1312/MANIFESTE` SHA-256 `b16e7426870dd53374dc049c1b116e76e4205348952195cec598cbacdbe5b2d9`. The 28 records occupy 732 KiB including the manifest. The two extractions agree. Removed 1,218,684 KiB of temporary files after dependency and hash checks. No change to source locks or kernel code.
