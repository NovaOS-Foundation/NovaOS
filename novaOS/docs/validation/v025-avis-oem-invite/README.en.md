# Notifications and sustained exchanges for the guest OEM driver

**Result.** The NovaDrivers Ring 3 process receives IPC notifications and harvests descriptors from the kernel-held OEM lot on Q35. TGP and ALX each completed separate 257-pair and 513-pair runs with the same lot, port, owner incarnation and single arming throughout each run. Each 513-pair run settled 513 TX credits and 513 RX loans. The successful withdrawal returned the pages and tables once. [Scenario results and hashes](resultats.json)

## Execution boundary

The private x86_64 `ethernet-oem-ram` profile executes the guest process, PORTAL, RECEIVE, scheduler, guest allocator and domain registry. The supervisor issues a RECEIVE root to the driver. RAM models the Ethernet controller, interrupt causes, authority and invalidation queue. Q35 runs one vCPU with 384 MiB, `-nic none`, `sata=off` and a VirtIO-blk boot disk. Platform custody, physical IRQ delivery and physical drainage remain open.

## Delivery, harvesting and closure

1. The kernel copies the request under the scheduler guard, checks the pinned SEND title and invokes the deposit outside that guard. The privileged `Geste::Avis` checks the journal rank, controller progress, family cause and slot in the held lot.
2. Under the scheduler guard, the kernel checks the live child, owner incarnation, lot, RECEIVE root, endpoint generations and rights immediately before `add_notification`. Closure and delivery use the same guard. The one available delivery slot rejects duplicates. A distinct second notification gets `WOULD_BLOCK` before its controller cause is consumed and can be retried.
3. The Ring 3 driver checks the received message type, cause and fields. It then uses PORTAL to harvest and settle each direction separately. Sampled harvests record PID, absolute rank, ring index and a cumulative hash of the 64 bytes read back. The offline reader computes expected bytes independently. For even RX ranks the model peer replies from its copy of the preceding transmission, including rank information. It can therefore deliver RX before the current TX is harvested while respecting the lifetime of the earlier TX buffer.
4. The deferred test holds the first RX notification until the recipient thread enters `Blocked(Ipc(cookie))`. The supervisor observes the transition to `Ready`. The harness controls the delay. On owner loss the kernel removes the pending delivery and bits and cancels any corresponding wait. Resources with outstanding obligations remain in the registry.

## Candidate scenarios

Each row ran on both families in a fresh boot. Each triplet counts submitted, harvested and settled operations.

| Scenario per family | Sent / harvested | Final TX and RX accounts | Outcome |
|---|---:|---|---|
| Two pairs, alternate completion order | 4 / 4 | 2/2/2 each | Single return |
| 257 pairs | 514 / 514 | 257/257/257 each | Single return |
| 513 pairs | 1,026 / 1,026 | 513/513/513 each | Single return |
| Actual driver death with RX notification posted | 2 / 1 | TX 1/1/1, RX 1/0/0 | Pending bit purged, lot retained |
| SEND root closed while blocked in RECEIVE | 1 / 1 | TX 1/1/1, RX 1/0/0 | Wait cancelled, deferred delivery refused, lot retained |
| Final model WAIT withheld | 4 / 4 | 2/2/2 each | Lot retained despite balanced accounts |

The short runs show TX 1/1/1 alongside RX 1/0/0 and then RX 2/2/2 alongside TX 2/1/1. Ranks 255/256/257 and 511/512/513 use indices 254/255/0. ALX RFD memory stride is 8 bytes, ALX TPD/RRD and TGP descriptor strides are 16. The driver also retries an earlier rank after wraparound. Rank attribution comes from the model and journal. Its physical provenance on either PC remains unproven.

The profile exercised stale incarnation before programming and with a valid notification pending, mismatched cause, duplicate delivery, attempted harvest before RECEIVE and double settlement. Following death or revocation, a new process tried the old PORTAL and RECEIVE keys, and observed an empty new RECEIVE root. Re-admission against retained resources was refused. Both families preserved the adjacent domain. Retention covers 258 TGP pages or 259 ALX pages plus five tables. [Reproduction and negative reader tests](reproduire.md)

## Revisions and acceptance, 11 December 2026

| Repository | Baseline | Measured candidate |
|---|---|---|
| NovaOS | `c214ef46074af8c79126725d4b61853f44751af3` | `541c327e5a266657b5876a679c9452d8ca53045f` |
| NovaKernel | `b875773a98f89410f4a0f82b3e9fa98a225d428d` | `9220036063b7c05c51b8509900f963bfd0416747` |
| NovaDrivers | `6c4c30c88b3c60188f9d1cdad379912e702d40a3` | `d4d1337c67f1bef9391eb79dc14abc6b75c081e5` |
| NovaNet | `2ec802c3eac30bafda509eaa32a383b2714567de` | `2ec802c3eac30bafda509eaa32a383b2714567de` |

