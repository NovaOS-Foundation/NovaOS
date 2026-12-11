# v0.25.0 — Conditional publication of a reserved Ethernet resource set

11 December 2026 · [Français](README.md) · [Recipe](reproduire.md) · [Results and hashes](resultats.json)

**Function 2 remains partial.** Following [reservation](../v025-reservation-oem/README.en.md) and [kernel custody](../v025-titulaire-oem/README.en.md), the supervisor has a private transition that publishes DMA contexts and then the remapped interrupt route. The host tests execute this code against a represented unit. Production has no issuer of the required authority. No guest or physical PC published this OEM resource set.

## Authority and ordering

NovaKernel under `novaOS/kernel/src`, revision `0ba3c14ae30ef643833912215eaeffddab92cc09`.

1. In `sched/process/ipc/mod.rs`, `depot_prive::publier_oem` requires interrupts enabled, a kernel child and its channel. The deposit checks the capability-derived title. The slot stays occupied while the supervisor holds the receipt on its stack in `Verification`. Exclusive mutable borrows cover the authority and the resource set through return. An unrelated child or a repeated request cannot take the receipt.
2. In `hardware/physical_dma/natif.rs`, `reservation::Recu::publier` obtains the pinned aliases before locking UNITES. The reservation profile admits only the target RID. Under UNITES the kernel checks the token, boot, owner, incarnation, epoch, PCI and unit identities, DID, tables, mappings and permissions of every page. The reserved 0x56 vector must be unique, the index unclaimed by peers within the unit's 256 entries and the destination allowed. These limits follow the existing profile. No quota changed.
3. `Publication<K>` extends `port_oem::retrait::Autorite`. The provider must pin authenticated provenance, the link between the 16-byte boot identity and 32-byte handoff, continuous protection and explicit permission to publish this exact set. Protected handoff vetoes still apply. Matching fields, a receipt, passive authority and a verifier response cannot establish these obligations. The kernel selects the phase, supplies the key, resource set, channel, target, destination and ordered mappings, then checks the stable, nonzero, nonwrapping BAR interval, target, IRQ readiness and guard. The seal is private. Its alias exists only for tests.
4. The scheduler guard is released before UNITES. Provider checks under UNITES must be bounded and cannot allocate, perform IPC or take locks. Only the kernel briefly takes the scheduler guard to check the process, address space and title. After the second reservation check, entering `Exposition` serializes closure **before** the first possible write. If closure won, the deposit regains the receipt and attempts verified private cancellation. An authority refusal alone leaves the reservation private. A table mismatch requires retention.
5. The domain stays quarantined during writes. `publier_contextes` publishes the context and invalidates context and IOTLB entries. `publier_route` writes the IRTE and invalidates the interrupt cache. Each stage waits for its own WAIT, reads back the unit and checks authority and holder before proceeding. Any subsequent uncertainty retains the resources, including after process exit. No destructor frees frames. On success the OEM marker persists. `chercher` denies legacy access and closure retains the set. Active OEM teardown is still missing. A modeled route does not establish IRQ delivery.

## Host results

Darwin ARM64 and x86_64 under Rosetta, per architecture. The harness compiles the supplier's native module and deposit body, adapts ten target guards in the deposit and adds a test-only cancellation probe. Processes, scheduler, allocator, service writes, WAIT completions and authority are modeled. Closure follows a controlled ordering without concurrent threads racing. Tests execute the production checks, writes and readbacks.

| Per-family case | Observation | Accounting |
|---|---|---|
| Missing authority, unrelated child, veto, wrong boot, epoch, incarnation, owner, last page, IRQ state, key, alias or destination | No service writes, repeated refusal, stale request denied after closure | Verified cancellation returns 263 TGP or 264 ALX frames |
| Death injected during verification | Closure before exposure, zero writes | Same single return |
| Last private table altered | No context published, retention from first check | Zero returned |
| Veto, missing WAIT, corrupted readback or closure at context command | Context present, no route, tail 48 bytes | Zero returned |
| Same four failures at route command | Context and route present, tail 80 bytes | Zero returned |
| All three checks grant | Two fresh WAITs, context and route read back, engines off, closure after publication | Zero returned pending active teardown |

Each terminal case retains 258 or 259 data and ring pages plus five table frames. The harness checks SID 8, DID 1, index 6 writes, accounting and the neighbour's context, route and data at SID 24, DID 3, index 5. It retries publication, direct private cancellation, reopening and closed teardown. A non-test build rejects access to the seal and alias (E0603, E0405). The E0502 borrow conflict is also checked.

## Regression scope

* Per host ISA, 31 reservation and dependency tests including four new test functions, 51 VT-d, 32 passive and 55 ordinary Ethernet tests. The targeted `prise_sous_remise` replay is already in the 55. The two private-input cases run separately through DMAR and route readers. All nine locks checked, only NovaKernel changed. Both successor chain tests, 48 selectors, 12 FR/EN sheet pairs, 40 Dynabook refusals, 30 MSI refusals and the GM107 veto are preserved.
* Two NET4 boots at 384 MiB exercise the shared deposit signals. Q35 Ring 3 and ArmVirt/GICv2 EL0 run real processes and PORTAL with laboratory resources. Per ISA, close, normal exit, forced death and revocation return 2,076 frames in total. Two injected guard losses retain 519. Ten other cycles per ISA each cover 410 TX and 404 RX with the software peer, IPv4/IPv6, DHCP, DNS, UDP and TCP. The reader matches dialogue hashes between architectures. For each trace, 793 NET4, 30 isolation, 54 page and 20 notification mutations rejected offline.
* Three further Q35 boots at 384 MiB check the changed domain lookup with the emulated 82574L and SATA witness. Both nominal cases retire eight frames twice, with eight common frames for `multi-reprise` and eight fresh frames for `multi-neuf`. In `retard`, one pending wait purged, one debt outstanding, zero returned, eight frames retained and readmission denied. Inactive copies removed under lock and trust databases checked for each boot.
* No new placement, allocator or RAM-size-dependent address arithmetic. The 4, 16, 32, 64 and 128 GiB points were omitted. No pressure measurement. The independent NVMe/AHCI relay in `main.rs` and `hardware/mod.rs::relais` follows a closed EFI set and exits without using the changed deposit or domain lookup. Those path sources match the baseline. Its evidence remains historical and is not attributed to the new binaries. No physical menu runs.

## Outstanding work

1. **Authority.** Supply continuous protection, an authenticated boot identity link and explicit publication permission. A8 keeps `relever_avec_titre(None)` before the first MAC access.
2. **Resources.** The private transition is tested. Invocation under genuine authority, observation on an admitted unit and active teardown remain missing.
3. **Transport.** Family plans exist. Active MAC/PHY access and OEM queue arming are absent.
4. **Acknowledgements.** Produce genuine ordered observations of quiescence, DMA drainage and IRQ synchronization.
5. **Driver.** Closure is ordered against publication. Active waits, notifications, loans and revocation still need integration.
6. **End-to-end.** No-transmit takeover and return, then an actual exchange, still require integration and separate authorization.

[Platform requirements](../v025-garanties-admission/README.md). Dynabook requires initial protection, BAR exclusivity, control of persistent agents and handoff preserving NVMe, MAC/PHY quiescence and SWFLAG. MSI requires its own protection, bidirectional paths including GM107, exclusivity, SATA preservation, ALX quiescence and MSI delivery and purge with INTx masked. MSI 3/4 remains unexplained. Death between TX consumption and DD and an old DMA/IRQ completing in hardware after sealing remain untested. A8 closed, v0.25.0 open. Mandate 3 has not started.
