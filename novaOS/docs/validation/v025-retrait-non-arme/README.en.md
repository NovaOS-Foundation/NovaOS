# v0.25.0 — Immediate supervised cycle without arming

11 December 2026 · [Français](README.md) · [Recipe](reproduire.md) · [Results and hashes](resultats.json)

**Mandate 2, function 2 remains partial.** The kernel can release a reservation published in the same call if continuous protection covered the entire cycle, the absence of earlier activity is established and all checks succeed. The host harness exercises this path with a laboratory provider. Production has no issuer of the required authority. The cycle cannot resume from a receipt returned by [standalone publication](../v025-publication-oem/README.en.md), a partial publication or a retained resource set.

## Ordering and responsibilities

Under NovaKernel `novaOS/kernel/src`, `sched/process/ipc/mod.rs::depot_prive::publier_oem` takes the private `Cycle::Immediat` mode. The kernel deposit checks a live child and its channel title. The slot stays occupied and the driver never holds the receipt. Exclusive borrows of authority and resources span publication and retirement. In `hardware/physical_dma/natif.rs`, only successful publication through the route check lets `Recu::publier` call `retirer_immediat` under the same UNITES lock. No new PORTAL right.

At twelve kernel-selected boundaries the sealed provider must verify explicit withdrawal permission, authenticated origin and continuity, control of the device and agents and the full history excluding arming, traffic and loans. Key, resource set, channel, target, destination, mappings and BAR range match publication. The kernel checks boot, title, incarnation, pages, tables and permissions. IRQ tracking must remain pristine and is never artificially opened. Zero counts alone are insufficient. Provider calls cannot wait for IPC, re-enter UNITES or invert lock ordering.

| Stage | Required observation before advancing | Test queue offset in bytes / WAIT |
|---|---|---|
| Publication | Context then route read back, authority checks, engines off | 48 / 1 then 80 / 2 |
| Entry and revocation | Validate history, revoke CPU delegations, mask, drain accesses and posted writes, purge delivery | 80 / 2 |
| IRQ withdrawal | `FileRetrait` removes the IRTE. `acquits::retirer_irq` checks IEC, sequence and readback. Purge again after IEC | 112 / 3 |
| DMA drain | `acquits::retirer_dma` invalidates context and IOTLB while the context is present. `FileBornee` rechecks authority and holder before removal | 160 / 4 |
| DMA withdrawal | Empty context, targeted invalidation and second readback | 208 / 5 |
| Sealing and accounting | Corroborate, exclude producers, confirm synchronization, verify the final receipt, account for loans and cross-check findings, tables and title | No further WAIT |

Offsets describe a previously empty queue and one RID. They impose no production quota. Native code issues the five command groups with WAIT. The RAM unit checks descriptor words, sequence, status address, context and route state before responding. Agents, authority, activity history, loan state, scheduler and interrupts are modeled. No PC MAC/PHY, BME or BAR operations.

The OEM marker, token, index, vector and frames remain reserved through the last decision. Closure or revocation observed during exposure forces retention. The final holder check switches the deposit to `Controle` under the short scheduler guard, ordering closure against release. No fallible delegated operation follows. The kernel returns pages and tables under UNITES, releases the set's reservations and removes the receipt. The base domain and its DID stay with the unit. Any uncertainty after exposure and before that decision blocks private cancellation even when the tables no longer refer to the set.

## Results

Per family and host ISA, **59 cycle cases and one epoch transition**. Darwin ARM64 and x86_64 under Rosetta yield the same accounting. The harness compiles the supplier's native module, adapts ten deposit target guards for host execution and adds a private test probe. Injections follow a controlled order. No concurrent race was exercised.

| Case | Count | Outcome |
|---|---:|---|
| Nominal immediate cycle | 1 | Single release of 263 TGP or 264 ALX frames, including five table pages |
| Missing publication WAIT | 2 | Retained at context or route stage |
| Missing provenance, guard, agent control or right, unknown history or earlier settled activity | 8 | Retained before IRQ withdrawal |
| TX debt, RX debt, IRQ incident, contradictory observations | 4 | Retained at the corresponding boundary |
| Veto and closure at each of twelve boundaries | 24 | Retained at the reached stage |
| One missing response at each of eleven provider calls | 11 | Retained |
| Missing WAIT, corrupted readback or closure at each of three withdrawal commands | 9 | Retained at the reached stage |
| Cancelled receipt presented at the next epoch | 1 separate | Stale receipt rejected, current cycle succeeds |

The 58 failures per family in the main series return zero frames. All 258 TGP or 259 ALX pages plus five table pages remain reserved. Checks cover repeated requests, legacy cancellation, reopening and closed teardown. The neighbour retains its SID 24, DID 3 context, route at index 5 and data. Standalone publication retains its refusals and terminal state after closure. Reader mutations are offline tests.

## Admission limits

The provider exists only in the harness. The kernel lacks authenticated protection from first exposure and a verified link between 16-byte and 32-byte identities. A8 still refuses before the first MAC access. Invocation on an admitted unit, MAC/PHY transport, real quiescence observations and acknowledgements, active notifications and loans, post-traffic withdrawal and end-to-end communication remain open.

[Platform requirements](../v025-garanties-admission/README.md) still apply. Dynabook requires exclusive BAR title, control over persistent agents, handoff preserving NVMe, MAC/PHY quiescence and SWFLAG. MSI requires bidirectional isolation including GM107, SATA preservation, ALX quiescence and MSI delivery and purge with INTx masked. Both require initial protection. MSI 3/4 is unexplained. Death between TX consumption and DD and an old DMA/IRQ completing after sealing remain untested. A8 closed, v0.25.0 open, mandate 3 not started.