Only the NovaKernel and NovaDrivers locks changed. All nine locks and the assembly were verified. The delivery tip adds reports, results and the offline reader. [Rapport français](README.md)

| Product or test bed | Execution and scope |
|---|---|
| OEM Q35, `qa2` and `qa3` | 12 runs listed above plus the six previous OEM regression cases on the same raw kernel, loaded kernel and actor ELFs. The 12 preliminary `qa1` runs belong to a different revision. |
| NET4 Q35 Ring 3 and ArmVirt/GICv2 EL0 | One 384 MiB boot per ISA with dedicated NET4 executables. Each trace records 8,140 harvests and ten wakeups. The four readers rejected 793, 30, 54 and 20 offline mutations per ISA. The OEM reader separately rejected nine mutations. [NET4 receipts](net4.json) |
| Darwin ARM64 and x86_64 Rosetta | Per ISA, 44 reservation tests, an expected E0502 compile-time refusal, and 55 ordinary Ethernet tests. The separate acquisition and DMAR replay harnesses also exercised the two specialized tests. |
| Ordinary kernels and profile exclusions | Both ordinary kernels built and analyzed. Five incompatible feature combinations rejected. The ordinary products contain none of the checked private provider symbols or markers. Physical diagnostics, the 82574L and autonomous NVMe/AHCI reads retain their historical evidence only. |

**ELF comparison.** The initial cross-path comparison left 458,055 loaded bytes unclassified on x86_64 and 409,857 on Arm. A fresh baseline build used its own versioned assembler and nine locks under the same toolchain, options and build paths as the candidate. In this controlled pair, all 64 differing loaded bytes on x86_64 and all 59 on Arm map to diagnostic source locations in `.rodata`. The segment layouts and code match. The raw binaries have different hashes. All 855 differing loaded bytes in the NET4 Q35 kernel and 848 in the Arm kernel map to diagnostic locations, including 53 in each embedded actor. The OEM binaries contain functional changes and were booted. [Binary acceptance and full hashes](reception.json)

**Incidents.** The intermediate build failed because `Geste::Avis` shadowed a private structure. The final kernel distinguishes their names. An initial negative reader check matched two lines. Its mutation now targets the intended RX settlement. The requested pause interrupted the Arm offline readers after normal VM shutdown. All 304 paused-manifest entries were verified before completing both sets of readers in fresh output directories. No guest reboot was needed. The assembler correctly refused to build the baseline with another revision’s assembly code. The comparison used the matching assembler and locks from a separate local checkout.

**Limits.** The 384 MiB profile exercises delivery and ring wraparound. It preserves the previous capacities and address conversions. The 4, 16, 32, 64 and 128 GiB points, memory pressure, performance and SMP were not exercised in this acceptance. The route evidence retains 40 Dynabook and 30 MSI refusals plus the GM107 veto. The ABI checks counted 257 functions, 17 domains, 48 selectors and 12 paired FR/EN records. The historical MSI 3/4 observation, driver death between TX consumption and DD, and earlier DMA or IRQ completing after sealing remain open. The new process used different root and endpoint slots in all four purge checks.

Both PCs still require an applicable producer of initial continuous protection and active authority, authenticated binding between the 16- and 32-byte boot identities, the MAC/PHY transport and its observations, and platform-specific interrupt and DMA routing and drain evidence. The physical mandate awaits separate authorization. A8 closed, v0.25.0 open.

## Evidence and closure

The private archive `OS-archives/v025-avis-oem-1211` holds the `qa1`, `qa2`, `qa3` and NET4 traces, measured ELFs, launcher hashes, refusals and before/after receipts. `MANIFESTE` covers 342 pre-cleanup files. `FIN.sha256` also binds the final checks. Original firmware hashes match, temporary copies were removed and the QEMU lock is free.

Automatic debug stripping with `rust-objcopy` issued SIGABRT because the LLVM library could not be located. Compilation completed. The Q35 launcher used its explicit `llvm-objcopy --strip-all` step to produce the loaded image. Comparisons use the preserved artifacts. During development, automatic review declined a proposed whole-file rewrite of the kernel source. That command was abandoned.

The three private build directories were removed after archived copies and dependencies were checked. Two cleanup attempts stopped before removal, first on a changed SMB warning from `lsof`, then on transient nonempty output. The final check confirmed the separate filesystem and the absence of readers. Free space was 312.03 GiB at the start, 303.28 GiB immediately before cleanup, and 305.50 GiB just afterwards. The three directories accounted for roughly 5.41 GiB, and the archive for about 77 MiB. Total remaining `OS-build` usage was 4.38 GiB.

One development effort across the four tracked repositories. NovaOS, NovaKernel and NovaDrivers each have two local branches and one worktree. NovaNet has one local branch and one worktree. Cached remote branch counts are 1/1/1/0 respectively. No live GitHub count was taken. Suspended work and freeze `33bfa7c6` were preserved. Approximately 45 active minutes of 120, excluding the pause, including approximately 33 before the pause.
