# Ethernet v0.25.0 · Shared VT-d unit and retirement of both profiles

9 December 2026 · [Français](README.md) · [Replay](reproduire.md) · [Sources and platform decisions](sources.md) · [Measurements](comparaison.json)

**Laboratory result.** TGP and ALX run an active cycle in RAM alongside a storage neighbour and return their pages when all model evidence agrees. All 23 uncertain cases retain the entire allocation. No Live producer, hardware right or ABI change. Both machines remain inadmissible. A8 stays closed, the `33bfa7c6` freeze holds and v0.25.0 remains open.

| Dépôt / Repository | Départ / Base | Révision mesurée / Measured revision |
|---|---|---|
| NovaKernel | `fd043c839b93e6e72fb49a10debaedeb1570f267` | `38c001d2d3db05d49c94d2759288833feabf6e62` |
| NovaDrivers | `9f176eb7f2eeb5cd2a23f44b211a7cbfd9980934` | `3878789b0908c81b759bf161f6fef67705a563bc` |
| NovaOS, hôtes / hosts | `6cda3bc2772daa295dd3c20ea44956afb6bc5a21` | `b0080c1f146d59e39e6b71f25dd52f8ae3bf1db1` |
| NovaOS, invité / guest | `b0080c1f146d59e39e6b71f25dd52f8ae3bf1db1` | `5fcbe637374a6b8bffc4d00e7d46bbe4f5ec6b6d` |

| Verrou / Lock | SHA-256 | Imports | Notices |
|---|---|---:|---:|
| [Kernel](../../../../components/novakernel.lock.json) | `028abde1b033b57544d41b67d2830b470292cfe4b40bfbd8f8d88230e2a0407a` | 252 | 9 |
| [Drivers](../../../../components/novadrivers.lock.json) | `89379e5aff4f483a81b5de35b272bc9f96c996801d155e2460508697df93ed08` | 165 | 1 |

## Ownership

- **VT-d unit, NovaKernel.** In `diagnostic-5u/remise_plateforme.rs`, the additional handover origin retains a translated active root, service tables, neighbouring domains, routes and reservations. It checks ranges and required identity mappings for RMRRs. No global unit shutdown. Cold and dormant paths retain their checks.
- **PCI group.** The conservative profile requires a single target with no alias or reservation on that target. Bridges require individual evidence. Neighbour aliases are tracked. GPUs and opaque functions remain vetoes. Group tests also cover bridges, reservations, routes and conflicts. The common positive model invents a NIC and SATA on one unit. It represents neither motherboard.
- **Lease.** The borrowed authority binds boot, generation, holder, incarnation, SID, domain, BAR, interrupt destination and pages. The guard checks declared assets and a contiguous journal from the first page through EFI retries, final map, overlap and kernel ownership. Each observation extends the exact prefix up to its boundary. Checks cover the eleven closed handover stages. Discontinuity after reservation, ambiguity or abandonment require target isolation. Uncertain resources remain held.
- **Trust boundary.** The simulated producer supplies the clock, exhaustive inventory, evidence identifiers for DMA, IRQ, PCI and agents, exclusion and persistent incident reporting. The consumer checks relationships. Authenticity and absence of interference between observations remain assumptions. The [bench](../../../tests/ethernet_pci/partage.rs) connects both authorities. These values establish no physical entitlement.
- **Bounds.** Four translation levels, 48-bit IOVAs, 4 KiB pages and a 256-entry interrupt table define the profile. A provisional logical budget of 1 MiB divided by interval size limits the journal. Missing coverage or allocation fails closed. Prefix comparisons and overlap checks grow with history and population. Before widening support, measure that cost, qualify authenticated incremental continuity and review other geometries. No machine capacity ceiling was measured.

## Queues and return

NovaDrivers owns the private user driver contract. `domaine.rs` enumerates and checks the full map. `port.rs` tracks phase, link, TX/RX sequences, pending cause and acknowledgement order. Each queue has 256 positions. Two sets of 128 pages hold 2,048-byte buffers, TX read and RX write from the device perspective.

| Profile | Rings and TX evidence | Model cause handling | Total |
|---|---|---|---:|
| I219-V13 TGP | Two mixed pages, DD on the expected descriptor | ICR read | 258 pages |
| Killer E2400 ALX | Two read pages, one write return page, consumer index and serial | MAC W1C and PHY acknowledgement for link | 259 pages |

NVM stays read-only. Link drops, a send is refused and link returns. A cause alone returns no TX credit. During simulated activity INTx stays masked and MSI and MSI-X stay disabled. The bench polls causes. No TGP or ALX interrupt was delivered. PHY evidence is modelled.

