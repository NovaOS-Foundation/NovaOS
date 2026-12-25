# NovaOS v0.25.0 — Ring wrap under persistent OEM ownership

11 December 2026 · [Français](README.md) · [Recipe](reproduire.md) · [Host results](resultats.json)

**The production NovaKernel path exercised on the hosts now supports successive exchanges.** TGP and ALX each completed 257 pairs, 513 pairs and an asymmetric run with 257 TX and 3 RX on Darwin ARM64 and x86_64 under Rosetta. Each run used one lot and one model activation throughout. The NovaDrivers port and kernel checks ran on the host. The scheduler, authority, controller, notifications and acknowledgements were represented.

## Inputs

| Input | Measured revision |
|---|---|
| NovaOS | `91f8a2671c09c396500deb93cbfc90648d08ad20` |
| NovaKernel | `62e8dc4c498f5fa09706b10ba62edcb6f3523b57` |
| NovaDrivers | `08cd874e0e1d09a7bddf27edc492485c585638a8` |
| NovaNet | `2ec802c3eac30bafda509eaa32a383b2714567de` |

The [previous report](../v025-activite-oem/README.en.md) at NovaOS `3c83a6f4fecb1f32020a90653453d053d659565c` covers the measured baseline `3837f98f3d0a1782f5db2303b6aed276c3155270` with kernel `baefdd93792ba07eea714bb2304108d848779c3c`. Only the NovaKernel lock changed among nine pins, for `novaOS/kernel/src/hardware/physical_dma/natif.rs`. The remaining candidate changes concern NovaOS integration tests.

## How completions are attributed

In NovaKernel, `natif.rs` connects `operation_active` (2482), `verifier_cases` (2050), `encours` (2112) and `clore_port` (1624). The journal remains in `suivi_irq.rs` (332–399). In NovaOS, `novaOS/tests/vtd_natif/reservation_activite.rs` contains `echanger` (448) and `retrait_actif_persistant` (1144). The unchanged NovaDrivers oracle is `novaOS/tests/ethernet_pci/modele.rs` (327–397, 426–437).

1. The supervisor selects the active branch before publication. After publication and programming, each operation revalidates the owner, lease, translations, held port and continuous authority. The privileged journal rejects gaps and a second outstanding operation in the same direction. The next rank uses checked addition. Zero is reserved for lifecycle commands.
2. Each direction advances independently. The slot is `(rank - 1) % 256` and the completion cursor is `rank % 256`. Complete scans distinguish never offered slots, settled slots and the single possible outstanding slot in each direction. This depends on consecutive submissions from a verified initial state. TGP descriptors, TPDs and RRDs use 16 bytes. ALX RFDs use eight bytes and the remaining 2,048 bytes of their page are checked. TGP writeback is checked before replacement. The ALX RRD is consumed and cleared only after a matching reread at RX settlement.
3. Each 2,048-byte buffer is resolved from the domain leaf for its slot. The NovaDrivers oracle uses the registered frames through represented translations. The 64-byte frames encode direction and absolute rank. The harness compares all bytes at the controller and in the buffer. The offline reader separately computes cumulative FNV-1a values at wrap boundaries. These checksums do not authenticate data.
4. The model supplies absolute completion counters and cursors. The kernel checks monotonicity, journal ranks, causes, descriptors and bytes. A visible writeback without progress is ambiguous. Old requests and duplicates cannot settle a new operation. Neither DD, RRD, the ALX consumer index nor identical bytes identify a turn. A controller without the model’s absolute counters needs independent synchronization evidence before reuse.
5. Active retirement retains the registry queue, idle and pointer checks, purges, invalidations and serialized final decision. Private cancellation and inactive retirement remain unavailable. This profile uses 256 slots, 64-byte frames and one outstanding operation per direction. The 513 exchanges are a test point. An exhausted 64-bit rank precludes further submission. The existing interrupt tracker reserves three state bits and reports an incident on overflow of its 61-bit count. Only the payload checksum deliberately wraps modulo 2⁶⁴.

## Results per family and host

| Case | TX submitted / completed / settled | RX submitted / completed / settled | Decision |
|---|---|---|---|
| First wrap | 257 / 257 / 257 | 257 / 257 / 257 | One release after 514 notices |
| Second wrap | 513 / 513 / 513 | 513 / 513 / 513 | One release after 1,026 notices |
| Asymmetric | 257 / 257 / 257 | 3 / 3 / 3 | One release after 260 notices |
| Occupied slot or apparent restoration after loss of authority | 1 / 1 / 1 | 256 / 256 / 256 | Retain before next offer |
| Old completion, premature writeback, missing observation or owner loss | 1 / 1 / 1 | 257 / 256 / 256 | Retain with one outstanding RX |
| Residual cause or missing final WAIT | 1 / 1 / 1 | 257 / 257 / 257 | Retain despite full settlement |

Ranks 255, 256, 257 and 511, 512, 513 use slots 254, 255, 0 twice. At the final RX wrap, TX still reads 513/512/512 and settles separately. One injection substitutes absolute completion 1 for 257 at the same cursor. Another restores the first receive writeback after submission 257 without controller progress. Faults were ordered. General concurrency remains untested.

The 263 TGP or 264 ALX frames, including tables, remain reserved in all eight uncertain cases. Each of three successes per family releases them once after the five queue positions 48, 80, 112, 160 and 208. Dependent readmission on retention and repeated retirement fail. The neighbor is unchanged. Owner loss is represented in the host harness.

