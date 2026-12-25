# v0.25 · Link loss after arming an Ethernet lease

**12 December 2026 · Q35 x86_64, 384 MiB, one vCPU, TGP and ALX.** The first observed loss permanently blocked new submissions on the affected lease. After a confirmed teardown a second Ring 3 driver exchanged frames in the same boot. With an outstanding RX loan the kernel cancelled the wait and kept the resources. The private `ethernet-oem-ram` profile covers 1,000 Mbit/s full duplex. The guest ran the processes and IPC and owned the pages and domain registry. The NIC, link, protection authority and network invalidation responses were represented in RAM.

[Bilingual procedure](reproduire.md) · [Results and SHA-256 digests](resultats.json) · [French report](README.md)

## Code and evidence

[Pre-arm validation](../v025-lien-oem/README.en.md) originated in NovaOS `73de7d26ea1351b27c3e3148c1527dfa5024424a`. On baseline `480f77be51a529ca015135815d07f55f416b75b0`, `Regie::armer_modele` called `Dialogue::consomme`. Later calls to `verifier_activite` checked authority continuity, the resource view, programming, counters and arm state. They did not read link status again.

- In [lien_oem.rs](../../../tests/vtd_natif/lien_oem.rs), `Detention::operation_lien` checks the published view and journal, then calls `Dialogue::suivre` before an active operation or wait check. The model samples the first, current and final BMSR words in order. The broker checks both PHY identifiers and uses `Instantane::interpreter` for the allowed resolution. Even a low first reading followed by two `0x24` readings sets the irreversible `Perdue` state. The injection counter has no role in this decision. An incomplete or contradictory observation after exposure requires retention.
- Following an observed loss with no debt the only permitted next action is closure through the active teardown path. It still requires idle, purge, pointer neutralisation, sealing and invalidation evidence. Outstanding debt prevents release. The NovaDrivers actor in `novaOS/user/ethernet-pci/acteur.rs` issues the rejected requests and checks their results and the RECEIVE status.
- In NovaKernel `novaOS/kernel/src/sched/process/ipc/thread_probe.rs` the supervisor checks deferred delivery in a loop with `sleep(1)` between passes and a limit of `480 × HZ` ticks. It observes `Blocked(Ipc(cookie))` under Core, pins the owner and samples outside Core. There is no IPC wait under UNITES. Before delivery or closure it checks the title, root, endpoint, generations, lease and wait again. The actor uses the existing `TIMEOUT=250` bound. Cancellation occurs before expiry. The launcher's short-case timeout is 150 seconds.
- In [invite_oem.rs](../../../tests/vtd_natif/invite_oem.rs), `libre_apres_rendu` and `reattribuer` permit succession only after actual RAM domain release. The supervisor must collect the old Child and establish that the deposit, roots, deliveries and waits are gone. Under UNITES it checks the original identity, released resources, queue position and WAIT 5. The same link source survives. Both lease generation numbers advance with overflow checks. `installer` still requires an empty registry. The same queue advances from byte 208 to 416 with absolute sequence numbers 6 through 10. Two five-command sequences are a test limit. A third assignment is refused.

## Candidate 2 observations

Every row ran on both families. The boot device here is VirtIO-blk. The RAM neighbour is checked separately against its witness page, context, DID and route.

