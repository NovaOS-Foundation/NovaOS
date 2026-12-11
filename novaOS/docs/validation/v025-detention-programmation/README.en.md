# Ring programming under persistent OEM ownership

11 December 2026 · [Français](README.md) · [Recipe](reproduire.md) · [Balances](resultats.json) · [Guests](invites.json) · [ELF](produits.json)

**Both hosts executed programming with laboratory resources and authority.** The first call publishes the resources. The second programs the ten words once. The third finds the same port in its acquired state. Between calls the harness reacquires UNITES and compares every frame and table address. Zero frames are returned, including on success. No arming, BME enablement, traffic, loans, withdrawal or additional PHY operations were introduced.

## Inputs and ownership

| Repository | Baseline | Measured revision |
|---|---|---|
| NovaOS | `7572a82a4209458522c08fb10f8748cc04c58e83` | `ddd85c890cac15b3358a59343728e9d5495f3c40` |
| NovaKernel | `ab0d48c2ff556ef5ee64ac26bc9908c06abd9750` | `2d121dcda3b81e55fe573969e2e2aa922a904873` |
| NovaDrivers | `e166f119f2294446e3767ccb8ce14d7d8847be97` | unchanged |
| NovaNet | `2ec802c3eac30bafda509eaa32a383b2714567de` | unchanged |

The exact binary reference comes from NovaOS `bdbe260888219a49b7abcd0253e05e34c3985df9`, before the documentation commit. Only the NovaKernel lock changed. All nine locks and successor rejection cases are checked locally.

```text
Domain.oem → Depot<RecuPrive> → Recu → Box<Detention<K,A>>
                                      ├─ key, lot, witness and accepted proposal
                                      └─ laboratory authority → Transport → Port, PCI records and RAM
UNITES → domain matching the token → frames, tables, context and route
```

See NovaKernel under `novaOS/kernel/src`, specifically `hardware/physical_dma/natif.rs`, the adjacent `port_oem.rs` and `sched/process/ipc/mod.rs`. The constructor `Detention::avec_anneaux` requires the sealed private `ProgrammationPersistante` contract before publication. Basic ownership permits inspection only. No retroactive attachment or conversion from a passive title or a user response.

1. `conduire_oem` checks the owner and reserves the deposit slot under the scheduler guard. It releases that guard before resolving aliases and taking UNITES. Short decisions reacquire the scheduler guard in that order. No PORTAL wait under UNITES. On return the deposit checks closure, title and process table again.
2. `programmer_oem` takes the proposal from NovaDrivers' `soumettre_anneaux`. The privileged registry provides the expected identity, pages, permissions, domain, route, destination and bases. `programmer_controle` shares the existing validator and programmer. Checks at acquisition, access and return also cover continuity from inception. Failure after possible exposure retains the resources.
3. `avec_port` stores the port in its owning authority upon creation. The harness uses static titles and owns both RAM allocations. Only one acquisition is possible. `consulter_port` lends this port through a scoped shared reference. `prise_initiale` inspects software state only. `pages_anneaux` computes up to two pages based on the profile. The provider checks them after the borrow ends. There is no additional MAC access, release on drop or self-referential pointer.
4. The kernel recomputes the plan from its mappings on each subsequent call. The provider must guarantee uninterrupted ownership of the same port and dependencies, protection, agent exclusion, valid titles and absence of BME, arming and traffic. A stable address and zero counters are insufficient. Only the host harness implements this contract. Its monotonic witness records injected coverage gaps.

## Host results

Darwin ARM64 and x86_64 under Rosetta. Each architecture ran 42 reservation and withdrawal tests including one test parameterized across **21 TGP and 23 ALX cases**, 51 VT-d tests, 55 Ethernet tests and two separate private checks. The harness compiles the text of `natif.rs` and the deposit module, replacing 17 target conditions in the latter. The `sans_persistant` negative compile probe rejects Persistance and ProgrammationAnneaux without the additional contract (E0599). Existing seal, move and borrow probes remain enabled.

| Observation | TGP | ALX |
|---|---:|---:|
| 32-bit writes | 10 | 10 |
| Programming readbacks | 20 | 18 |
| Active BAR pages | +0x2000, +0x3000 | +0x1000 |
| Lot pages + tables | 258 + 5 | 259 + 5 |
| Frames retained / returned | 263 / 0 | 264 / 0 |

An independent expectation checks offsets, widths and values. TGP retains SWFLAG. ALX keeps INTx masked, checks source availability before the load pulse and verifies the nine captured words. An absent source prevents all deposits. A mismatched image after ten writes retains the lot. The RAM invalidation queue remains at the two original publication positions 48 and 80.

* The nominal case checks one acquisition and four inspections, at programming completion, on resumption, on duplicate rejection and on a final resumption. Authority, lot, witness, mapping lists and port remain the same. The ten unrelated frames stay allocated. The neighbor retains its data, mapping and route.
* A foreign plan or incorrect final word produces zero deposits. Loss of authority or acquisition, or closure at the fourth access check, stops the sequence after one deposit. An altered leaf stops it before the first readback. A repaired coverage gap remains visible.
* An absent port, conflicting borrow, inconsistent state or omitted callback despite claimed success retains the lot. Closure at handback uses the historical deposit label `Conserve(Route)` after ten writes. The harness records the injection at receipt handback.
* A second Darwin thread attempts resumption while the receipt is checked out. Ordering is controlled. Process disappearance and the scheduler table are modeled. Stale owner, double closure, private cancellation and readmission are refused without releasing resources. Historical single-call programming and supervised withdrawal remain covered.

## Binary acceptance

