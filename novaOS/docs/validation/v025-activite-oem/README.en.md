# NovaOS v0.25.0 — Activity under persistent OEM custody

11 December 2026 · [Français](README.md) · [Recipe](reproduire.md) · [Ledger](resultats.json)

**Both Darwin hosts exercised the active lifecycle for TGP and ALX.** A single allocation crosses reservation, kernel custody, publication, programming, both outstanding operations, their independent completions and teardown. The controller and process owner are represented. No guest or physical OEM authority provider exists.

## Scope of the change

The [previous teardown](../v025-fin-detention/README.md) requires continuous absence of activity. The supervisor selects `Detention::avec_activite` before publication. The private sealed `ActivitePersistante` contract requires a separate right to arm the model and continuous protection outside the unit lock. It inherits neither `FinProgrammee` nor `FinPersistante`. Private entry `depot_prive::activite_oem` uses `conduire_oem` without a new public selector.

```text
Kernel deposit → receipt → Detention (key, authority, lot, witness, plan, Flux)
                             ├── original Port retained by the provider
                             └── privileged TX/RX journal and observations
UNITES → domain → pages and translations, route, FileRetrait
```

The deposit stays occupied while the receipt is checked out. The scheduler lock is released before UNITES is taken. Scheduler checks inside UNITES are short. The provider cannot re-enter or wait for IPC. The same objects are retained between calls. The singleton alias profile requires an exact match before construction. The supervisor can still account for a retained lot after simulated owner loss.

* The kernel checks origin, target, title, BAR, mappings, epoch, DID, interrupt index, destination and retained port. The NovaDrivers port supplies ten words. The kernel checks the plan and readbacks, including the separate ALX loaded image. Values actually deposited feed the NovaDrivers oracle.
* Installing the privileged journal consumes the right before the first possible activation effect. Failure after that point retains the lot. Earlier closure prevents arming. Private cancellation and inactive teardown stay unavailable even after settlement.
* The implementation limit is **one pair per incarnation**, one 64-byte frame per direction at rank 1, index 0. Another submission is refused. All 256 slots exist. Checks cover unoffered slots and the end of the ALX RFD page. ALX RFD stride is 8 bytes. TPD, RRD and TGP descriptors use 16 bytes. Higher volumes require per-turn tracking and separate qualification.
* The host harness in `reservation_activite.rs` connects the NovaDrivers `Nic` to the domain pages through `MemoireNic`. Outside the deposit call the test bus walks four represented translation levels and checks permissions. There is no shadow copy of the rings. Two different frames are checked byte for byte. The RAM device changes slots, indices and causes. Notification is represented. No OEM IPC wakeup, physical IRQ or OEM MSI is claimed.
* Production code correlates target, cause, rank and progress. It rereads slots and buffers on collection, settlement and teardown. The driver separately decodes Intel DD or the ALX consumer, interrupt status and RX return. Notice alone, duplication and foreign incarnation do not return resources. The harness orders the events.
* Teardown moves the same Port out once and runs `port_oem::retrait::terminer(actif=true)` against the registry's `FileRetrait`. It checks freezing, active idle observations, pointers, both purges around IRQ invalidation, DMA removal, sources and loans. `Retrait(Rendre)` serializes the final decision. A failed transfer back retains the Port in fallback custody. Destruction releases nothing.

## Host results

Each ISA ran 44 reservation tests. The active test has **35 scenarios per family**, three releases and 32 retentions. A previously signalled closure can return `Refus` because the deposit already records retention. The reader checks outcome, ranks, journal, notices, Port transfers, purges, commands, balances and neighbor for each row. The reader rejects 48 trace mutations and six provider substitutions in memory. The NovaNet receipt records the new NovaDrivers revision while the NovaNet pin itself is unchanged.

