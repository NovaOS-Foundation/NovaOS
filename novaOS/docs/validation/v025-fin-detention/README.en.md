# Persistent teardown after ring programming without activity

11 December 2026 · [Français](README.md) · [Recipe](reproduire.md) · [Balances](resultats.json) · [Guests](invites.json) · [ELF](produits.json)

**Executed on Darwin ARM64 and x86_64 under Rosetta.** A third call can release the lot published by the first call and programmed by the second. The supervisor must select this branch before publication and retain the same port, lot and authority throughout. Only the test harness provides this authority and device observations. No arming, bus mastering, traffic loans, transmission or physical access.

## Inputs and contract

| Repository | Starting point | Measured revision |
|---|---|---|
| NovaOS | `3d148269725a0c407801a06cce80e581d8ce1326` | `0462ab34f8d3cf3ef20a582be66231035193da31` |
| NovaKernel | `2d121dcda3b81e55fe573969e2e2aa922a904873` | `533c37957637728fee44bfb08afa91b86f1e2201` |
| NovaDrivers | `e166f119f2294446e3767ccb8ce14d7d8847be97` | unchanged |
| NovaNet | `2ec802c3eac30bafda509eaa32a383b2714567de` | unchanged |

The exact binary reference comes from NovaOS `ddd85c890cac15b3358a59343728e9d5495f3c40`, before the documentation commit. Only NovaKernel changed among the nine locks. The succession suites include deliberately missing Git objects.

```text
Domain.oem → Depot<RecuPrive> → Recu → Box<Detention<K,A>>
                                      ├─ K + Lot + Temoin + Proposition
                                      └─ Regie → Transport → Port
UNITES → domaine → FileRetrait → port_oem::retrait::terminer
Exposition → Retrait(Rendre) → Controle → rendre_apres_controle
```

See `sched/process/ipc/mod.rs` and `hardware/physical_dma/{natif,port_oem}.rs` under NovaKernel's `novaOS/kernel/src`. The NovaOS harness is in `novaOS/tests/vtd_natif/reservation{.py,_duree.rs,_ipc.rs,_cas.rs}`.

1. `Detention::avec_fin` requires the sealed private `FinPersistante` contract. Programming alone, single-call teardown and terminal retention cannot attach an old receipt. The teardown profile requires the singleton type `[u16; 1]` and checks the full alias slice against the SID before UNITES. Other profiles have no new limit.
2. `retirer_programme_oem` uses `conduire_oem`. The scheduler guard checks the process, incarnation and channel. The deposit remains occupied while the receipt is checked out. The guard is released before UNITES. Under UNITES the scheduler guard is held briefly, without IPC waits or provider reentry. Between calls the harness reacquires UNITES and compares all frames and tables.
3. `sous_garde` and `operation_avec_fin` check title, boot, BAR, alias, destination, route, translations, permissions and plan. Continuous history is required independently of the final balance. The harness pins its witness from inception and records discontinuities and activity. This represents a future provider obligation.
4. `extraire_port_pris` moves the owned port once. `terminer_port` uses the domain's actual queue and shared teardown routine. History checks surround the end checks. The provider retains the port even on a storage failure, using its fallback slot. This does not restore eligibility. Observations remain pinned after local return without a new PHY acquisition.
5. Idle state, neutralization, causes, purges, IRQ and DMA withdrawal, acknowledgments, pages and sealing are checked before the decision. The transition from `Retrait(Rendre)` to `Controle` serializes against closure. No fallible check remains before release. Destruction does not release resources.

## Results per host architecture

| Measurement | TGP | ALX |
|---|---:|---:|
| Persistent teardown cases | 35 | 37 |
| Single release | 2 | 2 |
| No release | 33 | 35 |
| Lot frames and tables | 258 + 5 | 259 + 5 |
| 32-bit writes and programming readbacks | 10 and 20 | 10 and 18 |

The two successful cases are nominal teardown and forced owner loss after the decision but before release. The lot returns 263 or 264 frames once. The token, pages, tables and domain and interrupt reservations clear. All other cases retain the exact frames and reservations. A route or translation may already have been withdrawn. Routes are never restored. The neighbor stays intact. A second teardown, resume and historical withdrawal fail without more writes or releases.

* Cases include missing rights, stale identity, foreign requests, wrong plan or last leaf, unavailable port, closure before and during teardown and on return, unknown history, apparent recovery after a gap, past settled activity, remaining sources or causes, missing neutralization and uncertainty after local return. TGP retains the SWFLAG protocol. ALX keeps INTx masked and requires a distinct loaded image, rejecting missing or inconsistent observations.
* Modeled queue positions are 48 and 80 at publication, then 112, 160 and 208 during withdrawal. Missing WAIT or inconsistent readback for any of the last three orders retains the lot. A submitted position cannot establish acknowledgment. The final check still sees the initial balance.
* A separate host thread attempts to resume while the receipt is checked out. The ordering is imposed both with and without closure. The OEM process and scheduler are represented. This is not a general SMP test.
* 43 reservation tests including this parameterized suite, 51 VT-d tests, 55 Ethernet tests and two private cases run separately. The host harness adapts 18 target conditions in the deposit. It compares all 17 previous holding cases per family and the 21/23 programming cases to their earlier results. The negative probe `sans_fin` correctly failed with E0277. Its first expectation E0599 was wrong. The corrected probe also checks the missing trait name. All 32 offline mutations were rejected, including a double release and a release after a missing WAIT.

