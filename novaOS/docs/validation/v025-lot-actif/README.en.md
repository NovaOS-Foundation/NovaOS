# NET4 · One driver lot through retirement after activity

11 December 2026 · [FR](README.md) · [Recipe](reproduire.md) · [Results](resultats.json) · [ELF segments](segments.json)

**The guest criterion passed only for `ethernet-net4-ram`.** One kernel deposit follows the same resources through reservation, programming, model activation, transfers, purge and final disposition. Native OEM reservation and retirement after traffic on either PC remain outside this result.

## Inputs and implementation

| Input | Measured revision |
|---|---|
| NovaOS | `c3adc7ca2f104fa8e3f8c357883d04838ca05a6e` from `f418f6fd53e4b42d0ada1b73b062abc07b47662e` |
| NovaKernel | `0614080cacdba128928cdac3e0678b4a7b15fc59` from `94768b06a992f1ad3d3f16d9659a90aa1d41c20b` |
| NovaDrivers | `e166f119f2294446e3767ccb8ce14d7d8847be97` |
| NovaNet | `2ec802c3eac30bafda509eaa32a383b2714567de` |

Only the provider file `novaOS/kernel/src/sched/process/ipc/thread_probe.rs` and the NovaKernel pin out of nine changed. The evidence revision adds readers and documentation. The assembled registry check covered 903 paths, 257 functions, 17 domains, 48 selectors and 12 FR/EN pairs.

The previous active path could run without a deposit. The NET4 supervisor now uses `Suivi::reserver_lot` to install a mandatory `Depot<Lot>` including for rejected attempts. Kernel process identity, generation, channel key, control frame alias, family and the live page vector allocation identify the lot. The check never dereferences the recorded address. Reuse after release is allowed. The bank verifies the individual pages and translations. Stack, pilot and peer have separate address spaces.

- `Lot::publier` gates programming after bank validation. RAM mappings already exist. The programmer checks ten writes and either 20 TGP reads or 18 ALX reads plus a separate loaded image. `Lot::programme` checks routes. This is a model transition without VT-d publication.
- After copying the PORTAL response, `actif::armer` checks the current title, lot, phase, pages, routes and absence of pending notifications. It consumes the supervisor’s private authorization once. The driver supplies no authority. No borrow or lock spans RECEIVE.
- `verifier_actif` binds operations and notifications to the current holder, including peer operations. The first TX settlement leaves an RX loan outstanding. RX has its own completion and cause. The ALX model keeps INTx masked.
- `Suivi::sceller` reconciles exits, purge, bank, journal, debts and fragments. `terminer_lot` requires matching identity, a closed lot, a known exit and a consumed authorization. A second retrieval fails. Uncertain lots stay reserved. The inhibited path independently checks that no exposure occurred.

## Results per architecture

Two pre-pause TCG boots, Q35 x86_64 Ring 3 then ArmVirt/GICv2 AArch64 EL0, 384 MiB each, one CPU, `-nic none`. Processes, allocations, copies, IPC, wakeups and exits actually ran. Registers, causes, translations, activation authority and the network peer are software models. The supervisor orders fault injections under the lock.

| Observation | Q35 | ArmVirt |
|---|---:|---:|
| Inhibited / active / refused lots | 8 / 10 / 27 | 8 / 10 / 27 |
| TX submitted / settled / due | 4,104 / 4,100 / 4 | 4,104 / 4,100 / 4 |
| RX lent / settled / due | 4,044 / 4,040 / 4 | 4,044 / 4,040 / 4 |
| Completions collected / duplicates checked / purges | 8,140 / 12 / 37 | 8,140 / 12 / 37 |
| Active frames returned / retained | 1,557 / 1,038 | 1,557 / 1,038 |
| Private frames returned / rejected frames retained | 2,076 / 7,007 | 2,076 / 7,007 |

Each count includes a control frame alongside 258 TGP or 259 ALX pages. The 8,045 retained frames remain reserved until guest shutdown. Only the four interrupted active lots have debts.

| Generations | Scenario and outcome |
|---|---|
| 2–9 | Inhibited, no register writes. Requested close, exit, death or revocation. Verified private return. |
| 10–11 | TGP then ALX. 128 bytes copied, one activation, second refused, 410 TX and 404 RX settled per lot, close and release. |
| 12–13 | Link loss with one outstanding TX and RX, blocked driver terminated by the kernel with code 125. Late calls refused and resources retained. |
| 14–15 and 18–19 | Fresh generations on distinct frames, stale requests rejected, communications restored and frames released. No reuse of retained pages. |
| 16–17 | Injected RX translation loss, queued duplicate and actual node closure before forced termination. Revocation retained as the first reason. One TX and one RX outstanding per lot. Combined faults. |
| 20–46 | 27 conservative refusals, including loss of guard, invalid plan, readback mismatch, missing ALX load and residual cause. Four retained neighbors intact. Full reserve refused. |
| 30–31 within the above | 128 bytes copied, successful return interrupted. Revocation before consumption leaves a programmed lot with no activation or traffic. `reponse_possible=false` describes the refused return. The earlier pre-copy loss case was not repeated here. |

Existing readers reconcile Ethernet, IPv4/IPv6, DHCPv4/v6, DNS, UDP and TCP across all three processes including wrap points 255/256/257. Per architecture they rejected 793 NET4, 30 isolation, 54 page and 20 notification alterations. The [deposit reader](bilan.py) cross-checks the ordering and rejected 24 additional in-memory mutations. These are offline checks. The recorded timings provide no hardware throughput qualification.

## Acceptance boundaries

The [recipe](reproduire.md) covers loaded products, comparison and incidents. We targeted ownership and protocol transitions. Page geometry, address conversions and quotas were unchanged. No 4, 16, 32, 64 or 128 GiB replay, general memory pressure or SMP concurrency claim. No new Darwin/Rosetta hardware suites. The modified feature is guest-only. Admission logic, the 82574L consumer, common IRQ handler and storage were unchanged. Earlier results retain their original scope. The identical [routing evidence](../v025-trajets/trajets.json) preserves 40 Dynabook refusals, 30 MSI refusals and the GM107 veto. Death after TX consumption before DD, DMA or IRQ completion after sealing, and MSI 3/4 remain unresolved.

| Remaining function | Dependency and required evidence |
|---|---|
| Persistent OEM custody | Decide how the kernel holds exclusive authority outside `UNITES` across calls. Serialize revalidation at exposure, submission and closure, never wait on IPC under that lock. Preserve resources on loss of owner. |
| Admission and activation rights | Actual initial and continuous guard producer, authenticated 16/32-byte identity binding, BAR titles, agent control, UEFI handoff and neighbor DMA/IRQ protection. RAM authorization proves none of these. |
| Per-family transport and observations | Connect the port to admitted hardware. Establish TGP MAC/PHY idle and SWFLAG, ALX INTx masking, MSI and loaded image, Dynabook NVMe continuity and MSI SATA continuity with GM107 isolation. |
| OEM retirement after activity | Bind real loans and notification state, end of effects, IRQ/DMA drain and acknowledgements to the persistent lot. `RecuPrive`, `Publication`, `FinProgrammee`, `UNITES` and `port_oem::terminer` stay outside NET4. Earlier no-traffic host cases remain separate. |
| Physical qualification | Separate approval after prerequisites are met on each PC. No hardware action or physical image preparation. |

A8 closed. v0.25.0 open. Mandate 3 not started.
