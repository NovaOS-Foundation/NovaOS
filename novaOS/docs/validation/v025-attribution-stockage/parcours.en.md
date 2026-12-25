# From the first I219 observation to the first BAR read

[Français](parcours.md) · [Offline check](parcours.py) · 13 December 2026

**Dynabook TECRA A50-J I219-V13 — physical takeover untested. Software admission conditions unmet. Hardware feasibility undetermined.**

**MSI GE62 E2400 — physical takeover untested. Software admission conditions unmet. Hardware feasibility undetermined.** The GM107 veto stands. An NVMe reservation provides no evidence about aliases, DMI/PEG paths, INTx masking or preservation of the MSI’s AHCI neighbour.

## The first missing guarantee predates the first observation

The [protection decisions](../v025-garde-dynabook/README.en.md) and [D1–D3 guarantees](../v025-garanties-admission/README.en.md) require protection of the verifier, its data and the first allocations from their first exposure. The platform authority or its authenticated monitor must corroborate filtering or prior inhibition with draining, bus masters and aliases, persistent agents including ME/SMM, EFI exit attempts and overlapping protections through the last invalidation. We lack an identified producer and a channel tied to this boot. The local records do not establish that the BIOS is incapable of providing this service.

The broker may establish ownership after `ExitBootServices` under continuous protection. It still needs an exclusive delegation for child `00:1f.6`, the decoders and attributes for **all 32 pages** of BAR0 `[0x84400000, 0x84420000)`. The parent window cannot establish this assignment. The I219 and the NVMe controller `58:00.0` behind `00:1d.0` share unit `0xfed91000`. The [local projection of R05 5725](../v025-projection-nvme/README.en.md) stops at the first missing individual probe result, `00:01.0`. The P25 records and passive diagnostics from `7fde4fa2` remain separate acquisitions. None provides continuity for a current handoff. Another snapshot alone would leave this question open.

## x86_64 Live calls

Line references below cover the sixteen files checked against NovaOS `934be85f`, NovaKernel `31027e10` and NovaDrivers `af574708`. Kernel Rust paths start at `novaOS/kernel/src`.

| Boundary | Call and possible outcome |
|---|---|
| After final GOP selection, before EFI exit | [Limine](../../../boot/preparation-a8/limine.patch) L9–20 calls [nova_inventaire](../../../boot/preparation-a8/inventaire.h) L175–214. PCI I/O provides the location and configuration words at offsets 0, 8 and 12. This first identified read of the function leaves MAC registers untouched. Earlier firmware activity remains unknown. |
| BSP before loader memory reclamation | `main.rs` L79–90, 134–145, 179–180. `nova_start` leads to `main_thread` and `boot_id` initialisation. With `live-admission-a8` and `smp-test`, `admission_a8::capturer` calls `capturer_avec_gel(None)`. `boot.rs` L52–79, 129–143, 301–323 and `memory/firmware.rs` L203–211 expose the map and handoff. Neither the request to preserve the IOMMU, the 16 local bytes nor that map provides the key accepted at EFI exit or the history of protection. |
| Before Ethernet BAR access | `admission_a8.rs` L278–311 and 408–465 reads the inventory without an owner and, subject to prerequisites, calls `Observation::recenser` then `relever_mac`. `memory/mac_passif.rs` L348–399 and 427–565 may stop `sonder_mac` earlier on configuration or decoders. With otherwise consistent data, `delegation exclusive absente` stops the path before `delegation::ouvrir`. The refusal remains a line in the passive diagnostic. |
| Once processors are online | `main.rs` L216–221 and `admission_a8.rs` L679–735, 1117–1150 and 1308–1314. When prerequisites hold, `executer` and `bilan` can reach Ring 3 identification. `sched/process.rs` L606–619 runs `observer_pci` without a hardware handle, then waits for exit. No durable Ethernet owner or takeover SEND capability survives. |

A future `Gel` requires the five commitments in `memory/delegation_mac.rs` L36–84 and 102–130, covering EFI exit, termination of Boot uses, exclusion of persistent agents, memory continuity and exclusive routes and cache attributes. The diagnostic with a valid delegation would check the full BAR before reading STATUS at `+8` and would use pages `+0` and `+0x5000` (`memory/mac_passif.rs` L565–628 and `user/ethernet-pci/lecture_bornee.rs` L50–59, 164–170). The laboratory cold check `avec_titre_froid` stops before that read.

