# Ethernet v0.25.0 · Executed OVMF handoff

[Français](README.md) · [Measurements](mesures.json) · [Replay](reproduire.md) · [Platform decisions](plateformes.md) · [Sources](references.md)

**Two closed guards and four expected refusals in six Q35 x64 boots at 384 MiB with no NIC.** OVMF runs two real lab drivers. After EFI exit the linked NovaKernel consumer runs privileged and checks a closed RAM guard. Execution ends there. Standalone kernel boot with device transfer, network traffic and physical DMA continuity remain unproven. A8 stays closed and v0.25.0 open.

## Measured revisions

| Repository | Commit | Scope |
|---|---|---|
| NovaOS | `97c4006fab37ed66eff582da926129fb88190e3d` | [Harness](../../../tests/efi_cooperation), regressions and two locks |
| NovaKernel | `ccd2d20b7d363c9298a47f24ea80fe9200d0226b` | Single-use RAM evidence checked against ordered keys, hashes, outcomes and one final notification in this profile |
| NovaDrivers | `37907fdeb4781d5cc3971580b7fd35d9f7acc920` | Full private TGP/ALX reply checked before IRQ acknowledgement and credit return |

Bases 0b440f17, f7f3c5a3 and bc1e1d82 remain ancestors. Seven other locks, cold and dormant paths and public ABI are unchanged. The reporting tip adds review material only.

## Execution

OVMF loads and starts two resident driver PEs from measured buffers. Parent, binding and loaded-image handles, extent and three callback addresses are checked. Input hashes do not authenticate relocated code or firmware. Synthetic controllers use private protocols. The bus creates the target and its driver creates a terminal child. Actual BY_DRIVER and BY_CHILD_CONTROLLER opens, both images and both Block I/O handle relations are reread around a single targeted disconnect. The external reader checks the graph, raw maps and boundaries using guest observations.

| Case | Observation | Decision |
|---|---|---|
| 0 | Child and manager stopped, direct exit | Closed guard, 11 model steps |
| 1 | Child gone, Stop(0) returns DEVICE_ERROR, dispatcher returns NOT_FOUND. Management and auxiliary opens remain | Refuse before exit |
| 2 | Both stops and disconnect succeed, auxiliary BY_DRIVER open persists | Refuse before exit |
| 3 | Page allocation invalidates key, INVALID_PARAMETER without final notification, fresh map and key succeed | Closed guard, 11 steps |
| 4 | After stale key, injected RAM neighbour route loss is restored but latched | No second attempt |
| 5 | Actual exit after retry, first hash deliberately changed in the comparison copy | Refuse before consumption |

Only GetMemoryMap and ExitBootServices are retried. Success checks CPL0, null BootServices and one exit notification. The EFI witness page remains allocated and intact through each verdict, covered as EfiLoaderData in every available map. No free or reuse, no survival claim beyond VM lifetime. The virtual read-only disk hash is checked before and after each boot. Matching opens at sampled boundaries cannot exclude all intervening transactions.

Freeze, bounded agents, domains, routing, storage reservation, five outstanding debts and DMA/IRQ invalidation are **models**. Deterministic settlement assumes the closed model. Monitoring spans represented transitions only. No real early protection sensor, VT-d programming or Live authority. The linked consumer shares the trust boundary. Producer and comparison record share a transport. Disagreement detection cannot authenticate a hostile source.

## Regressions and limits

- The first run at 4dd5c152 with Drivers 7ea11fa2 hit a Python module collision and a reader expectation confusing callback and dispatcher statuses. Six retained traces were reread separately. The current reader loads by path and checks both statuses. All six boots were repeated with the page witness, callback returns and post-exit checks. Counts are separate.
- The initial 7ea11fa2 unchanged-echo check caused a Q35 panic at TGP case 4, exit 12 instead of 0. The private peer swaps stations and transforms the last 38 bytes. Both families now require that reply, generation, sequence, descriptors and cause before acknowledgement. Regression tests cover sequences 1/255/256/257, a raw echo and each independently altered byte. This rule only applies to the private exchange.
- Separate 384 MiB Q35 Ring 3 and ArmVirt/GICv2 EL0 runs each exercised four TGP and five ALX cycles, 18 processes, two returns and seven retentions. All 1,771 BAIL lines match the prior witness per ISA. Thirty altered traces rejected per ISA. Controller behaviour remains modelled. No integrated EFI-to-transmission run.
- Per native Darwin ARM64 and Rosetta x86_64 run, 44 tests, eight passive replay tests, two private tests exercised separately with their inputs, five reply tests and 51 VT-d tests. Focused replay overlaps these counts. Models cover 384 MiB and 4/16/32/64/128 GiB. Larger guests were omitted because bounded handoff and message validation leave RAM-dependent allocation and translation unchanged. EFI x64 only. UTM, Live, boot menus, hardware and 82574L replay were outside scope.
- Nine common tests, two successor chains, nine ABI checks, 48 selectors and five record checks. EFI line omissions and two status substitutions are synthetic reader negatives. Historical LLVM stripping and Python deprecation warnings retained. Measured binaries actually ran.
- Lab limits are one child, two agents, one CPU, two attempts, 512 KiB map, 4 MiB non-recycling arena, 32 block handles and 16 opens per protocol. Exhaustion, mismatch or overflow preclude success. Kernel history uses the inventory budget and refuses reservation failure. Review sizing and concurrency from verified inventory before expanding the profile. No configurable grant of rights.

No firmware, policy, remote reference or 33bfa7c6 freeze change. Await review.

## Reading the evidence

At the measured revision 257 omitted lines and two status substitutions were rejected. Case 3 used keys 2232 then 2233 in this boot only. Accepted guards traversed 43 and 44 logical intervals. Each VM checked its own witness page at sampled boundaries. Two Block I/O handles need not denote two disks. The second campaign fixes two reader errors introduced in 4dd5c152. EFI and full isolated driver campaigns are separate. Multiple bindings, concurrent reconnection, hidden agents and continuous observation of all writes remain outside scope.

The two Q35 campaign types use separate locked inactive copies. Six handoff scenarios share one copy. Originals and protected databases were checked and copies removed. Private evidence retains the first run and counterexamples. No physical medium was prepared.
