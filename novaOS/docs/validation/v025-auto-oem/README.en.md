# v0.25.0 · Automatic copper link selection on OEM RAM

**12 December 2026. TGP/I219 and ALX/E2400 each exchanged frames at modelled link settings of 10, 100 and 1,000 Mbit/s full duplex in Q35.** A change of mode, even with no observed link loss, requires the first lot to be released before a second one can be assigned. There is no authority to reconfigure a live OEM lease. Payload throughput was not measured.

[Français](README.md) · [Recipe and revisions](reproduire.md) · [Offline verification](verifier.py) · [Results and hashes](resultats.json)

## Results by family and lease

All 24 automatic boots used the same kernel and actor pair on Q35 TCG x86_64 with 384 MiB, one CPU and no QEMU NIC. Each row represents two boots, one per family. The speed columns give the actual model setting at activation in Mbit/s. Prefix each name with `auto-` and append the family suffix.

| Case | Partner words 5 / 10 | TGP | ALX | Leases |
|---|---|---:|---:|---|
| `dix` | 0x4041 / 0 | 10 | 10 | A |
| `cent` | 0x4141 / 0 | 100 | 100 | A |
| `mille` | 0x4141 / 0x3800 | 1 000 | 1 000 | A |
| `descente` | 0x4141 / 0x3800 → 0 | 1 000 → 100 | 1 000 → 100 | A → B |
| `remontee` | 0x4141 / 0 → 0x3800 | 100 → 1 000 | 100 → 1 000 | A → B |
| `changement` | 0x4141 / 0x3800 → 0 | 1 000 → 100 | 1 000 → 100 | A → B |
| `breve` | 0x4041 / 0 | 10 | 10 | A |
| `due` | 0x4141 / 0 | 100 | 100 | A* |
| `vide` | 0x4001 / 0 | — | — | A! |
| `perime` | 0x4141 / 0 | — | — | A! |
| `relecture` | 0x4141 / 0 | — | — | A! |
| `resolution` | 0x4141 / 0x3800 | — | — | A! |

- A denotes PID 1, channel `4611686018427387905`, incarnation and domain epoch 1. B denotes PID 4, channel `4611686018427387907`, incarnation and epoch 2. These identifiers are local to each boot. A → B keeps RAM unit `0x13f41000`, family, DID 1 and index 6. The first page moves from `0x13eaa000` to `0x13eab000`. The queue keeps its head and invalidations progress from 5 to 10. The old capability and event are rejected. The new receiver starts empty. No transitions are inferred across separate boots.
- Unmarked A or B means one release with no residual pages, tables or route. A* retains an RX loan. A! retains an exposed lot before activation. In each retention, the kernel accounts for 258 TGP pages or 259 ALX pages, five tables, context and route. Readmission is rejected. The RAM neighbour is intact.
- Per family there are 15 leases, ten releases, four refusals before activation and one retention after activity. Each family submitted and settled 21 TX frames, offered 21 RX loans and settled 20. Both families together received 82 IPC events with 20 controlled wake-ups. Events alone released no loans.

## Execution path

The `ethernet-oem-auto-ram` supervisor selects [the partner inputs](../../../tests/vtd_natif/lien_oem.rs) before creating the Child. The supervisor rejects fixed-profile names, unknown cases and unsupported successions before creating the holder. The three steady speeds use the same dialogue number. The partner provides simulated advertisements and a simulated resolution. Existing copper selection computes the mode and compares it with that resolution. The recipe identifies the independent Ethernet speed decision.

1. NovaKernel checks the Child, SEND capability and generation. The NovaDrivers Ring 3 process opens the Port. PORTAL operation 5 programs and reads back the rings of this same lot. The kernel retains thirteen words and the source epoch. The driver receives the 128-byte copy. The synthetic identities `1234a5bc` and `3456789b` grant no PC authority.
2. In `phy.rs`, `Instantane::automatique` requires a positive first BMSR, constant local words `01e1/0200`, the copper medium of this profile and the permitted fields. `interpreter` and `accord_cuivre` compare the common mode with TGP STATUS (03, 43, 83) or ALX word 17 (2800, 6800, a800), in hex. Identity readback and the last BMSR are mandatory. A higher-priority half-duplex result cannot silently become a slower full-duplex mode. General library support for 10/100 half duplex remains unchanged. This variant has no modes above 1 Gbit/s.
3. `Port::sonder_automatique` and the broker each compute the agreement. Operation 6 compares the proposal, duplex and epoch with the broker's original after resampling. `registres::preparation_mac` writes and reads back without enabling traffic. TGP retains SWFLAG, masked IMS and disabled RX/TX. The three settings all use `5008=8000`, `100=04000000`, `400=400f8`. ALX retains separate loaded-image validation, queues, DMA and engines off, INTx masked. At `1480`, mask `0630fcef`, values are `101ce0` for 10/100 and `201ce0` for 1,000. MAC configuration alone cannot distinguish 10 from 100.
4. After copying the reply, the broker serializes validation of authority, holder, closure, lot, thirteen words, epoch and MAC before single consumption. A second proposal fails. No IPC wait under UNITES. The [independent reader](../../../tests/vtd_natif/lire_auto_oem.py) recomputes priorities in Python and matches the original words, the received PORTAL proposal, accesses and observations. It has neither a physical capture nor a separate raw dump of user memory.
5. The same Port uses the lease pages. The RAM peer checks NovaNet IPv4/ICMP requests and the Ring 3 recipient checks replies. Rank 1 uses 47 TX bytes and 13 zero pad bytes, RX 60. Rank 2 uses 157 bytes each way with no rounding. Checks cover bounds, guard bytes, hashes, descriptors, ranks, notifications and balances. TX settles before RX at rank 1 and RX before TX at rank 2. At most one outstanding item per direction. The third submission for the link-change test proposes a valid descriptor without creating artificial local debt. The driver checks local retirement before the broker verifies release and rejects a second one.

