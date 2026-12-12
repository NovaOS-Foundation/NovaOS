# v0.25.0 · Observing OEM progress and release

12 December 2026 · [Français](README.md) · [Recipe and revisions](reproduire.md) · [Machine-readable results](resultats.json)

**Q35 acceptance, private `ethernet-oem-observe-ram` profile.** The same kernel and actor ran ten boots for each of the TGP and ALX models. Five leases released their resources exactly once and five retained them per family. A Ring 3 client received 1,514 bytes with no TX throughout its lease and the TX journal stayed pristine until release. The earlier profile still requires progress in both directions.

## How the decision works

The build selects the variant before admission. Only the client receives workload parameters in words 14 and 15. The internal peer schedules arrivals and responses. The harness injects advertisements, loss and faults. The external reader checks the intended traffic to reject incomplete runs. Completion and release require no future traffic count.

1. One `RecuPrive`, `Depot`, persistent owner and acquired Port connect the holder to the pages. Each boot uses PID 1 for the driver and service, 4 for the client and 3 for the third party. Logical port 71, incarnation and epoch 1. Repeated identifiers belong to separate boots. Ring 3 address spaces, PORTAL, RECEIVE and both IPC channels run in the guest. Core borrows stay inside the guard. IPC waits occur outside UNITES.
2. In NovaKernel, `CaseLue::fin` and `Flux::mesurer` in `novaOS/kernel/src/hardware/physical_dma/natif.rs` inspect the protected submission, its pages and two samples around the read. [Regie::carte](../../../tests/vtd_natif/invite_oem.rs) exposes the target, causes and ALX TX consumer only. The journal and limit of one outstanding operation per direction determine the absolute rank. The family geometry has 256 slots. A wrapped index alone cannot count laps.
3. Submission, notification, collection and settlement remain separate. RX counters in `obs-rx` are `1/0/0` at submission and notification, `1/1/0` after collection and `1/1/1` after settlement. The slot and payload are read again. Duplicate settlement fails. Unknown or combined causes cannot grant credit.
4. [Controle](../../../tests/vtd_natif/fin_activite.rs) tracks submissions, controller completions, captures, rereads and settlements as events occur. It checks them against the journal, cursors, mask, notifications and IRQ tracking. Copies retained for diagnostics cannot authorize release. `soldes_attendus` is compiled out of this variant. The software separates observations from decisions within a shared RAM model.
5. The RX-only case requires uninterrupted attribution to the same target, channel and epoch, the controller's no-submission history, initial TX slots, unchanged cursors and a pristine TX journal, credits, captures, causes and notifications. Ring programming precedes traffic. A first TX permanently excludes that path even after settlement and wraparound. At least one RX must have settled. Idle and TX-only leases still fail. The two process reports provide independent evidence of delivery.
6. `terminer` keeps its checks for revocation, masking, stopping, local idle, drainage, both purges around IRQ invalidation, DMA synchronization, source closure, loans, sealing and Port return. The registry's `FileRetrait` handles model commands and WAITs. Checks precede the serialized release decision. A repeated PORTAL 8 request after success must return `REVOKED` for the driver to exit normally. Quarantine is terminal.

## Twenty boots of the corrected candidate

Each row ran on **both families**, at 384 MiB. The model negotiated 1,000 Mbit/s full duplex except `obs-due` at 100 Mbit/s. TX and RX count settlements. The outstanding loan is shown separately.

| Case | TX / RX | Service bytes TX / RX | TGP and ALX outcome |
|---|---:|---:|---|
| `obs-rx` | 0 / 1 | 0 / 1,514 | Released after delivery in 16 IPC fragments |
| `obs-court` | 26 / 21 | 2,698 / 3,844 | Released, NovaNet dialogue including intentionally missing responses |
| `obs-mini` | 31 / 27 | 3,155 / 4,398 | Released, varying lengths |
| `obs-asym` | 257 / 258 | 23,228 / 25,238 | Released after one lap |
| `obs-long` | 513 / 514 | 45,948 / 47,958 | Released after two laps |
| `obs-due` | 0 / 0 | 0 / 0 | Link loss, blocked RECEIVE cancelled, one outstanding RX loan |
| `obs-absent` | 0 / 1 | 0 / 1,514 | Retained, missing TX history |
| `obs-discordant` | 0 / 1 | 0 / 1,514 | Retained, inconsistent TX position |
| `obs-etranger` | 0 / 1 | 0 / 1,514 | Retained, wrong incarnation |
| `obs-curseur` | 26 / 21 | 2,698 / 3,844 | Retained, inconsistent RX position despite full settlement |

