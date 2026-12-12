# v0.25.0 · Two completions in one OEM capture

[Français](README.md) · [FR/EN recipe](reproduire.md) · [Per-boot results](resultats.json)

**Q35 laboratory acceptance, 12 December 2026.** The private profile produced 14 single releases and 7 retained lots across 21 boots. For both families, all four orders gave NovaNet exactly the same frames and totals as separate captures. The first collection leaves the opposite direction outstanding. Combining causes saves one notification on the short dialogue and two on the longer run.

One ELF covers both families and all mixed stimuli. Each boot has a separate lease. Within each lease the driver and service share Ring 3 process 1, the client is process 4 and the third party is process 3. Logical port 71, incarnation and epoch 1. Processes, pages, PORTAL and RECEIVE calls and both rings execute in the guest. The peer, controller, link, custody and acknowledgements are modeled. One virtual CPU. No useful throughput measurement.

## From completion to release

1. The peer receives the TX bytes before offering a reply. The controller schedule can defer the TGP DD or ALX consumer movement until RX completes. No DD is erased. The offer allows posting an RX loan and leaves both balances unchanged.
2. In NovaKernel, `Flux::mesurer` and `verifier_causes` match each bit to the single outstanding submission for that direction. Absolute positions come from the protected journal. The Port checks the title, BAR, route, mask and closure and retains the raw observation before subsequent checks.
3. **TGP** performs one destructive ICR read at 0xc0. The two bits yield 0x81. The model supplies the residual observation. **ALX** reads ISR at 0x1600, checks that 0x18000 is stable, writes that exact W1C value and checks for residue. A visible change between reads cannot join the first capture. An identical reassertion can remain invisible.
4. The kernel checks both descriptors again, records one IRQ treatment and holds separate evidence per direction. TX uses TGP DD or the ALX TPD consumer. RX uses TGP DD/EOP or the ALX 8-byte RFD and 16-byte RRD. For a delivered 316-byte frame, the raw lengths are 316 and 320 respectively, including four FCS bytes on ALX.
5. The broker reuses one IPC delivery slot. It validates the title and root before sending. A single RECEIVE reports both bits. Duplicate delivery is rejected while the slot is occupied. The remaining evidence survives the first copy. New submissions require a free delivery slot. No IPC wait holds UNITES.
6. Each collection and settlement needs its own readback. The driver checks the return and the bytes before settling that direction. Delivery tracking ends after the last copy. Retirement reconciles both directions, closure, two purges and invalidations before the serialized decision. The final external test checks remain separate.

## Per-family outcomes

Every row applies to both families unless marked otherwise. The first letter designates the first completion, the second the first collection. Triples count submissions, collections and settlements.

| Case | Observation | Per-family decision |
|---|---|---|
| `tt`, `rt` | TX 1 collected before RX 2. After TX, (1,1,1) and (2,1,1) | 26 TX and 21 RX settled, 46 notifications, released |
| `tr`, `rr` | RX 2 collected before TX 1. After RX, (1,0,0) and (2,2,2) | Same outcome |
| `separe` | Separate captures for the same frames, 47 notifications | Released |
| `tour` | TX 256 / RX 257 at indices 255 / 0, then TX 257 / RX 258 at 0 / 1. RX finishes first, TX collected first. Old positions rejected | 257 TX and 258 RX settled, 513 notifications, one wake-up, released |
| `rx` | 1,514 bytes delivered without a TX submission | Released |
| `due` | Link lost during actual wait. TX (0,0,0), RX (1,0,0) | Wait purged, retained |
| `ferme` | Title closed after TX settlement before second collection. TX (1,1,1), RX (2,1,1) | Pending delivery purged, retained |
| `sans` | RX bit without another RX completion. TX (1,0,0), RX (1,1,1) | No TX credit, retained |
| `intercale` ALX | 0x8000 then 0x18000 before acknowledgement. Same debt as `sans` | No W1C for this word, retained |

Short dialogues deliver 2,698 TX bytes and 3,844 RX bytes. The wrap tests deliver 23,228 and 25,238 bytes. Service and client agree in each direction. In `ferme`, the journal has settled TX but the client gets cancellation and retains only the initial RX frame. The cancelled fragment counters do not measure actual fragment traffic. Retention keeps 258 TGP or 259 ALX pages, five tables, context, route and index. Readmission is rejected and the neighbor stays intact. Release frees those resources at sequence 5 after all required confirmations.

## PC admission and handoff

| Target | Remaining local connection | First missing external evidence | Decisive test subject to future authorization |
|---|---|---|---|
| Dynabook TGP/I219, NVMe | Bind the PI/GCD manager’s targeted handoff and child freeze to the closed domain and the same holder. Check the transfer interval and reject missing evidence. | DMA/IRQ custody from first exposure, including NVMe on the shared unit. Authenticated boot origin, end of Boot use, ME/SMM exclusion and BAR exclusivity. | Take and return without transmission, track SWFLAG through release. Verify MAC/PHY idle, routes, neutralization, invalidations and NVMe reads during the lease and after retirement. |
| MSI GE62 ALX/E2400, AHCI | Check aliases and DMI/PEG routes against the same ownership and transfer conditions. Preserve the GM107 veto and bind the neighbor observation to the separate SATA lease. | The same initial custody plus two-way DMI/PEG separation, special decodes and GM107 non-interference. A window snapshot alone is insufficient. | Once prerequisites hold, take with INTx masked, independently check the loaded image, perform targeted retirement and verify AHCI continuity and graphics isolation. |

**Next local step.** Trace the existing connection between `Observation::relever_mac`, `delegation::Gel`, the resource manager and the domain registry. Locate the first gap in provenance and test rejection of mixed boots, children, resources or lifetimes before effects. The route with an existing freeze [has already been exercised](../v025-prise-fermee/README.md). Initial custody and an authenticated 16/32-byte binding still lack a producer. No action by Thierry is needed for software review. Physical qualification requires those pieces of evidence and separate authorization.

Real completion attribution, IRQ synchronization, drainage and neighbor preservation remain open. The [historical MSI 3/4](../v025-tardif/README.md) and late-operation limitations retain their earlier findings. See [admission](../v025-garanties-admission/README.md), [four blocks](../v025-quatre-blocs/README.md), [OEM observer](../v025-observateur-oem/README.md) and [independent neighbor](../v025-voisin-autonome/README.md). A8 closed, v0.25.0 open, physical mandate 3 unstarted.