| Case | Observation and decision per family |
|---|---|
| `perte-active` | After a settled pair, loss injected before the second TX. Hex BMSR readings `0/0/0`, then `0/24/24`, then `24/24/24`. Two TX requests, one RX offer and one notification request refused. One release for this lease. Same boot and unit, PID 1 then 4, generations and lease epochs 1 then 2. Stale SEND/RECEIVE, identity and notification rejected. Empty new endpoint, new programming and link check at source epoch 3, one arm, two settled pairs and one release for the new lease. |
| `perte-breve` | Both transitions injected before the second submission. The initial low word of `0/24/24` was sufficient. Four refusals and a confirmed release. |
| `perte-due` | Loss after the real thread blocked in RECEIVE and before deferred RX delivery. Wait cancelled, thread ready, driver confirmed `CANCELLED`, no pending bits. Submitted, completed and settled TX counts were `1/1/1` and RX counts were `1/0/0`. The RX cause supplied no credit. Retained at sequence 2 with context and route present. |
| `suivi-incomplet` | The final BMSR sample was missing, encoded as `ffffffff`. Even with one settled pair the lot was retained before a second submission. |
| `perte-wait` | The first lease was released. After two pairs on the second lease, the previous response 5 replaced the required 10. Retained at `Retrait(DmaAvant)` even though the context and route were removed. |
| `trames`, `mort-trames`, `wait-avis`, `ferme-avis` | Two unicast IPv4 pairs and release in the nominal case. Retention on driver death, missing last WAIT or closure before delivery. |

The variable frames occupy 60 and 157 bytes in the model. The first request contains 47 useful bytes and 13 zeroes. The [reader](../../../tests/vtd_natif/oem_avis_q35.py) checks data, collection digests and accounting. Each retention preserves 258 TGP pages or 259 ALX pages, five tables and index 6 with vector 86. Readmission is rejected. First and last frame addresses differ between reservations. No inference about individual frame reuse is needed.

Observation is tied to active operations and the supervisor's deferred delivery check. It does not cover arbitrary sleeping threads with no pending delivery. Loss with no observable low sample can go unnoticed. Several interruptions can produce the same sampled state. The laboratory imposes event order. It measures neither physical latency nor general SMP behaviour.

## Acceptance and provenance

| Candidat / Candidate | NovaOS | NovaKernel | NovaDrivers |
|---|---|---|---|
| 1 | `ecc7040c3ad8521973f8e0b95732f507236fb33c` | `5b30c587059b496db58bd8f453d69708d4e3f775` | `a5aef7de207ccf3a7bcd1805c27b6e4aceb0e57e` |
| 2 | `060cb05d2be7d3dd13b3ac04f99fe5239a183d21` | `66c4b910e1679df8a330f41092d2c07b024ad9dd` | `4feabb25744863fe227baf87d0b1dba310f74f05` |

NovaNet `2ec802c3eac30bafda509eaa32a383b2714567de`. Both assemblies passed the nine lock checks. The reporting commit only adds the validation directory.

- **Candidate 1.** 14 boots, 16 leases, eight releases and eight retentions. NovaKernel `5b30c58` sampled link status on blocked waits only in scenario 25. This left other deferred deliveries without this check. These first 14 results remain tied to that implementation.
- **Candidate 2.** NovaKernel `66c4b91` samples every deferred delivery in the standalone profile and checks the same wait cookie on reacquiring Core. 18 boots, 22 leases, ten releases and twelve retentions. The two offline readers rejected 32 and 52 altered copies respectively. These mutations test trace validation. Guest scenarios establish kernel behaviour.
- **Hybrid controls.** The shared wait check changed. Both nominal cases ran on separate candidate 2 products with the earlier actor pinned by their contract. One NVMe/TGP VM and one AHCI/ALX VM issued three 512-byte reads each, checking commands and data for LBAs 13, 13 and 14. The last read was submitted after teardown started. The kernel received the QMP measurement before releasing the network resources. No additional write or FLUSH occurred. The emulated storage kept its own lease. The ten [previous hybrid veto tests](../v025-voisin-autonome/README.en.md) remain historical. Link loss and driver succession are scoped to the standalone profile.
- **Hosts.** Darwin ARM64 and Rosetta x86_64 passed 59 tests each. Two private-input tests were skipped per ISA, covering passive reports and private statements. Five ABI checks and two selection tests passed. Host tests exercise shared primitives. The new process path ran in the guest.
- **Diagnostics.** The `rust-objcopy` debug stripping step warned of SIGABRT with missing `@rpath/libLLVM.dylib`. Compilation succeeded and a separate explicit `llvm-objcopy --strip-all` pass produced the measured ELF files. The firmware reader's `pkg_resources` deprecation warning was retained. No installation or claim of binary equivalence.
- **Sampling.** All VMs used 384 MiB. No new address conversion or increase in simultaneously held pages. The 4, 16, 32, 64 and 128 GiB points and memory pressure were omitted. Physical profiles, ArmVirt, 82574L and general boot entries do not run this private x86 path. The earlier 513 exchanges and other hybrid variants remain at their original revisions. Lease and delivery boundaries changed. Ring arithmetic and storage veto logic are unchanged.