Six raw ELF files and five derivatives were compared with the reference builds made at the same paths. [Full hashes](produits.json). The table counts differing bytes in each loadable segment in file order. Architecture, entry point, layout and permissions agree. Only `modele.elf` is byte-identical among the six ELF files.

| ELF | SHA-256 (12) | Δ PT_LOAD (octets / bytes) |
|---|---|---|
| arm | `65429ab8c40a` | 0 / 0 / 62 / 0 |
| x86 | `02cd5d81275f` | 0 / 2 / 73 / 0 |
| q35 | `6ebd6de1ec4f` | 0 / 2 / 141 / 0 |
| live-admission-a8 | `a959936105e2` | 0 / 2 / 73 / 0 |
| photo-decodeurs | `acb5a869e2e6` | 0 / 2 / 73 / 0 |
| modele.elf | `4ef78eff481a` | 0 / 0 / 0 |

* On Arm the 62 differing read-only bytes map to 57 source locations in `sched/process/ipc/mod.rs` shifted by 26 lines. Instructions are identical.
* For the four affected x86 products and the separate NET4 x86 kernel, disassembly locates both changed instruction bytes in `Recu::annuler_pour`. The immediate changes from 0x17 to 0x19 and the indirect call displacement from 0x20 to 0x30. This is consistent with the two new variants before `BorneDetention::Annulation` and the two new methods before `Continue::verifier`. Cancellation code is affected. Host tests exercise cancellation with laboratory authority.
* The remaining loaded x86 changes are source locations. For ordinary x86, both diagnostics and NET4 x86, 62 refer to IPC (+26) and three to `natif.rs` (+247). Q35 has 63, 36 and two in `port_oem.rs` (+6). Source text and columns match across revisions. See archived `detail-x86.json`, `localisations.json` and `lignes-net4.json`. This comparison establishes no general equivalence. Both passive diagnostics received build and analysis coverage only.

Offline checks also rejected 24 mutations of nominal host traces, six per family and architecture. They covered a missing or duplicated line, twenty writes, two acquisitions, an unexpected release and an unknown neighbor.

## Targeted guest runs

* [NET4](net4.json) uses separate ELF files. Q35 Ring 3 loads `57fc8e68d943…` derived from `73acd2874b3d…` and ArmVirt/GICv2 EL0 loads `ab7a7ad07107…`. Loaded differences are 0/2/73/0 and 0/0/62/0 respectively, in the same categories as the ordinary kernels. Actor binaries match the references and occur once each. Per ISA, eight inhibited lots, ten active lots and 27 refusals. The guests execute processes, PORTAL and notifications with RAM devices. Of 4,104 TX and 4,044 RX commitments, 4,100 and 4,040 settle. Four debts per direction remain accounted for. Each notification reader records 8,140 collections, 37 purges and 12 duplicates.
* The Q35 emulated 82574L completes two eight-frame withdrawals with no pending loans in each of `multi-msi`, `multi-msix`, `multi-reprise` and `multi-neuf`. In `retard`, TX stays uncollected, RX remains offered without delivery, the wait is purged and readmission fails. The `sata.raw` canary uses VirtIO-blk with `sata=off` and `virtio-blk-pci,addr=06.0,drive=interne,disable-modern=on,romfile=` in `novaOS/tests/vtd_natif/banc.py`. NVMe and AHCI reads retain their PCIe lot 2 evidence only. The long suite was not requalified.
* Both ordinary kernels run `smp-test` with one vCPU and 1,000 rounds each. [Nine boots](invites.json) at 384 MiB cover the rebuilt products and common deposit code. They do not invoke the OEM provider. Inactive stores including PK, KEK, db and dbx were checked before and after each boot. Temporary copies were removed and the lock released.
* The 4, 16, 32, 64 and 128 GiB runs were omitted because guest page placement, address conversions and RAM-dependent sizing did not change. No memory pressure or general SMP concurrency claim. No physical menu, UTM or additional profiles were exercised.

## Incidents and scope

The initial deposit-free compile probe rejected an unused import with warnings denied. The probe now references `Proposition` alongside the existing kernel types. The target count assertion changes from 16 to 17 for the new private entry point. An incomplete file inventory used the Foundation root instead of the DMA directory. Its replacement covers all three kernel files and test sources. Original logs were retained. Two missing Git object errors were intentionally induced in disposable successor-chain clones.

The `rust-objcopy` SIGABRT warning while stripping host build scripts reports a missing `@rpath/libLLVM.dylib`. Compilation and the explicit `llvm-objcopy` passes were checked separately. No causal link to the ELF differences has been established. Before booting, the preliminary NET4 x86 derivative retaining `nova_start` was set aside in `variante-non-chargee`. The `isolation_q35.py` profile uses `--strip-all` alone. Only that output is compared with the loaded bytes.

No new public right. The 48 selectors, 40 Dynabook refusals, 30 MSI refusals and GM107 veto remain in effect. Physical protection, active authority and authenticated binding of the 16-byte and 32-byte boot identities remain unproven. The persistent authority and its observations are modeled on the host. There is no guest OEM caller. Outstanding items include persistent withdrawal after programming, an authorized MAC/PHY transport, separate arming authority, OEM loans and notifications, and shutdown with verified DMA and IRQ drainage. Death after TX consumption before DD, DMA or IRQ completion after sealing and the historical MSI 3/4 discrepancy remain open.

Private ELF files, logs and receipts are held in `OS-archives/v025-detention-prog-1211` until a restorable copy has been verified or evidence replacement is approved. Campaign disk images are temporary. No physical or USB test, installation, push or merge. A8 remains closed, v0.25.0 remains open, physical mandate 3 has not started.
