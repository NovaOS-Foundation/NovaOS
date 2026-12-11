# v0.25.0 — Ring programming for the published allocation

11 December 2026 · [Français](README.md) · [Replay](reproduire.md) · [Results and hashes](resultats.json)

**Function 3 of mandate 2, partial.** On both host architectures the actual NovaDrivers port submits its plan to the production kernel deposit transition. This path initializes the ten words of the newly published allocation in RAM. All resources remain reserved even on success. The [immediate cycle](../v025-retrait-non-arme/README.en.md) is a separate branch. No reattachment to an earlier publication is allowed.

## Decision path

1. NovaDrivers `port.rs::soumettre_anneaux` supplies the plan from `registres.rs::bases`. The harness checks the ten ordered triplets against an independent expectation and compares the pages with the driver's map. The response is synchronous in the host harness. The port's local active state grants no MAC access.
2. In NovaKernel, `sched/process/ipc/mod.rs::depot_prive::publier_oem` checks the process and channel title. The supervisor selects `Cycle::anneaux` before publication. Its specialized constructor requires the sealed `ProgrammationAnneaux<K>: Publication<K>`. Only the test harness implements this authority. Exclusive borrows span the entire branch. The kernel retains the receipt.
3. In `hardware/physical_dma/natif.rs`, `Recu::publier` publishes and confirms the context and route. `programmer_lot` checks origin, boot, holder, incarnation, epoch, aliases, DID, route and translations. The published view borrows the receipt mappings. The locked registry and tables remain authoritative. `bases_publiees` checks roles and both 128-page ranges for 256 buffers of 2 KiB per direction. The addresses come from the verified leaves.
4. The kernel compares the entire plan against `suivi_irq::files::anneaux::prescription` before taking the port. The provider must independently establish takeover rights, continuous control of agents, plan provenance, prior drainage, initialized pages and the separate right to initialize rings. The port also checks that BME is off, engines are idle and INTx stays masked. TGP takeover still owns SWFLAG. The active UC/NX pages are verified separately. The passive allowlist is unchanged.
5. The existing `anneaux::programmer` performs stores and readbacks. The channel uses pinned bases. The kernel checks the holder on both sides of provider checks. The transition under UNITES cannot allocate or wait for IPC. Continuous protection between observations is a separate obligation. A final observation cannot establish it.
6. This branch excludes immediate withdrawal before takeover. Success leaves the deposit in Publie with its domain retained in quarantine. Any uncertainty after exposure retains the receipt and precludes private cancellation. No traffic, engine activation or withdrawal after activity. Initial zero TGP tails confer no later producer rights.

## Per host architecture

| Profile | Successful stores and readbacks | Cases | Retained in every case |
|---|---|---:|---|
| TGP I219 | 10 32-bit words, 20 reads, BAR +0x2000 and +0x3000, SWFLAG checked | 94 | 258 pages + 5 tables |
| ALX E2400 | 9 words, 18 reads, then pulse at 0x1534 and a separate nine-word image on page +0x1000 | 96 | 259 pages + 5 tables |

Each ISA runs two successes and 188 refusals with zero releases. Both publication WAITs complete. No withdrawal WAIT is inferred. Tests check the neighbouring SID 24, DID 3, route 5 and data, repeated attempts, private cancellation and refusal of the immediate cycle. The 118 immediate cycles and two epoch changes run separately per ISA.

- A foreign target or epoch, incorrect last ring base, altered last word, width, final page or permission mismatch, missing takeover title or active page, agent, initial state, BME or engine faults yield zero ring stores.
- After the first store, reversing the last represented RX leaf permission prevents even the first readback. Closure during page validation or loss of SWFLAG or INTx masking prevents the second store. A bad readback stops after five stores. A later change to an earlier word is detected on the second pass.
- Missing ALX observation source causes zero stores. Losing the source just before the pulse allows exactly nine. A missing or divergent snapshot after the pulse retains the allocation after ten. The model captures the nine registers separately from the command echo.
- The harness orders vetoes and holder closure at every access boundary, plan, takeover, ownership and two final checkpoints. No true concurrent race was run. The reader checks exact scenario counts and rejects five offline mutations per ISA.

## Remaining decisions

The harness adapts ten compilation conditions of the kernel deposit to the host and adds a private probe. The remapping unit, register transport, titles and observations are represented. Aligned RAM exercises real port takeover checks. No guest process, live PORTAL service, physical hardware or hardware IRQ was used in this measurement.

1. Supply continuous guard provenance and the authenticated 16/32-byte identity link for the actual boot.
2. Reservation, publication and immediate withdrawal have host evidence. Withdrawal of a programmed allocation remains open.
3. The plan reaches the deposit and programmer. A legitimate provider, physical MAC/PHY transport and guarded activation are missing.
4. ALX loading, idle, DMA drainage and IRQ synchronization require applicable hardware observations.
5. Earlier process and deposit evidence remains separate. Active loans, notifications, revocation and transfer from the isolated driver to a real OEM allocation remain open.
6. Takeover and release without transmission, then physical exchange, require [platform guarantees](../v025-garanties-admission/README.en.md) and separate authorization.

Dynabook still requires BAR exclusivity, control of agents, NVMe-preserving handoff and SWFLAG. MSI still requires bidirectional isolation, the GM107 veto, SATA preservation and MSI purge with INTx masked. The historical MSI 3/4 cause remains unknown. Death between TX consumption and DD and an earlier DMA/IRQ completing after sealing were not exercised. A8 closed, v0.25.0 open, mandate 3 not started.