| State | TX posted, completed, settled | RX posted, completed, settled | Decision |
|---|---|---|---|
| Both posted | 1, 0, 0 | 1, 0, 0 | Nothing released |
| TX first | 1, 1, 1 | 1, 0, 0 | RX loan open |
| RX first | 1, 0, 0 | 1, 1, 1 | TX credit outstanding |
| Both settled and teardown confirmed | 1, 1, 1 | 1, 1, 1 | Released once |
| Closure before final decision, even after WAITs | 1, 1, 1 | 1, 1, 1 | Everything retained |

Nominal release returns 258 TGP or 259 ALX pages plus five table pages, for totals of 263 and 264. DID 1, IRQ index 6, vector 0x56 and destination 1 stay reserved through the decision. Queue positions are 48 and 80 during publication, then 112, 160 and 208 during teardown. WAITs and readbacks are represented. A missing acknowledgment or inconsistent readback at stages 3–5 yields zero pages returned. The neighboring domain is unchanged. Double teardown and readmission on retained resources are refused.

Owner disappearance is injected into the host process table. A second host thread attempts access under controlled ordering. Both closure/decision orders are tested. This provides no general SMP proof. The continuity witness is a laboratory provider. Apparent restoration after a break does not permit resumption.

## Provenance and regression

* Measured NovaOS `3837f98f3d0a1782f5db2303b6aed276c3155270`, NovaKernel `baefdd93792ba07eea714bb2304108d848779c3c`, NovaDrivers `08cd874e0e1d09a7bddf27edc492485c585638a8`, NovaNet `2ec802c3eac30bafda509eaa32a383b2714567de`. Two pins reviewed and seven unchanged. Kernel and driver sources remain at their providers.
* Generalizing the test bus in NovaDrivers `08cd874` made two calls in `partage.rs` fail to compile in assembly `b36e280d` (E0277). Generic inference selected `RefMut<Bus>`. Commit `3837f98f` passes the borrowed bus explicitly. The reader requires the historical short teardown and reuse tests on both ISAs. The initial failure and earlier NET4 ELF files are retained separately.
* Per ISA, 51 VT-d tests, 55 passing Ethernet tests and two ignored cases in the aggregate suite, a targeted protected takeover check and a separate private DMAR replay. The observed decoder test based on passive reports was not rerun. Both lock succession chains tested offline. All 48 selectors, 40 Dynabook refusals, 30 MSI refusals and the GM107 veto stand.

## Product acceptance

Reference NovaOS `4d275ec87b335da1088c032bd1286ca9babc6087` and kernel `533c37957637728fee44bfb08afa91b86f1e2201` at the same build paths. [Full hashes](produits.json). Architecture, entry point, loaded segment layout and permissions are unchanged. Loaded executable bytes match exactly. All loaded differences are read-only source locations. The records refer to identical source text shifted by 12 lines in `ipc/mod.rs` and 498 in `physical_dma/natif.rs`. Diagnostic line numbers can therefore differ. No universal equivalence is claimed.

| Product | Raw SHA-256 prefix | Different read-only bytes | IPC + DMA locations | Scope |
|---|---|---:|---:|---|
| arm | `36cbe68b9ae7` | 60 | 57 + 0 | smp-test |
| x86 | `0ea16081b089` | 72 | 62 + 3 | smp-test |
| q35 | `d86dadd77102` | 139 | 63 + 36 | 82574L |
| live-admission-a8 | `0ffe0febd4c4` | 72 | 62 + 3 | Build and analysis |
| photo-decodeurs | `e4e8a50ab6ed` | 72 | 62 + 3 | Build and analysis |
| modele.elf | `4ef78eff481a` | 0 | 0 + 0 | Identical file, no execution inferred |

The automatic strip stage emitted `rust-objcopy` SIGABRT warnings. Builds completed and explicit `llvm-objcopy` passes produced the checked derivatives. No causal link to the binary differences is inferred. All five NET4 hashes match across the initial and corrected assemblies. Only the corrected assembly is credited with guest execution.

## Targeted guest runs

