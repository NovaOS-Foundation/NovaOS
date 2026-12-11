# Persistent kernel ownership of the OEM lot outside UNITES

11 December 2026 · [FR](README.md) · [Recipe](reproduire.md) · [Balances](resultats.json) · [ELF files](produits.json)

**The kernel deposit keeps the same lot and authority across calls.** The production code ran on Darwin ARM64 and x86_64 under Rosetta with a laboratory authority, a represented unit and a simulated process table. There is no native OEM provider. Guest regressions cover the existing profiles separately.

| Component | Reference | Measured candidate |
|---|---|---|
| NovaOS | `86c396bd8e1428cbf036cc987d8f0fcc2426102c` | `bdbe260888219a49b7abcd0253e05e34c3985df9` |
| NovaKernel | `0614080cacdba128928cdac3e0678b4a7b15fc59` | `ab0d48c2ff556ef5ee64ac26bc9908c06abd9750` |
| NovaDrivers | `e166f119f2294446e3767ccb8ce14d7d8847be97` | unchanged |
| NovaNet | `2ec802c3eac30bafda509eaa32a383b2714567de` | unchanged |

## Ownership and lock order

In NovaKernel under `novaOS/kernel/src`, see `sched/process/ipc/mod.rs` (module `depot_prive`) and `hardware/physical_dma/natif.rs` (module `reservation`). The supervisor selects `installer_oem` on an open deposit before publication. A receipt returned by an earlier publication path remains ineligible.

```text
Domain.oem
└── Depot<RecuPrive>  [kernel title, state, exclusive slot]
    └── Recu          [token, target, destination, mappings]
        └── Box<Detention<K,A>>  [key, A, A::Lot, A::Temoin]
UNITES → domain matching the token → frames, tables, context, route
```

1. Allocation precedes locking. The kernel takes ownership by move. The `Send + 'static` bounds exclude borrowed stack state. No passive-title conversion, unsafe Send/Sync implementation, self-reference or implicit release on drop was added.
2. With the scheduler guard held briefly, `conduire_oem` checks the title and reserves the slot. The receipt moves out exclusively. The guard is released before alias lookup and before taking UNITES. The slot stays occupied.
3. Inside UNITES, provider calls are bounded and cannot allocate, lock, use IPC or re-enter. Only kernel decisions briefly acquire the scheduler guard in that order. After releasing UNITES, putting the receipt back also handles closure after the final checkpoint.
4. The sealed contract `Persistance<K>: Publication<K>` covers the entire interval from origin, including time outside the mutex. Its witness must cover the authenticated link between the 16-byte and 32-byte boot identities, titles, continuous protection and agent control with BME off, engines stopped and no traffic. A final snapshot is insufficient. Only the host fixture implements it.
5. Checks run before exposure, after contexts and after the route. Only successful installation admits `Detenu`. Each `reprendre_oem` verifies live process, node, channel, generation, boot, RID and aliases, unit, DID, index, vector, destination, pages and permissions, tables and interval attestation for the same lot and initial BAR. Resuming performs no programming.
6. Private release on early closure still requires interval and non-publication checks. Once exposure is possible, closure, revocation, loss of authority or any doubt mean retention. There is no return to private cancellation or a previous cycle. After the receipt returns, `retenu_oem` reports its PID and mapping count even after process removal. The domain retains the tables. Losing a handle never releases the lot.

## Host results

Each architecture ran 41 reservation and withdrawal tests, including a parameterized test with 17 cases for each family. The harness compiles the actual `natif.rs` and deposit module, substituting sixteen target conditions in the latter. Negative compile probes include Publication alone (E0277), double move (E0382) and conflicting mutable borrows (E0499).

| Case | Observation |
|---|---|
| Publication and two separate resumptions | Five interval checks. Stable authority, lot, witness and both mapping lists. The test compares all frame and table addresses and reacquires the non-reentrant mutex between calls. No additional command on resumption. |
| Contention | A second Darwin thread shares the deposit. It tries resuming after extraction before UNITES, optionally closing the deposit. The order is controlled. General SMP races remain untested. |
| Closure between calls or on return, exit, process replacement and revocation | Refusal or retention. The death signal and process table are simulated. The final accounting still identifies the original holder. |
| Unknown origin, restored guard after a gap, uncertain cancellation, missing WAIT, altered last table, route, epoch or incarnation | Retention and refusal of repeated closure, legacy cancellation and dependent readmission. The laboratory witness models a gap with a monotonic counter. |
| Legacy publication | No attachment. Existing immediate and programmed inactive withdrawals remain covered. |

TGP holds 258 pages plus five table frames, ALX 259 plus five. Including ten other fixture frames, allocated and returned counts remain (273, 0) and (274, 0) after exposure. Only verified early closure reaches (10, 263) and (10, 264). The values 48 and 80 are successive modeled invalidation queue offsets. Missing the first WAIT leaves only 48. The neighbor retains its sentinel, translation and route.

Per ISA, 51 VT-d and 55 Ethernet tests passed. Two private checks excluded from the latter ran separately. All 40 Dynabook and 30 MSI refusals and the GM107 veto stand. Nine locks checked, only NovaKernel changed. The 48 selectors remain unchanged.

## Product acceptance

