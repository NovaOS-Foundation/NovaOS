# Ethernet teardown and late interrupts · v0.25.0

12 December 2026 · [Français](README.md) · [Recipe and revisions](reproduire.md) · [Measurements and SHA-256](resultats.json)

**Partial laboratory acceptance.** Thirty x86_64 Q35 boots at 384 MiB yielded 29 distinct final scenarios with the expected outcomes. The first `tx-avant-tgp` run is preserved separately because its offline reader failed. Driver exit with outstanding TX granted no credit. Every host test of a late operation kept the allocation. The historical count of three guest IRQs for four remaps remains unexplained.

| Question | Result on this candidate | Limit and next decisive evidence |
|---|---|---|
| 82574L MSI attribution | Both MSI and both MSI-X cycles were correlated within the observed QEMU intervals. | Keep `2dec6d85` cycle 1 open. Only contemporary evidence tying later counts to that lease could clarify the original case. Capture reminders, APIC deliveries and counter boundaries if it recurs. |
| Exit after TX consumption and before completion | Exercised on TGP and ALX in fixed OEM RAM. All three controls per family also retained the debt. | The emulated 82574L would require a controlled pause after consumption and before completion writeback. Available local observations do not expose one. |
| Earlier operation completed after sealing | Unknown drain stops before sealing. Two kinds of provider contradiction were injected after sealing on retained host allocations. | A reliable source of DMA drain and IRQ purge evidence is required for the target. A silent read could remain invisible if a provider consistently conceals it. |

No physical release is qualified. Version 0.25.0 remains open, A8 closed, physical mandate 3 unstarted.

## 1. Emulated 82574L

`attribuer_msi.py` associates serial, QEMU and peer-capture prefixes with the remapping table and kernel tracking word. The network source uses SID 0x38, index 6, vector 0x56, APIC destination 0. The PID/incarnation/epoch/DID tuples are `1/1/2/1` and `2/2/4/3`. VirtIO-blk keeps SID 0x40, index 5 and vector 0x51. Read counts advance without additional writes or FLUSH.

Triples count immediate notifications, remaps and guest IRQs relative to lease entry at DD collection. The DD count comes from the kernel message. The observer separately counts reminders and APIC delivery calls.

| Measurement | MSI 1 | MSI 2 | MSI-X 1 | MSI-X 2 |
|---|---|---|---|---|
| Archived `2dec6d85` | 2/4/3 | 1/2/2 | 2/4/4 | 2/4/4 |
| Archived `298dc25f` | 1/2/2 | 1/2/2 | 2/4/4 | 2/4/4 |
| Executed `e7285990` | 1/2/2 | 1/2/2 | 2/4/4 | 2/4/4 |
| ITR or EITR reminders / APIC calls | 1/2 | 1/2 | 2/4 | 2/4 |
| Cumulative entry → before close → freeze → return → exit | 0→2→2→2→2 | 2→4→4→4→4 | 0→4→4→4→4 | 4→8→8→8→8 |

Both MSI remaps are visible at the active checkpoint. With MSI-X the first two are visible there and two more occur between delivery and PORTAL 4. Freeze follows route withdrawal and the empty-vector check. Return from PORTAL 4 is the first sample after sealing. It does not sample the exact sealing instruction. No counter advanced from DD through exit in these four cycles.

ICR was `0x80000083` with MSI and `0x80500002` with MSI-X. Each lease collected one TX and one RX, settled once and returned eight frames. MSI had zero blocked-thread wakeups, MSI-X one. Causes, APIC calls, handler entries, wakeups and settlements have distinct meanings. There is no general one-to-one rule.

All four remaps in the first historical cycle were already present at the active checkpoint. Missing pre-close, freeze and reminder measurements prevent distinguishing coalescing from later handling or another discrepancy. The second cycle and current runs cannot restore missing data. Unobserved values stay `null`. Readers rejected 40 historical, 56 reference and 80 candidate mutations.

## 2. Actual guest owner exits with outstanding TX

In fixed `ethernet-oem-ram`, `acteur.rs` submits rank 2 over PORTAL and voluntarily exits with code 125. The kernel observes the actual Ring 3 exit, purges the binding and joins the child. PID 1, incarnation and epoch 1, completed a first exchange including real RECEIVE and RX wakeup. TX carried 47 useful bytes padded to 60, RX 60. The second IPv4/ICMP TX is 157 bytes at index 1. No second RX loan is opened. The model reads and compares each byte. The reader independently reconstructs the packet and checks the peer's FNV-1a value `a841f2be616c313d` wherever consumption was expected.

