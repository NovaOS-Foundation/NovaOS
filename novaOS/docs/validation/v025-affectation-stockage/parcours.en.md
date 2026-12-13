# Does the first I219 trial require starting the NVMe driver?

[Français](parcours.md) · [Source checks](parcours.py) · 13 December 2026

**Dynabook TECRA A50-J I219-V13 — physical takeover untested. Software admission conditions unmet. Hardware feasibility undetermined.**

**Prefer retaining the existing storage owner.** The [D1–D4 guarantees](../v025-garanties-admission/README.en.md) L29–32 require preserving NVMe, its domain, its IRQs and the integrity of reads, with no additional writes or FLUSH. No reviewed requirement mandates that NovaOS launch a second driver to take over and release the I219 without frames. The existing owner would have to provide this evidence through return. The current Live system has no way to receive it. The [no-frame milestone](../v025-gestion-p25/README.en.md) L46 requires an intact neighbour. The TX/RX milestone L47 explicitly requires checking its reads.

| Situation | Decision under current guarantees |
|---|---|
| An already protected owner, identified for this boot and able to corroborate domain state | Compatible in principle. Keep that authority and borrow the facts from it. Its resources still need to be tied to the shared unit. |
| Silent NVMe, unknown driver or PCI observations alone | Insufficient. Silence establishes neither inhibition and draining nor preservation of existing uses and data. Accepting this state alone would require a decision on guarantees. |
| Launching the `nvme-lab` driver | Outside Live. That profile qualifies the Q35 controller `00:06.0`. It represents neither the previous owner nor the Dynabook controller `58:00.0` behind `00:1d.0`. |

## From boot to refusal

The starting revisions are NovaOS `12c088d8` and NovaKernel `e603fad2`. Kernel paths start at `novaOS/kernel/src`.

1. **Before NovaOS.** The I219 `00:1f.6` shares `0xfed91000` with the NVMe controller. Authenticated protection from before first exposure through EFI exit attempts and resumes remains unproven, including bus masters, aliases and persistent ME/SMM agents. Only the platform or its already responsible monitor can corroborate it. Missing evidence does not establish hardware impossibility.
2. **x86_64 Live.** The [original path](../v025-attribution-stockage/parcours.en.md) leads from Limine’s PCI inventory to the BSP. Under `smp-test`, `main_thread` calls `admission_a8::capturer`, which still passes `None` to `capturer_avec_gel`. On bare metal, with the bridge verified and origin data available, the candidate calls `recenser_sans_stockage`. `Observation::recenser_stockage` reuses PCI traversal. The borrowed view and key last only for the callback. The geometry of a single terminal `010802h` function and its bridge windows can be checked without issuing SSD commands. `PasseNvme::projeter` requires the current traversal key. Restoring the same values cannot clear an observed revocation or a failed callback. The ordinary report may still be available after corroboration fails. In `hardware/pci_inventory.rs`, `constater_passe` receives `None` for the reservation. After checking BAR0, the six words and bus/CPU address equality, matching geometry returns `Ok(())` without creating a `PreuveBar` or invoking a storage consumer. The physical index establishes no PI index.
3. **First access.** The observation supplies no owner, exclusive delegation for all 32 Ethernet BAR0 pages or `Gel`. When earlier prerequisites succeed, `memory/mac_passif.rs::sonder_mac` stops with `delegation exclusive absente` before any MAC read. `observer_pci` runs identification in Ring 3 and waits for actor exit without handing it the hardware. In the separate path with no Live caller, `Port::lier` would already read the MAC before the first `cycle_ferme` callback.

## What each check actually requires

**Laboratory comparison.** The `nvme-lab` profile owns a storage `Domain`. `superviseur_nvme::observer` provides no traversal evidence. Given a pre-existing reservation, `recenser_avec_stockage` allows a host comparison via `observer_avec`. `PreuveBar::confronter` revalidates the same manager, tracking record, reservation number and boot before comparing geometry. Return rechecks the evidence if the consumer succeeds. `Constat::examiner` checks the DID and ownership of the entire range before comparing the evidence. Even when it matches, `Origine` remains the refusal if all earlier conditions succeed. Identities alone cannot prove protection. This decision is separate from the Live geometry observation.

**Before takeover.** In the [host cold projection](../v025-voisin-froid/README.en.md), `hardware/physical_dma.rs::relais_froid` borrows storage state without accessing the controller. `Avant::verifier` followed by `PeriodeSuivie::couvrir` requires an independent cumulative measurement without incidents and the supervisor’s reference at every boundary. Checks bind the boot, owner, generation, DID, route, full BAR ownership and CPU prefix. Matching geometry or two identical snapshots cannot cover the interval. This test path issues no NVMe reads to perform the comparison. The `Superviseur` implementation for `Domain` still supplies no `Detention`, even after the completeness check.

**Inside the shared registry.** `hardware/physical_dma/natif.rs::installer` requests `perimetre_froid` before even looking up an existing unit. Under `boot/diagnostic-5u`, `garde.rs` L49–51 then `groupes.rs` L86–101 prohibit bridges on that unit. The [archived topology](../v025-voisin-froid/README.en.md) L42 has two. Both fresh and dormant paths remain closed in this configuration. Class `010802h` cannot be treated as `010000h`. `Unite::verifier_tables` L825–870 expects zero entries for unknown contexts and routes. An active translation hidden from the registry would therefore fail too. `prendre_et_rendre_oem_ferme` L6006–6060 checks the unit before `Port::lier` and during the cycle, without storage commands.

**With a network lease.** The [separate withdrawal check](../v025-quatre-blocs/README.en.md) selects `reprendre_avec_stockage` before freezing state. In `remise_plateforme.rs` L764–826 and 1687–1727, `Suivi::controler` verifies an identified read, its data and the counters. `verifier_fin_stockage` requires a read submitted no earlier than the withdrawal boundary. The legitimate owner must supply this observation. The [three autonomous laboratory reads](../v025-voisin-autonome/README.en.md) are historical evidence. Their count sets no threshold for takeover without frames. A missing witness precludes fallback to generic resumption.

**Next decision.** Define a revocable borrow from the already protected owner and compare it with the registry’s contexts and routes without reinstalling storage. The first discriminating test should preserve that neighbour and reject a foreign context entry, an unrecognised route or a break in epoch before `Port::lier`, even after apparent restoration. Adopting an existing shared unit with bridges would require a separate decision. This work leaves that scope unchanged.

**MSI GE62 E2400 — physical takeover untested. Software admission conditions unmet. Hardware feasibility undetermined.** AHCI ownership, aliases, DMI/PEG paths, INTx and the GM107 veto remain specific to the MSI.

## Offline verification

With Python 3.11 or later, `D` points to this directory, `entree` and `os` to the controlled assemblies, and `dep` to the Live A8 kernel `.d` file.

```sh
python3 -B "$D/parcours.py" "$entree" --entree
python3 -B "$D/parcours.py" "$os" --dep-live "$dep"
```

The reader distinguishes baseline and candidate, checking Cargo profiles, sixteen reviewed functions and selected direct references. `--dep-live` also checks type-checking dependencies. Lexical matching does not resolve macros or indirect calls. Type checking provides no evidence of PC execution. Host tests must call the new entry directly because `capturer_avec_gel` keeps the historical `recenser` call on the host.
