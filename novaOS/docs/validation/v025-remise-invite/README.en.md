# Ethernet v0.25.0 · Lab EFI handoff to a real guest holder

[Français](README.md) · [FR/EN procedure](reproduire.md) · [Results and SHA-256](resultats.json)

**Q35, 12–13 December 2026.** The same closed guest image ran 26 times. Only the two nominal cases remained eligible on return to the repository. All 26 receipts stayed in custody. The network allocation had no published DMA context or IRQ route, activation, traffic or release. Both physical platforms remain ineligible.

## What connects the evidence

1. **Boot.** In the private `ethernet-oem-ferme-ram` profile, the BSP prepares both designations in one `boot_id` initialization. Two words from the normal x86 source form the short identity and the prefix of the longer one. Two further bounded draws supply the suffix. A missing suffix leaves the short identity available. The BSP publishes the epoch once. An atomic operation takes the long identity once. The logs expose neither identity nor their hashes. The shared prefix satisfies `Inventaire::partage`. A separate evidence item is mandatory.
2. **Holder.** The [supervisor](../../../tests/vtd_natif/titulaire_ferme.rs) creates a real `Child`. The [actor](../../../tests/vtd_natif/acteur_remise_invitee.rs) reads CS, checks its PID via a system call and sees RECEIVE denied on its SEND root. `Domain::titre_prive` checks the node, root, owner, SEND-only rights and endpoint in the capability table. The actor yields a bounded number of times while waiting to exit. It provides no authoritative identity.
3. **Reservation.** The [registry](../../../tests/vtd_natif/registre_ferme.rs) reserves once in `UNITES`. `confier_oem` records this exact `RecuPrive` in `Domain.oem`. `controler_remise_oem` reuses `conduire_oem`. Under Core, ownership moves out while the slot remains occupied. A nested request cannot take it. After receipt validation, the [lab source](../../../tests/vtd_natif/remise_invitee.rs) exercises the cooperation producer, single consumption and matching of the lease and mappings.
4. **Transfer.** The [projection](../../../tests/vtd_natif/projection_fermee.rs) supplies a synthetic PI/GCD manager and final map. Unit registers come from the reservation. Modeled page addresses index a RAM bus. Passive reads use a kernel scratch page with no physical BAR access. Child freeze, lifetime, map, MAC title and closed-domain checks remain mandatory. `verifier_remise_fermee` concludes under UNITES without taking Core, allocating, waiting or calling the producer again.
5. **Decision and return.** The technical check under UNITES consumes the evidence. After release, the kernel checks the receipt again and validates the full SEND title, live process and slot under Core. `Remise → Examine` serializes the decision. Final receipt and holder checks can still reject the result. The supervisor tracks continuity through return. The slot ends in `Conserve` even on success. No reusable authorization escapes. This profile excludes `installer_oem` and the active campaign at compile time.
6. **Independent checks.** Instrumentation refuses and counts attempted context or route writes for SID 8. The registry check covers every reserved page, five tables, raw context and route entries, sequences and the synthetic neighbor at SID 24, DID 3, including its memory sentinel. After child collection, a different process with a fresh capability cannot use either designation to resume. Settlement returns nothing.

Boot service history, the two EFI attempts, agent exclusion and continuity remain modeled. OVMF boots the guest. **The evidence originates inside the guest kernel.** This does not establish an authenticated firmware handoff, platform identity, pre-BSP protection or actual NVMe or AHCI reads.

## Closed-domain matrix

Both **TGP/I219 and ALX/E2400** run each case with one x86_64 ELF. Each case boots separately. The three counts refer to modeled EFI operations, recovery steps and logical intervals.

| Case per family | EFI / recovery / intervals | Decision | Eligible on return |
|---|---|---|---|
| `ok` | 8 / 11 / 46 | Yes | Yes |
| `emission`, `incomplete` | 0 / 0 / 0 | No | No |
| `prefixe` (last byte changed), `sans` (missing evidence), `enfant`, `epoque` | 8 / 0 / 5 | No | No |
| `titre` (expired PI title), `garde` (latched discontinuity) | 8 / 11 / 44 | No | No |
| `sortie-avant`, `retrait-avant` | 8 / 11 / 46 | No | No |
| `sortie-retour`, `retrait-retour` | 8 / 11 / 46 | Yes | No |