## Four-block closure matrix

[Existing criteria](../v025-pcie-voisins/roadmap.md) and [initial evidence](../v025-quatre-blocs/README.en.md).

| Block | Established | Software still needed | Missing physical evidence and next decisive action |
|---|---|---|---|
| Admission and handoff | Reservation, process ownership, release and succession in one boot with generation checks in RAM. | Supply UEFI handoff and an active title from an authenticated origin including the 16/32-byte identity binding. | Establish DMA/IRQ protection from first exposure, exclusive BAR use and agent control on both PCs. Also document alias and GM107 exclusion on MSI. |
| MAC/PHY | Intercepted Port plan readbacks, host PHY identification 2/3 and represented link checks before and after arm. A recovered link keeps the old lease closed. | Connect authorised observations and active transport per family, required resolutions and link change handling. | Verify SWFLAG and end of TGP effects on Dynabook, loaded image and masked INTx on MSI ALX. Then qualify transitions and protocols on each authorised platform. |
| Interrupts | Intercepted TGP ICR and ALX W1C. Actual guest IPC, cancellation and stale notification rejection. | Connect the native source, mask and route to synchronisation, owner notification and purge. Reassertions of the same bit can remain indistinguishable. | Establish causes and end of delivery per family. Keep emulated 82574L results separate. MSI 3/4, death between TX consumption and DD, and older DMA/IRQ after sealing remain open. |
| Teardown and neighbour | Release after link loss with a settled ledger and confirmed teardown. Retention for debt, uncertainty or stale WAIT. Separate NVMe and AHCI emulation checks. | Feed the terminator admitted evidence of NIC idle, drainage and the designated storage neighbour. | Establish targeted shutdown, invalidations and NVMe continuity on Dynabook or SATA on MSI. The hybrid tests do not establish use of a shared physical unit. |

## Laboratory and retention

34 sequential boots, with PK, KEK, db and dbx checks before and after each boot. Originals unchanged, copies removed and lock released. The private archive `v025-perte-active-1212` holds the logs, measured executables, receipts and negative cases. After checking 294 evidence files, readers and dependencies, the build directory and its 38 temporary image files were removed. The `lsof` warning was confined to a separate SMB mount.

Free space was 299.77 GiB at entry, 297.11 GiB at the lowest sample and 299.54 GiB after cleanup. The measured build peak was 2.44 GiB against an estimate below 8 GiB. OS-build returned to 4.38 GiB. OS-archives totals 133.64 GiB including about 48 MiB for this work. Existing holdings exceed the initial 100 GiB archive target. Review dependencies before any removals at the next archive review.

One task on `codex/ethernet-pcie-v025`. NovaOS, NovaKernel, NovaDrivers and NovaNet have 2/2/2/1 local branches, one checkout each and 1/1/1/0 locally tracked remote branches excluding HEAD. The historical repository retains 67 local branches, 47 remote references excluding HEAD and 11 worktrees including suspended tasks outside scope. No GitHub contact. The 40 Dynabook and 30 MSI refusals, GM107 veto, 48 selectors and `33bfa7c6` freeze remain. A8 closed, v0.25 open. Physical mandate 3 has not started.

**Cumulative budget** · About 128/180 active minutes including 30 for this complement after the previous 98 minutes. No follow-up mandate started.