The privileged broker in `physical_dma/port_oem.rs` connects the simulated cycle to existing retirement. It checks command state, boundaries, CPU revocation, masking, profile idle, draining, IRQ and DMA invalidations, sealing and RX loans. TGP return includes SWFLAG. Nominal success removes target translations and settles the last loan. A second return fails. Uncertain custody precludes claiming hardware shutdown even when the model cleared the command. No implicit restart.

## New qualification

- At a constant path the baseline passed 32 Ethernet tests per host. The candidate passed 34, plus 46 VT-d tests and 2 standalone IRQ tracking tests on each of native Darwin ARM64 and x86_64 under Rosetta. Counts overlap.
- Within the four filtered retirement tests, **35 sharing cases per host** agreed. Twelve nominal cases cover two profiles and six page placements at 384 MiB and 4, 16, 32, 64 and 128 GiB. A sparse RAM bus translates addresses. Each success matches 257 TX/RX pairs of 1,514 bytes across wrap and checks the neighbour entry, its witness page and the internal witness. Peer and translations are simulated. No hardware table walk or capacity measurement.
- At 384 MiB, eleven incidents per profile plus missing ALX PHY acknowledgement retain all 258 or 259 pages respectively. Cases cover the journal, neighbour, command, order, route, outstanding traffic, loan, timeout, generation, post-seal incident and outstanding TX. Further tests reject inconsistent geometry and causes.
- Successor locks checked from their ancestors, seven other locks unchanged. Six historical Kernel checks, two chain tests and nine common tests passed. Private index of 865 paths, nine ABI checks, 257 functions, 17 domains, **48 selectors**, twelve FR/EN pairs and five sheet checks. NovaSDK and NovaNet unchanged.
- Offline builds cover x86_64 and AArch64 kernels, passive x86 profiles `photo-decodeurs` and `live-admission-a8`, Q35 kernel and guest model. The first four retain identical loaded segments, entry point and stripped products against baseline. Only ARM also retains identical raw bytes among those four. Q35 and model differ. Six internal `rust-objcopy` strip failures per revision due to missing LLVM library remain recorded. The recipe's explicit `llvm-objcopy` pass succeeds. VT-d library built for both bare and UEFI targets on both ISAs. Bare Ethernet libraries built on both ISAs at the guest revision.
- **Q35 execution, 82574L only.** The second measured commit adds an explicit reader profile and its test. Both layouts were disassembled. The 88 bytes covering both observed calls agree. Driver digests differ. Crossed profiles are rejected. Bench, lock and reader checks passed. Five boots at 384 MiB with an isolated local peer. MSI incarnations report 2/2 then 4/4 guest IRQs/remaps. The earlier 3/4 remains unexplained. MSI-X reports 4/4 each with drain counts 2 then 4. Fault and driver loss retain 6 and 8 frames. Unexpected IRQ ends in the expected terminal refusal without WAIT page matching in that case. The other four permit that comparison. Thirteen separate trace mutations were rejected. A single inactive store copy was checked under lock before and after each boot, including protected databases and allowed changes. The copy was removed and the original rechecked.
- **Not run.** The standalone model ELF was only built because its historical recipe exports a different revision. No ArmVirt, UTM, physical boot, menu test or guest at 4 through 128 GiB. New placement is in the sparse bench and the four system products above keep their loaded segments. The Q35 regression profile is fixed. Earlier qualifications retain their scope. Applicable boot checks and physical validations remain prerequisites for integration.

## Corrections and limits

1. Bench `88899c7a` incorrectly expected sharing alone to fail cold admission. `3d605018` distinguishes the accepted independent neighbour from its identity reservation rejected on the cold path. Historical contract unchanged.
2. The first guard in `945ace1` could reread the same boundary. `38c001d` requires progress, checks destination through drain and exercises replay before and after handover.
3. Bus `6587e1f` conflated recoverable pending drainage and permanent loss of custody. Historical test failure reproduced on intermediate candidate `b3443641`, 33/34 on ARM64. `3878789` and `b0080c1f` separate terminal isolation, preserve the recoverable case and reject late release after custody loss.

The measured revisions differ only in the Q35 Python reader and its test. This directory adds the report, measurements and replay. Reuse is limited to identical inputs. Local checksums are unsigned.

The next decision concerns an independent producer of bounded evidence and more representative laboratory populations. [Separate obstacles on both machines](sources.md) still preclude active testing.