Summing ten separate journals per family gives 853/853/853 TX and 846/845/845 RX submissions, completions and settlements. RX precedes TX. In the long run RX ranks 22–24 arrive at TX 26 and 26–28 at TX 27. Each direction uses indices 254/255/0 at ranks 255/256/257 and 511/512/513. The service and client report 707 TX and 729 RX IPC fragments. The driver receives 1,027 notifications, with one observed wake-up. The reader matches rank, descriptor and payload. FNV summaries are additional checks. No application throughput measurement.

Each successful lease completed both IRQ purges and reached queue sequence 5, with zero pages and tables held and no residual route, context or index. Retention kept 258 TGP pages or 259 ALX pages, five tables, index 6, vector 86, context and route at sequence 2. Readmission failed. The neighbour remained intact in all twenty cases. The four faults on settled leases preceded withdrawal. The debt case cancelled one wait with zero notifications delivered. The harness imposed these orderings.

## Evidence and hardware limitations

| Observation | TGP model → Dynabook | ALX model → MSI | Missing evidence |
|---|---|---|---|
| Ownership and link | SWFLAG, STATUS and copper resolution | Masked INTx, resolution and distinct loaded image | Valid BAR authority, continuous custody, authenticated identity and exclusion of other agents on each platform |
| TX | 16-byte descriptor with DD and reread payload | TPD and exact movement of RAM consumer | Attributed engine progress, write ordering and protection against stale completions |
| RX | DD/EOP, length excludes FCS | 8-byte RFD, 16-byte RRD, index and length including 4 FCS bytes | Actual DMA visibility and FCS semantics. Raw lengths 1,514 and 1,518 for 1,514 delivered bytes |
| Interrupts | Modelled ICR capture, bits 1 and 0x80 | Causes 0x8000 and 0x10000, checked W1C | Route, masking and quiescence. Identical invisible reassertions remain indistinguishable |
| Idle and release | Rings and MDIC, intended NVMe neighbour | MAC and MDIO, intended AHCI neighbour, GM107 veto | Independent submission history, pointer neutralization, drainage and invalidation on the actual domain. Hybrid tests use separate leases |

## Incidents and scope

- First candidate `8524d9ad` with NovaDrivers `fe33e196` ran twelve complete cases before `obs-absent-tgp` stalled after the intended veto. On `REFUSED` the driver skipped the report handshake and the client still awaited word 29. The success-only rendezvous dates to `284fee38`. The first reproduced failure in this variant is on the first candidate. `3ccb5f0c` waits for comparison after this veto and propagates the same error 12. All twenty cases ran again. The incomplete original still fails validation.
- The initial aggregate reader expected 1,000 Mbit/s even for `obs-due`. Mode 25 calls for 100 Mbit/s. The original failure is stored under `refus-bilan`. [Tests](test_verifier.py) check the exact mode and units on both sides. A corrected interim report also distinguishes DD from the 82574L active milestone. [Measurement details](reproduire.md#82574l).
- The recipe separates earlier RX, NET4 and 82574L controls. The historical MSI 3/4 discrepancy remains unresolved. No PC admission, physical test or new hardware guarantee. A8 closed, v0.25.0 open, physical mandate 3 unstarted.

**Next local development.** Check two completions in opposite directions visible before one capture. A combined cause currently fails safely. Retain separate rereads, ranks and settlements without inferring provenance from a reasserted bit. Extending this behaviour requires a separate decision.