## Product acceptance

Build paths match the reference. The raw ELF files retain the same architecture, entry, segment layout and permissions. Counts below follow the four PT_LOAD segments in order. [Full hashes](produits.json) distinguish the raw and derived binaries. The `rust-objcopy` warnings during stripping (SIGABRT, dyld could not find libLLVM) are separate from the successful builds and explicit `llvm-objcopy` step. No causal link to the differences is claimed.

| Product | Different bytes | Verified changed code references | Scope |
|---|---|---:|---|
| arm | 0/0/57/0 | 0 | smp-test |
| x86 | 0/8393/66/0 | 103 | smp-test |
| q35 | 0/8264/117/0 | 166 | 82574L |
| live-admission-a8 | 0/13059/66/0 | 270 | build and analysis only |
| photo-decodeurs | 0/14714/66/0 | 265 | build and analysis only |
| modele.elf | 0/0/0/0 | 0 | identical |

For the four changed x86 products and NET4 x86, moving `Recu::annuler_pour` shifts the adjacent block. The reader matches boundaries, each instruction and targets of modified relative displacements. Both residual lists per product are empty in `detail-x86.json`. Other loaded changes are source locations checked against identical lines and columns. IPC moves by eight lines and `natif.rs` by 151. Counts are 63 and 36 for Q35, 62 and 3 for the other x86 products. Arm and NET4 Arm each have 57 IPC locations. Original bytes are retained without normalization. These checks do not establish general equivalence.

## Targeted guest runs

* [NET4](net4.json) uses separate ELF files. Q35 Ring 3 loads `d90a7cda5521…` derived from `6f40cf835c9a…` and ArmVirt/GICv2 EL0 loads `72ba38459d5a…`. Loaded differences are 0/12017/66/0 and 0/0/57/0 respectively, in the same categories as the ordinary kernels. The x86 disassembly matches 203 changed references. Actor binaries match the references and occur once each. Per ISA, eight inhibited lots, ten active lots and 27 refusals. The guests execute processes, PORTAL and notifications with RAM devices. Of 4,104 TX and 4,044 RX commitments, 4,100 and 4,040 settle. Four debts per direction remain accounted for. Each notification reader records 8,140 collections, 37 purges and 12 duplicates.
* The Q35 emulated 82574L completes two eight-frame withdrawals with no pending loans in each of `multi-msi`, `multi-msix`, `multi-reprise` and `multi-neuf`. In `retard`, TX stays uncollected, RX remains offered without delivery, the wait is purged and readmission fails. The `sata.raw` canary uses VirtIO-blk with `sata=off` and `virtio-blk-pci,addr=06.0,drive=interne,disable-modern=on,romfile=` in `novaOS/tests/vtd_natif/banc.py`. NVMe and AHCI reads retain their PCIe lot 2 evidence only. The long suite was not requalified.
* Both ordinary kernels run `smp-test` with one vCPU and 1,000 rounds each. [Nine boots](invites.json) at 384 MiB cover the rebuilt products and common deposit code. They do not invoke the OEM provider. Inactive stores including PK, KEK, db and dbx were checked before and after each boot. Temporary copies were removed and the lock released.
* The 4, 16, 32, 64 and 128 GiB runs were omitted because guest page placement, address conversions and RAM-dependent sizing did not change. No memory pressure or general SMP concurrency claim. No physical menu, UTM or additional profiles were exercised.

## Outstanding conditions

| Condition | Dependency and required evidence |
|---|---|
| Continuous protection and active title | A real provider from first exposure, control of other agents and authenticated binding of 16/32-byte identities for this boot. |
| Dynabook TGP | BAR assignment and exclusivity, selective transfer preserving NVMe, observed MAC/PHY idle state and SWFLAG on the admitted variant. |
| MSI ALX | Bidirectional DMI/PEG and local isolation, GM107 exclusion, SATA preservation, masked INTx, observed MSI causes and loaded image. |
| Active OEM path | A caller with a real title, authorized MAC/PHY transport, separate arming right, OEM loans and notifications tied to the process, accounting and drainage after activity. |
| Physical qualification | Separate decision after prerequisites are met. The historical windows of death after TX consumption before DD and a previous DMA/IRQ operation completing after sealing remain open. MSI 3/4 remains unexplained. |

The 48 selectors, 40 Dynabook refusals, 30 MSI refusals and GM107 veto remain. No new public right. A8 closed, v0.25.0 open, physical mandate 3 not started.