Samples are taken during submission before exit, after join, and at the final checkpoint. TGP uses DD at byte 12. ALX leaves the descriptor read-only and advances its consumer.

| Case on both families | Rank 2 peer | TGP DD | ALX CONS | Rank 2 TX notification |
|---|---|---|---|---|
| `tx-avant` | no consumption | 0/0/0 | 1/1/1 | none |
| `tx-sans-fin` | exact | 0/0/0 | 1/1/1 | none |
| `tx-tardif` | exact | 0/0/1 | 1/1/2 | none |
| `tx-apres` | exact | 1/1/1 | 2/2/2 | pending bit purged, 1 or 0x8000 |

`apres_collecte_tx` in `invite_oem.rs` checks the RAM domain, boot, owner and retained pages before the late effect. No completion is erased. Only the previously consumed command advances in `tx-tardif`. The kernel checks IPC purge and reads the six retained journal counters under Core. Between journal samples it releases Core and inspects the slot under UNITES, without IPC waits.

In all eight cases the privileged submission/recognized completion/settlement counts stay at TX `2/1/1` and RX `1/1/1`. The pilot never collects rank 2. PID 4 receives no stale notification. The old capabilities fail and the new receive root is empty. The deposit retains 258 TGP or 259 ALX pages, five tables, context and route. Only two publication invalidations occurred. The neighbor is intact, nothing returned, readmission denied. The reader rejects 284 mutations including omission of the premature reassignment refusal.

With emulated 82574L, `retard` already shows TX DD at the active and loss checkpoints, late RX, count 2→3 before cutoff, one pending bit purged, zero settlements and eight retained frames. In [historical tests](../v025-irq82574/README.en.md) at `ef834e2e`, `multi-attente` disables TX without consumption, `multi-scelle` exercises a late software call, and `multi-pendant-msix` has a pending interrupt. Local QEMU 11.1.4 lists `e1000e_tx_disabled` and `e1000e_tx_descr`. Neither this catalog nor available local sources provided the required stopping point. This does not establish emulator atomicity. No timing lottery was attempted.

## 3. Operation initiated before closure

The host fixture `reservation_scellement.rs` uses the production terminator and IRQ tracker. Before the first TX notification it records either an already translated extra read of the 64-byte buffer or another delivery of the observed cause using the resolved interrupt entry. PID 8, incarnation 1, epoch 1, SID 8, DID 1, index 6, vector 86. Delivery retains that origin without a second destination lookup. Joined host threads impose the order. No general SMP claim follows.

| Additional operation | Represented DMA read | Represented IRQ |
|---|---|---|
| Before sealing | Exact 64 bytes, reaches `Rendre`, independent closure veto before decision | Frozen tracker flags incident, count remains 2, refused at `Repos` |
| Unknown completion | `drainer` refuses at `Repos` before sealing | Same refusal before sealing |
| After sealing | Provider conceals outstanding read, bytes arrive on retained pages and contradictory second corroboration stops release at `Sources` | Earlier cause arrives with `scelle_avec(2)`, incident without credit, refused at `Sources` |

A separate final safety veto protects all test assets. Only the first DMA case reaches it. Queue positions were 48 and 80 for early refusal, followed by 112, 160 and 208 when sealing was reached. The original pair is settled with two notifications. The extra operation grants no credit. Outstanding traffic is tested separately. All 24 sequences (two host ISAs, two families, two channels, three boundaries) retain 263 or 264 frames including tables, the old owner and the neighbor. Resumption, a foreign request and double release fail. No access to returned frames or observation after successful release was attempted.

## 4. Acceptance and incidents

| Q35 series, one vCPU | Distinct scenarios | Lease outcomes |
|---|---:|---|
| Fixed OEM, both families | 18 | 20 leases, 6 releases and 14 retained |
| Automatic OEM | 4 | 6 leases, 4 releases and 2 retained |
| 82574L | 5 | Four two-lease runs returning eight frames per lease, one run retaining eight |
| Hybrid NVMe and AHCI | 2 | Two network releases following three 512-byte reads per emulated controller |

Fixed controls per family include `trames` and `perte-active` with release, `mort-trames` and `perte-due` with RX outstanding, and `wait-avis` with settled counts and a missing acknowledgement. `perte-active` requires a fresh lease in the same boot. `auto-descente` goes from 1,000 to 100 Mbit/s on a second incarnation. `auto-due` retains the allocation. The 82574L suite also covers `multi-reprise` and `multi-neuf`. Both hybrid transports use distinct storage and modeled network leases. The ordinary canaries are VirtIO-blk.