* [NET4](net4.json) uses separate ELF files. Q35 Ring 3 loads `af43a7c8cd2a…` derived from `50f021033815…` and ArmVirt/GICv2 EL0 loads `af188b7a4d4e…`. Loaded differences are 0/0/72/0 and 0/0/60/0 respectively, in the same categories as the ordinary kernels. Actor binaries match the references and occur once each. Per ISA, eight inhibited lots, ten active lots and 27 refusals. The guests execute processes, PORTAL and notifications with RAM devices. Of 4,104 TX and 4,044 RX commitments, 4,100 and 4,040 settle. Four debts per direction remain accounted for. Each notification reader records 8,140 collections, 37 purges and 12 duplicates.
* The Q35 emulated 82574L completes two eight-frame withdrawals with no pending loans in each of `multi-msi`, `multi-msix`, `multi-reprise` and `multi-neuf`. In `retard`, TX stays uncollected, RX remains offered without delivery, the wait is purged and readmission fails. The `sata.raw` canary uses VirtIO-blk with `sata=off` and `virtio-blk-pci,addr=06.0,drive=interne,disable-modern=on,romfile=` in `novaOS/tests/vtd_natif/banc.py`. NVMe and AHCI reads retain their PCIe lot 2 evidence only. The long suite was not requalified.
* Both ordinary kernels run `smp-test` with one vCPU and 1,000 rounds each. [Nine boots](invites.json) at 384 MiB cover the rebuilt products and the selected regression paths. They do not invoke the OEM provider. Inactive stores including PK, KEK, db and dbx were checked before and after each boot. Temporary copies were removed and the lock released.
* The 4, 16, 32, 64 and 128 GiB runs were omitted because guest page placement, address conversions and RAM-dependent sizing did not change. No memory pressure or general SMP concurrency claim. No physical menu, UTM or additional profiles were exercised.

## Lab and retention scope

The five [store records](invites.json) cover nine sequential boots. Copies were removed and locks released. The ordinary x86 kernel used derivative `f62b19819730…` and 82574L used `a7d594fede89…`. No physical image delivered. Two aggregate tests depend on private inputs. The DMAR case ran separately. Photo decoding remains historical.

The first probe caught a borrow conflict and a missing import. Probes 3 and 6 respectively rejected unused imports and an incorrectly prepared test file. Probe 7 and the pinned assembly then passed on both architectures. The automatic strip stage logged six SIGABRT warnings in the general build and two in NET4. The toolchain was unchanged.

Builds used OS-build, with 10 GiB of extra space budgeted. The three working directories used 5.97 GiB together at the final guest measurement. More than 309 GiB remained free at sampled points. One active workstream and one worktree per participating Foundation repository. NovaOS, NovaKernel, NovaDrivers and NovaNet respectively have 2, 2, 2 and 1 local branches, with 1, 1, 1 and 0 cached remote references excluding HEAD. No GitHub contact. The 11 historical OS worktrees remain separate and suspended work was untouched.

## Open items

| Function | Dependency and required evidence |
|---|---|
| Protection and active title | Real provider from first exposure, authenticated 16/32-byte identity binding and platform guarantees D1–D5 or M1–M5 tied to the actual boot of each PC. |
| Physical transport and activation | Legitimate authority, controller observations and family-specific engine, link and PHY code. The harness never sets real BME. |
| Isolated OEM driver | Connect the actual guest owner to the same custody, IPC and IRQ delivery, completion processing and loss handling. NET4 cannot provide that evidence. |
| Teardown after physical traffic | Independent evidence of stop, agent control, pointer neutralization, queues, causes and invalidations on the admitted platform. The RAM model lifts no refusal. |

The MSI 3/4 discrepancy, death between TX consumption and DD, and earlier DMA or IRQ completing after sealing remain open. A8 closed, v0.25.0 open. Physical mandate 3 has not started.

Private archive `OS-archives/v025-activite-oem-1211`. Exact candidate, reference and initial build ELF files are retained for acceptance and reproduction pending validated replacement evidence and dependency review. No VM disk image is archived.