## Recovery limits and refusals

`descente` and `remontee` record BMSR `0/0/0` followed by `0/24/24`. The source epoch reaches 3. In `changement`, BMSR remains `24/24/24` and the changed mode alone closes the lease at epoch 2. No case reconfigures lease A in place. `breve` captures the latched loss on the first read even though subsequent readings are positive. A transient leaving no observable evidence cannot be distinguished. The bench orders these stimuli.

`due` injects loss when the supervisor checks blocked RECEIVE. TX has settled, RX remains due, the wait is cancelled, notifications are purged and the lot is retained. `vide` has no intersection. `resolution` reports 100 despite a common mode of 1,000. The driver rejects both and signals no agreement. The broker refuses from its own observation. `perime` submits a stale epoch. `relecture` corrupts the first MAC write. None can activate traffic.

## Reception and scope

- 24 automatic and 36 fixed full-duplex gigabit boots. The fixed reference produced 38 leases, eight releases and thirty expected retentions, including the coherent 100 Mbit/s refusal on both families. The automatic profile requires explicit selection. The reader rejected 5,280 changes to chronology and 10,532 field mutations on the measured automatic logs. Four previous archives supplied 78 baseline reader verdicts.
- Fixed NET4 and NET4SVC1 each booted on Q35 Ring 3 and ArmVirt/GICv2 EL0 with one CPU and 384 MiB. Each run recorded 8,140 collections, ten wake-ups and 37 purges. The two logical service ports retain in-place renegotiation including 100,000 → 2,500 → 100,000 Mbit/s and all seven modes. The client reads 100,000,000,000 bit/s via the private exchange. No faster-than-gigabit mode is attributed to the OEM devices.
- Per host architecture, Darwin ARM64 and Rosetta x86_64, 7 automatic OEM tests, 3 fixed OEM, 4 fixed NET4, 6 multirate, 10 renegotiation and two sets of 3 service tests. The extracted dialogue sets the consumed state directly, with six checked transitions and the fixed profile's 100 Mbit/s rejection. The guest runs the full path. 67 ordinary common tests followed by the two private evidence tests per ISA. 9 + 5 ABI checks, 48 selectors, six incompatible build combinations rejected and three ancestry tests passed.
- Two hybrid Q35 boots. Each uses the current kernel and its pinned historical actor. The kernel submitted three autonomous 512-byte reads, the last after the retirement boundary. Emulated NVMe and AHCI, QMP veto, no additional writes or FLUSH, confirmed release in both cases. RAM network and storage leases are distinct. The VirtIO-blk boot disk or canary in other tests qualifies neither controller.
- Five Q35 witnesses with emulated 82574L, `multi-msi`, `multi-msix`, `multi-reprise`, `multi-neuf` and `retard`. The latter exercised a pending wait purge with outstanding debt. Those results are separate from modelled TGP and ALX events.

## Defect, regressions and incidents

The first automatic variant of `Port::preter_rx` checked lease and port state, then reserved a slot while the link was still down. The permanent test `aucune_dette_avant_accord_ni_reouverture_apres_perte` reproduced the unintended rank 1, index 0 loan on both host ISAs. The earlier guard dates back to NovaDrivers `87ea0d44b6990e91a08cc255df1fe99f1bb81084`. This reproduction covers the automatic variant under development. In this variant `accord_ram` now requires the same active agreement for TX and RX before creating debt. Logs before and after the fix are in `pilote/avant` and `pilote/valide`.

Development checks found a stray brace, a missing dependency in the extracted dialogue, a duplicate mutation leaving the input unchanged and a quoting error. All were corrected before reception. The first call to `test_implantation_retrait.py` lacked the four ELF arguments and stopped before running tests. The corrected recipe checks two layouts followed by ten Q35 reader cases. The new actor differed from the digest required by the hybrid bench. This was detected before any hybrid boot. Both witnesses used the pinned historical actor.