- `e7285990` omitted the mandatory `LIEN reprise prematuree refusee` line in the TX reader. The guest had stopped normally. `74a9c07f` requires the line and rejects its removal. The original trace and firmware check remain without a retroactive verdict. Offline replay and a fresh run used the same ELF. Both earlier valid `trames` runs were retained. Two development errors in the MSI reader (tuple vs JSON array and misidentifying the final line as admission) were corrected before commit. See `msi/contre-lecture.*`.
- Per Darwin ARM64 and x86_64 Rosetta host, 56 reservation tests passed, 67 common tests passed with 2 skipped then exercised on private inputs, plus fixed 4, automatic 6, renegotiation 10, OEM 3, automatic OEM 7, service 3, status 3 and both link dialogs. ABI checks 9 + 5, 48 selectors, three ancestry tests, six profile exclusions. All 70 PCIe refusals (40 TGP and 30 ALX) and the GM107 veto stand.
- Debug stripping with `rust-objcopy` reported SIGABRT once per OEM build and six times in the common build. The dynamic loader could not find `@rpath/libLLVM.dylib`. Compilation succeeded. Explicit `llvm-objcopy` derivatives were compared with staged products. No ELF difference was attributed to the warning.
- Changes affect private Q35 scenarios, the OEM actor and readers. Fixed NET4, NET4SVC1, ArmVirt/GICv2 and earlier mode coverage stay at [their prior revision](../v025-auto-oem/README.en.md). No repeat of 513 iterations, 4/16/32/64/128 GiB runs, complete boot menu or physical diagnostics. These changes do not alter memory geometry, speed calculation or public interfaces. The recipe identifies product differences and the execution boundary.

## 5. Admission boundary

| Level | TGP/I219 | ALX/E2400 |
|---|---|---|
| 1. Identity | TGP RAM profile, 40 refusals | ALX RAM profile, 30 refusals |
| 2. BAR | Intercepted mappings, no physical title | Same limit, GM107 exclusion maintained |
| 3. Passive access | No new PC reads | No new PC reads |
| 4. DMA | Represented DD and completion, physical custody and drain unknown | Represented consumer, same limits |
| 5. IRQ | Modeled cause 1, no target purge evidence | Modeled cause 0x8000, INTx masked, target purge unproven |
| 6. Handoff | No authenticated initial and continuous custody provider | Same gap, control over other agents and storage unproven |
| 7. Activation | Laboratory only | Laboratory only |

The limits of [Q35 withdrawal](../v025-retrait-q35/README.en.md), [closed acquisition](../v025-prise-fermee/README.en.md) and [the four blocks](../v025-quatre-blocs/README.en.md) still apply. No new rights, installation, PC or USB access, publication or merge.

## 6. Retention and resources

- Three parallel tasks shared one window. The conservative time at suspension was about 137 minutes including an earlier session gap. The explicit pause is excluded. Approximately 150 of 180 minutes were accounted for while preparing delivery. The final handoff records the closing figure. MSI work took about 12 minutes in parallel. No reliable individual figure exists for the two interrupted agent turns.
- PK, KEK, db and dbx were checked before and after all 30 boots. Original hashes remained unchanged, inactive copies were removed under lock and the bench released. The first cleanup check stopped on a missing comparison file for an `lsof` diagnostic. The original cause remains unknown. On resumption no warning or reader was reported. Checks covered 933 links, 337 QCOW files, 59 campaign image files and 277,958 local configuration or recipe files with no dependencies flagged. All 547 pre-cleanup manifest entries were reread. Only the 3.94 GiB build tree `OS-build/NovaOS/tardif-v025-1212` was removed.
- Available space measured 277.09 GiB at entry and 258.33 GiB immediately after removal. Free space varies across this shared volume. OS-build measured 4.38 GiB before and after. Local archives rose from 134.41 to 134.55 GiB, including about 143 MiB for this receipt. Historical evidence takes priority over the initial 100 GiB archiving target pending the next retention review.
- One active Ethernet effort. For NovaOS, NovaKernel, NovaDrivers and NovaNet respectively, local branch counts changed from 11/6/6/3 to 14/6/6/3, worktrees from 10/5/5/2 to 13/5/5/2. Remote-tracking counts are 1/1/1/0. Live GitHub counts were not checked. The three parallel worktrees are clean and retained (2.23 GiB) pending lineage review and authorized publication. The historical OS keeps 67 local branches, 47 tracking references and 11 trees. The documentary branch, `33bfa7c6` freeze, suspended work, CodexGUI, curl, NovaCoreUtils and Time Machine remain unchanged.