| Produit / Product | SHA-256 brut / raw (12) | RW · RX · R · RW | Entrée / Entry |
|---|---|---|---|
| arm | `8d01077ec6dd` | 0 · 0 · 77 · 0 | = |
| x86 | `9332d114807e` | 0 · 821306 · 3997821 · 957 | ≠ |
| q35 | `eba3f771f7d2` | 0 · 1246485 · 3951874 · 383 | ≠ |
| photo-decodeurs | `6b8d9db2ad84` | 0 · 1281633 · 1407684 · 1047 | ≠ |
| live-admission-a8 | `1e18117f2390` | 0 · 1165029 · 694642 · 529 | ≠ |
| modele.elf | `4ef78eff481a` | RX · R · RW = 0 · 0 · 0 | = |

Counts are differing bytes at matching offsets per PT_LOAD, including excess length, without normalization. The private `segments.json` records addresses, lengths, permissions and differences. The builds used the same path successively. On Arm the 77 differing .rodata bytes correspond to 57 locations in `kernel/src/sched/process/ipc/mod.rs` shifted by 84 lines, with identical source text and columns. RX and entry agree. Passive diagnostics were compiled and analyzed only. The x86 receipt representation changes. Segment changes and relocations do not establish general equivalence.

Darwin ARM64, macOS 27.2.1, rustc 1.99.1. A `rust-objcopy` SIGABRT warning while stripping host build scripts recurred six times per general build and twice for NET4. All five explicit `llvm-objcopy` passes succeeded for each general build. The warning alone does not explain the differences.

### Issues handled

* Automatic review rejected recreating two sources from HEAD to discard formatting changes. That operation did not run. Only 14 independently reproduced rustfmt hunks were removed by a checked patch.
* The first route check counted the fixture’s own IRTE injection as a kernel write. The regression requires exactly the extra (1, 96, 0) event before resumption and no further write. The first failure was archived. The fixture Pid visibility was aligned with the provider for compilation with warnings denied.
* Assembly receipts include integrator history. The reader explicitly compares all nine lock digests and projections, distinguishing those metadata fields from provider revisions. Both full receipts are retained.

## Guest scope

[Guest measurements](invites.json) · [NET4 balances](net4.json)

* NET4 runs separate kernels and actors. On Arm all 78 differing .rodata bytes map to 58 locations in `ipc/mod.rs` (57 shifted by 84 lines, one by two). The x86 differences per segment are 0, 1,069,308, 4,238,095 and 672 bytes. Both actors match the earlier NET4 reference `c3adc7ca2f104fa8e3f8c357883d04838ca05a6e` and appear once in their respective kernels. The comparison initially looked up the historical folder `net4-produits` after both logs passed. Using the correct folder `produits` and verifying both sets of hashes allowed offline completion without another boot.
* Q35 Ring 3 and ArmVirt/GICv2 EL0 NET4 exercise processes, PORTAL, notifications and the laboratory deposit. Per ISA, eight inhibited lots, ten active and 27 refusals. Of 4,104 TX and 4,044 RX commitments, 4,100 and 4,040 settled respectively. Four debts per direction remain accounted for. The ten active lots returned 1,557 pages and retained 1,038. Readers correlate Ethernet, IPv4/IPv6, DHCP, DNS, UDP and TCP and reject 793 NET4 mutations and 24 lot accounting changes. Trace mutations are offline checks.
* Q35 emulated 82574L profiles `multi-msi`, `multi-msix`, `multi-reprise` and `multi-neuf` each completed two eight-frame retirements with no open loans. `retard` retains uncollected TX and offered RX with no readmission. In `novaOS/tests/vtd_natif/banc.py`, all five use `sata=off` and `virtio-blk-pci,addr=06.0,drive=interne,disable-modern=on,romfile=` for the `sata.raw` canary. Autonomous SATA/AHCI and NVMe reads remain scoped to historical PCIe 2 evidence.
* Ordinary kernels run single-vCPU `smp-test`, 1,000 IPC iterations each. Nine sequential 384 MiB boots cover x86 layout changes and modified products. Inactive stores checked before and after each boot, copies removed and lock released. No load, general SMP race or memory pressure test. The 4, 16, 32, 64 and 128 GiB points are omitted because this change introduces no new guest RAM dependent translation, ring geometry or allocation policy. Physical boot menu, UTM and additional profiles were not exercised. No guest calls the new OEM ownership path.

## Remaining work

| Open item | Dependency and required evidence |
|---|---|
| Initial and continuous protection, active title, identity binding | A legitimate provider must prove actual intervals, authenticated 16/32-byte linkage and rights for the platform and boot at issue. Dynabook and MSI remain separate refusals. |
| Programming during persistent ownership | Resumption grants no port access. The admitted resources still need a real MAC/PHY transport and isolated driver connection. Historical supervised cycles remain confined to their original borrows. |
| Arming, loans, notifications and retirement after activity | Requires a separate decision on rights, OEM calls and observations. Reconcile TX and RX independently, disable sources, synchronize handlers and prove IRQ and DMA drainage before release. NET4 supplies no physical evidence. |
| Physical qualification | Unauthorized. Historical MSI 3/4 discrepancy, death between TX consumption and DD, and old DMA or IRQ completing after sealing remain open. A8 closed, v0.25.0 open, mandate 3 not started. |

Private ELF files, logs and receipts are kept in `OS-archives/v025-detention-1211` to identify and replay the evidence. Retain them until independent verification of a restorable copy or an explicit evidence replacement decision. No campaign disk image retained.
