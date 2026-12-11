# Taking control under a protected handover · 11 December 2026

[Français](README.md) · [Revisions, procedure and hashes](reproduire.md) · [Focused trace](prise.txt) · [Platform gates](../v025-garanties-admission/README.en.md)

**Mandate 2 is partial.** Both family models now enter the OEM port through the broker before its first operation. Neither PC is ready for an authorized test.

## Execution path

1. Previously the test took the port before giving it to the retirement authority. Now NovaOS `novaOS/tests/ethernet_pci/partage.rs::sequence` checks the entire handover identity, lease and mapping list before publishing translations through `poste.armer`. NovaKernel `novaOS/boot/diagnostic-5u/remise_plateforme.rs::Protegee::verifier_pour` compares these with the retained evidence and checks continuity. Failure permanently invalidates the guard and isolates the allocation. `GardeRam` forwards the check without returning a hardware credential. The same guard covers modeled EFI retries and neighbors.
2. In NovaKernel `novaOS/kernel/src/hardware/physical_dma/port_oem.rs`, `retrait::Retenue::prendre` requires independently admitted programming authority, exclusive access, valid mappings and external reservations that survive failure. Before binding the port, the authority checks the key, batch, PCI identity, BAR extent, guard, DMA target, aliases and installed route. It repeats these checks around `Port::prendre_sous_garde`, shared with the closed-domain sequence. The destination must remain stable and the sequence cannot roll back. Opening the IRQ tracker requires an atomic transition from zero. Dropping a credential cannot free the reservations. The older post-take constructor alone cannot start the active cycle.
3. The authority rechecks the target and neighbor against the handover. The model supplies memory, observations and progress. The port checks the plan before programming and verifies readbacks and the ALX load. `cycle_modele` and `terminer` check revocation, masking, freeze, idle, drain, purges on both sides of IRQ removal, DMA invalidations, independent TX/RX accounts, loans, sealing and corroboration before release. TGP returns SWFLAG only under guard. ALX keeps INTx masked. Loss of authority blocks IRQ tracking and isolates the allocation without compensating MMIO.
4. **Compiled only.** Under the unit lock, `natif.rs::prendre_et_rendre_oem_ferme` cross-checks boot, unit, group, owner, incarnation, epoch, token, SID and aliases at every boundary. It still requires a closed domain with no active engine, borrow, present DID, pages, leaves, route or IRQ. It cannot consume the active batch directly. No new caller.

## Two regressions, both host ISAs

* **Frozen IRQ tracker.** The new entry at `59258734` treated a closed tracker without a fault as available. With DRAIN set, the first TGP test reached four checks and SWFLAG 32 before refusal. Since `199454df`, a repeated check followed by atomic conditional opening prevents the first operation. This injection after publication now produces zero take guard calls and SWFLAG 0. Existing generic transitions remain unchanged.
* **Retirement before programming.** The new entry at `59258734` retained the route but the direct retirement path lost it before `terminer`. At `199454df`, a contradictory second view on retirement still allowed three commands and modeled IRQ/DMA removal before isolation. No release was observed. Since `10ddef3f` the route remains binding through the IRQ removal receipt even without activity. Activity-specific checks still depend on activity. Two views, isolation only, repeated refusal and retained pages. Each failing probe stopped at TGP. No failure is inferred on ALX. Both corrected regressions pass on both profiles.

## Results and scope

Each Darwin architecture ran 51 VT-d tests, 32 synthetic passive-path tests and 55 standard Ethernet tests, including the focused replay. Two excluded private cases used dedicated readers. Route results match 40 Dynabook and 30 MSI refusals. GM107 veto and 48 ABI selectors retained. NovaDrivers and NovaNet unchanged.

| Per family and ISA at modeled 384 MiB | Observed outcome |
|---|---|
| 8 pre-publication refusals | Missing link, boot byte 31, scope, final EFI map, generation, incarnation, BAR length or last page. A valid retry still fails, no mappings published, reservations preserved. |
| 6 post-publication quarantines | Changed route, frozen tracker, inconsistent second destination on take or retirement, generation lost before or after first command. No ring writes or exchange. SWFLAG stays at 32 after the first TGP command in the last case. |
| 1 normal cycle | TGP 258 pages and 512 slots, ALX 259 pages and 768 slots. Ten writes each, 20 or 18 readbacks, one ALX load. One frame each way. TX 1/1/1, RX 2/1/1 (posted, completed, settled), unused last loan accounted for at retirement. Four privileged readings, no retained pages, neighbor intact, second return denied. |

Actual host Rust checks and driver port. The test authority is `fin_bail.rs::Gestion`. PCI, device memory, BME, DMA, IRQ, UEFI handover, acknowledgements and neighbors are simulated. The nominal IRQ tracker count is zero. Model notices do not measure APIC delivery. These tests run no isolated process or actual IPC purge.

## Remaining boundaries

In `novaOS/kernel/src/admission_a8.rs`, `relever_mac` passes `None` to `memory/mac_passif.rs::relever_avec_titre`. If earlier checks succeed, `sonder_mac` refuses with « delegation exclusive absente » before reading the MAC. `memory/delegation_mac.rs::Gel` and `Lecture` cover passive words only. No real continuous guard or active credential exists. `natif::installer` still accepts only cold and dormant origins.

Missing software includes an admitted native authority, observation of actual pages, domain and route, family transport, completion evidence and linkage of that authority to the isolated PORTAL process, waits, notices, loans and revocation. `sched/process/ipc/thread_probe.rs` checks NET3/4 RAM retirement and `liaison_ethernet.rs::Avis` serves Q35 82574L. Neither establishes native OEM purge. Require a verifiable boot-specific origin and delegation on each platform. Equivalent technical evidence is acceptable. A final snapshot cannot reconstruct previous protection.

| Machine | Take and return without transmission | First exchange after those gates |
|---|---|---|
| Dynabook I219-V13, TGP | D1–D4. Protection from first exposure, exclusive PI/GCD child BAR and decoders, SMM/ME/Runtime/wake exclusion or mediation, targeted DXE retirement across EFI retries, preserved NVMe. D5. Stepping and D3 history, MAC/PHY idle and SWFLAG. | Assign and check actual rings, buffers, translations, route and causes. Verify link, peer and return bytes, retirement and NVMe continuity. |
| MSI E2400, ALX | M1–M4. Independent guard, bidirectional local and DMI/PEG paths including posted writes, aliases, GM107 exclusion, BAR ownership, targeted retirement and SATA continuity. M5. ALX idle and interrupt control. | Check pointer load, MSI delivery and purge with INTx masked, both traffic directions, retirement and SATA continuity. No INTx fallback. |

Previous guest network and storage results retain their original revisions. No new boot. Historical MSI 3/4 remains unexplained. Death after TX consumption before DD and old DMA or IRQ completing after sealing remain untested. A8 closed. v0.25.0 open. Mandate 3 has not started.