The auxiliary `rust-objcopy` debug stripping stage reported SIGABRT because `@rpath/libLLVM.dylib` was missing. Raw builds succeeded. A separate explicit `llvm-objcopy` pass produced the required loadable derivatives, tracked separately. No binary difference is attributed to the warning or to LLVM.

## Executables and replay coverage

Of 24 comparisons with the [NET4SVC1 receipt](../v025-renegociation/README.en.md), only `82574-candidat.elf` was identical. The containing Q35 kernel changed. [The data](resultats.json) distinguishes kernels, actors, loadables and witnesses. Build inputs and paths were fixed within this run. Qualification of differences from the previous batch is limited to the scenarios actually run.

| Products | Differences and coverage |
|---|---|
| Automatic and fixed OEM | Code and data changed. Previous fixed entry `0xffffffff800bea00`, automatic `0xffffffff800d5c10`, current fixed `0xffffffff800bead0`. Embedded ranges cannot be compared at equal bounds. Both pairs ran. |
| NET4SVC1 and fixed NET4 | Read-only data differs, including 55 and 34 bytes respectively in the actors for each ISA. Outside embedded ELFs, the kernels still differ by 398 and 399 bytes for the service and 390 and 391 for fixed NET4, in Arm and Q35 order. All four paths ran. |
| Arm, x86, Q35, live-admission-a8, photo-decodeurs and their derivatives | Unchanged entries and executable segments. Loaded differences lie inside embedded ELFs, respectively 8 of 29, 16 of 30, 16 of 34, 17 of 32 and 17 of 32. Q35 ran with the 82574L. Build and analysis only for the other products. |
| `modele.elf` | Code and data changed. Build and comparison only. |

The 71 boots at 384 MiB cover exchanges, lease replacement and affected regressions. Ring geometry, outstanding loan limits and memory sizing are unchanged. No rerun at 4, 16, 32, 64 or 128 GiB, no 257- or 513-frame series, full boot menu, UTM or physical tests. Evidence for [closed takeover](../v025-prise-fermee/README.en.md), [initial link](../v025-lien-oem/README.en.md) and [loss in operation](../v025-perte-active/README.en.md) retains its original revisions.

The guest ran real processes, capabilities, PORTAL and RECEIVE using guest pages. Copper, controller, custody, OEM routes and acknowledgements were modelled. Authenticated boot authority, agent control and drainage remain unproven for both PCs. MSI 3/4, death between TX consumption and DD, older DMA or IRQ operations after sealing, and indistinguishable reassertion of the same cause bit remain open. The 40 Dynabook and 30 MSI refusals, GM107 veto and `33bfa7c6` freeze remain in force. A8 is closed, v0.25.0 remains open and physical mandate 3 has not started.

## Bench closure

- 69 Q35 and two ArmVirt/GICv2 boots in sequence under lock. Original digests unchanged. PK, KEK, db and dbx checked before and after each boot, inactive copies removed and bench released. The campaign and all three agents share one time window. Approximately 43 of 180 minutes at writing, including about 13, 15 and 13 overlapping minutes for driver, broker and evidence work.
- Private archive `OS-archives/v025-auto-oem-1212`. 868 files verified before cleanup. SHA-256 of `MANIFESTE-AVANT` is `eb21f91694b9fe5d29cd3aa617134fea18682e58dc7f6fc546b9e25812d5249c`. Retain exact products, readers and counterexamples for receipt until a verified replacement is available. The 85 temporary image files were excluded. Checks covered 337 QCOW files, 933 links and 272,482 nearby configurations or recipes up to 1 MiB. No dependent consumer identified. Removed 3.99 GiB of private outputs.
- Free space went from 282.52 to 277.23 GiB after cleanup. Recorded minimum 273.37 GiB against a 30 GiB reserve. OS-build held 4.38 GiB before and after. Local archives rose from 134.22 to 134.41 GiB. This local total already exceeds the initial 100 GiB external archive target. History remains preserved pending dependency review and verified restoration. External storage usage was not measured. Volume-wide free space includes other activity.
- One Ethernet effort. In NovaOS, NovaKernel, NovaDrivers and NovaNet order, local branches went from 9/5/5/3 to 11/6/6/3 and worktrees from 8/4/4/2 to 10/5/5/2. The four clean agent worktrees occupy about 1.49 GiB. Original and integrated commits have distinct ancestry. The worktrees remain in place alongside earlier ones pending publication and recovery checks. Local tracking refs 1/1/1/0, GitHub not queried. Historical OS preserved with 67 local branches, 47 tracking refs and 11 worktrees. No publication or merge.