Each boot sees PID 1 followed by PID 2, two distinct keys, incarnation 1, epoch 1, synthetic unit `0xfed91000`, SID 8, DID 1, reserved index 6 and vector 86. TGP retains 258 pages and ALX 259, each with five tables and sequence 0. Checks cover origin reuse, reissuance of the evidence item on the nominal path, receipt reuse and the second process. The reserved index has no published route.

The supervisor orders the “avant” injection after the technical check and before the serialized decision. “Retour” occurs after that decision and before final validation. Actual PROCESS_EXIT or withdrawal of the SEND root via `Domain::close` occurs on one CPU. Revoking descendants alone would leave the root valid. This covers ordered events, with no claim about spontaneous races or SMP. The supervisor logs `FERME preuve` after the “avant” injection.

## Other checks and limits

- A **separate product** ran four active `mix-tt/rr` controls. Each released once after settling 26 TX and 21 RX operations and five modeled invalidations. Four `mix-due/sans` controls retained resources. Submission, completion and settlement were TX 0/0/0 and RX 1/0/0 for the former, TX 1/0/0 and RX 1/1/1 for the latter. [Earlier scope](../v025-capture-mixte/README.en.md). No traffic result belongs to the closed profile.
- Per host ISA, 5 normal and 6 private boot tests, 62 reservation tests, 51 unit tests, 33 path tests, 69 offline tests, two separate private checks and 9 platform-record tests. The host continuity suite exercised 38 cases per family, 152 total. Intermediate agent projections separately covered 72 slot cases and 28 handoff cases. See the [procedure](reproduire.md).
- Both offline readings agree. Each checks 4,640 closed-series mutations and 749 active-control mutations. All 13 incompatible builds were rejected, including both complete hybrid profiles. The 48 selectors and nine component locks were checked. Ordinary, native VT-d Q35, Live and diagnostic products were built and inspected with no physical execution.
- All 34 boots used Q35 with 384 MiB, one CPU, VirtIO-blk and no external NIC. The check works on the existing reservation with no change in memory sizing policy. The 4, 16, 32, 64 and 128 GiB points, ArmVirt, other menus, NET4 and 82574L were omitted. The new profile excludes AArch64. Dispatch, custody and projection changes are private. Normal boot identity ran on both hosts and in active OEM controls. The [six prior EFI witnesses](../v025-remise-fermee/README.en.md) retain their original revision. No general binary equivalence is inferred. Historical MSI 3/4, invisible same-bit reassertion and physical drain remain open.

## Physical admission remains closed

| Platform and offline rejection | Potential local work | First missing external evidence and subsequent checks |
|---|---|---|
| Dynabook Tecra A50-J, TGP 00:1f.6, 40 denials | Match the targeted PI/GCD transfer and child handoff to continuity measurements on the shared unit with NVMe 58:00.0. | Platform firmware and an authenticated early monitor must establish protection of bus masters before any exposure. The manager must prove exclusive child transfer and its lifetime. ME/SMM, Runtime, wake, SWFLAG and NVMe continuity still require evidence. |
| MSI GE62 6QC, ALX 03:00.0, 30 denials, GM107 veto | Check aliases and both directions of local, DMI and PEG routes separately from AHCI 00:17.0 custody. | The same initial protection is required for this boot. The platform integrator and silicon supplier must establish routes and exclusion of other agents. GPU 01:00.0 non-interference, masked INTx and AHCI continuity remain outstanding. |

**Proposed next local step.** Carry a lab record created before ExitBootServices into the kernel of that same boot. Reuse the [EFI/NVS handoff mechanisms](../v025-voisin-autonome/README.en.md) with separate network and storage identities. Agree on the binding between that record, its final map, single use, BSP initialization and the future holder. Test substitution, foreign-boot and replay rejection before publication. An earlier producer cannot know the future PID or page allocation. Authenticated 16/32-byte binding and real protection remain missing. A8 stays closed, v0.25.0 open and physical mandate 3 unstarted.