**Takeover without frames already has side effects.** No Live caller of `hardware/physical_dma/natif.rs` L5994–6060, `prendre_et_rendre_oem_ferme`, was identified. The drained empty domain, configuration, ownership and exclusions must hold **before** `Port::lier`. Under `UNITES`, the function checks the domain and views, then `lier` checks configuration and reads TGP offsets `+0x5b54` and `+0x5820` before the first `cycle_ferme` callback. Takeover then uses SWFLAG (`hardware/physical_dma/port_oem.rs` L263–303, 334–369, 403–429 and 550–608). Starting protection at this callback would be too late.

## What the storage source changes

- `hardware/pci_inventory.rs::attribution_pci` can compile for bare-metal x86_64. The local `Source::prendre` request in `hardware/nvme_domain.rs::discover` belongs to `nvme-lab`. After rechecking configuration and before the first NVMe BAR alias, `Stockage::reserver` receives this unique source tied to the BSP identity. Function identity and size come from the same admitted BAR, without independent observation. `reserver` protects the entire PCI range and rejects internal conflicts, including the base page of a known unit, assuming established identity translation from PCI to PA. The manager cannot establish that precondition. The local source and the laboratory registry do not provide two platform attestations.
- `lier` binds owner, increasing generation and DID. Both `emprunter` and `importer` use `vue`. `Emprunt::confronter` checks the reservation, boot, independent issuance and `couverture_bar` over the whole range. Loss of boot identity invalidates the source. Missing, foreign or replaced evidence, or its arrival after refusal, cannot restore this lease. `Domain::fin_stockage` uses `retirer_confirme` and leaves the BAR reserved. Even after `finish` removes both aliases, the remapper retains service frames. `Drop` keeps the manager in `RETAINED`. The lab path never calls `liberer_confirme`. Abandoning the token or entering quarantine leaves the range occupied.
- During read tracking, `sched/process/nvme.rs::exercise` calls `tracer_voisin` at `prepare`, `actif` and `avant_fin`. `hardware/physical_dma.rs::superviseur_nvme::observer` borrows the held domain. `Constat::examiner` calls `Dossier::exiger`. A missing DID yields `Domaine` first. For the Q35 controller `00:06.0` (`1b36:0010`) with only a local lease, `TitresAbsents` precedes the route check even with 8 KiB mapped by the CPU over 16 KiB of PCI space in the [Q35 profile](../v025-domaine-vide-nvme/README.en.md). A mismatch remains `TitresInvalides`. A complete delegation built under `cfg(test)` reaches `SansAffectation`. The diagnostic reports availability of the local borrow separately from valid ownership evidence. Ethernet refusal does not command any NVMe operation. This borrow supplies no independent evidence of BAR assignment, origin or route.
- The next software step is to compare the held reservation for the same period with independently observed PCI words, bridge path and windows from a complete traversal. An unknown visit, a foreign final page or a change at return must preserve refusal. The legitimate manager must still supply current ownership evidence per range, and the actual neighbour must be preserved on the shared unit. `natif::installer` L489–554 treats neither `010802h` nor `010601h` as `010000h`. The lab path leaves that admission rule intact.

## Reproducible review

In a controlled assembly with Python 3.11 or later, `OS` points to its root, `dep` to the Live A8 type check `.d` file and `a` to the directory containing `points-arm64` and `points-x86_64`.

```sh
python3 -B "$OS/novaOS/docs/validation/v025-attribution-stockage/parcours.py" "$OS" --dep-live "$dep" --points "$a"
```

The reader checks the receipt, relevant pinned sources, the digest of the sixteen files, Cargo profiles and selected direct references. The options also check the dependencies listed by rustc and the two `--exact` results per ISA. Without them the check covers only static review. Lexical matching does not resolve macros or indirect calls. Type checking provides no evidence of Live execution.

[The first test](../../../boot/preparation-a8/parcours_natif_tests.rs) L687–806 checks seven cases without ownership evidence, zero reads of both MAC pages and no residual mapping. [The second](../../../boot/preparation-a8/remise_mac_tests.rs) L495–555 covers one modelled agreement and 25 refusals per family on the host, including the last page, a map change and loss at return. Neither test runs a physical boot, a takeover or a VM.