The 44 reservation tests per ISA include 35 previous short cases and 11 new runs per family. The [reader](verifier.py) checks 78 boundary snapshots and 22 outcomes per ISA. It rejects 92 trace mutations and six provider substitutions. Preliminary builds detected a local name conflict and deprecated `fetch_update` use in the harness. The decoder now uses `retour_rx` and the harness uses a checked compare-and-exchange. Logs for attempts 1 through 5 are retained.

## Product acceptance

macOS 27.2.1, rustc 1.99.1, LLVM 23.1.1. Each ISA passed 51 VT-d tests and 55 Ethernet tests with two private cases skipped in the general run. Dedicated checks read DMAR declarations and paths. The controlled takeover test also ran separately. The 40 Dynabook and 30 MSI denials, GM107 veto, 48 selectors and 12 FR/EN pairs remain in place. Lock succession tests deliberately remove objects from disposable repositories.

[Full SHA-256 digests](produits.json). Differences count changed bytes in PT_LOAD order.

| Product | Raw hash prefix | Derived hash prefix | Bytes | Scope |
|---|---|---|---|---|
| `arm` | `36cbe68b9ae7` | `3ea09efbca78` | 0 / 0 / 0 / 0 | smp-test |
| `x86` | `800ca493a1be` | `e14c4f6e5e0d` | 0 / 0 / 5 / 0 | smp-test |
| `q35` | `f252be5d2311` | `41b6f23c2d9f` | 0 / 0 / 55 / 0 | 82574L |
| `live-admission-a8` | `ea2fd3856adf` | `3a7f375c6f85` | 0 / 0 / 5 / 0 | analysis |
| `photo-decodeurs` | `8bb6ef47d765` | `559696b97abf` | 0 / 0 / 5 / 0 | analysis |
| `modele.elf` | `4ef78eff481a` | — | 0 / 0 / 0 | identical |

Both builds used the same controlled paths. Architecture, entry point, segment attributes and executable bytes match. Three x86 source locations per product and 36 in Q35 shifted by 107 lines in `natif.rs`. The corresponding source lines match at both revisions. No residual differences were found. This does not establish universal equivalence.

Automatic stripping with `rust-objcopy` reported six SIGABRT warnings in the general log and two for NET4 with a libLLVM loading failure. Compilation and explicit `llvm-objcopy` passes succeeded. No causal link to the location changes was established. No installation or reconfiguration took place.

## Targeted guest runs

* [NET4](net4.json) uses separate ELF files. Q35 Ring 3 loads `dc4f93c04066…` derived from `d2a967604434…` and ArmVirt/GICv2 EL0 loads `af188b7a4d4e…`. Loaded differences are 0/0/5/0 and 0/0/0/0 respectively, in the same categories as the ordinary kernels. Both Arm runs keep the paired reference for the shared readers on identical binaries. Actor binaries match the references and occur once each. Per ISA, eight inhibited lots, ten active lots and 27 refusals. The guests execute processes, PORTAL and notifications with RAM devices. Of 4,104 TX and 4,044 RX commitments, 4,100 and 4,040 settle. Four debts per direction remain accounted for. Each notification reader records 8,140 collections, 37 purges and 12 duplicates.
* The Q35 emulated 82574L completes two eight-frame withdrawals with no pending loans in each of `multi-msi`, `multi-msix`, `multi-reprise` and `multi-neuf`. In `retard`, TX stays uncollected, RX remains offered without delivery, the wait is purged and readmission fails. The `sata.raw` canary uses VirtIO-blk with `sata=off` and `virtio-blk-pci,addr=06.0,drive=interne,disable-modern=on,romfile=` in `novaOS/tests/vtd_natif/banc.py`. NVMe and AHCI reads retain their PCIe lot 2 evidence only. The long suite was not requalified.
* Both ordinary kernels run `smp-test` with one vCPU and 1,000 rounds each. [Nine boots](invites.json) at 384 MiB cover the rebuilt products and the selected regression paths. They do not invoke the OEM provider. Inactive stores including PK, KEK, db and dbx were checked before and after each boot. Temporary copies were removed and the lock released.
* The 4, 16, 32, 64 and 128 GiB runs were omitted because guest page placement, address conversions and RAM-dependent sizing did not change. No memory pressure or general SMP concurrency claim. No physical menu, UTM or additional profiles were exercised.

## Retention and limits

Private archive `OS-archives/v025-rangs-oem-1211` holds inputs, refusals, host executables and compared ELF files until verified reproduction of the same products or a decision to retire the acceptance reservation. No VM disk image or temporary firmware store is retained as permanent evidence. Check repository evidence with `SHA256SUMS` and the archive with `MANIFESTE` and `FIN.sha256`. [Offline recipe](reproduire.md).

| Open function | Dependency and required evidence |
|---|---|
| Guest OEM owner | Connect an actual holder and PORTAL to this persistent path. Trace death, wakeup, revocation, notices, collection and accounting for the same lot. |
| Origin of protection | Establish continuous protection from first exposure, an active title, authenticated binding of 16-byte and 32-byte identities and per-boot D1–D5 or M1–M5 evidence. |
| Hardware transport and reuse | Observe family-specific progress and synchronization before reuse with admitted port, MAC/PHY access, routing, agents, neighbor and rights. |
| Retirement after physical traffic | Independently confirm idle state, pointers, queues, causes, purges and invalidations before release on each authorized machine. |

These frames establish no performance result, full protocol qualification, wire delivery or physical drain. MSI 3/4 remains unexplained. Death after TX consumption before DD and pre-existing DMA or IRQ completing after sealing remain untested. A8 stays closed, v0.25.0 stays open and physical mandate 3 has not started.
