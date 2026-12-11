# v0.25.0 · Guest process holding the OEM lease on Q35

11 December 2026 · [Français](README.md) · [Recipe](reproduire.md) · [Six OEM runs](resultats.json) · [NET4 regression](net4.json)

**The Ring 3 driver used the same kernel-owned lease from ring programming to retirement.** Both controller families completed a 64-byte TX/RX exchange and returned the resources once. When the supervisor killed the driver with an outstanding RX loan, the kernel retained the pages, tables and IRQ index. The test ran inside Q35 using a RAM controller. Physical Ethernet admission remains closed.

## Provenance and execution

| Repository | Starting revision | Tested revision |
|---|---|---|
| NovaOS | `23562191f54f198de794dce376d9dbfd0864b03f` | `57ad0e6eca9bd0fb18dbbf95b9eff5a6badb1bef` |
| NovaKernel | `62e8dc4c498f5fa09706b10ba62edcb6f3523b57` | `b875773a98f89410f4a0f82b3e9fa98a225d428d` |
| NovaDrivers | `08cd874e0e1d09a7bddf27edc492485c585638a8` | `6c4c30c88b3c60188f9d1cdad379912e702d40a3` |
| NovaNet | `2ec802c3eac30bafda509eaa32a383b2714567de` | Unchanged |

All nine component locks were checked. Only the Kernel and Drivers locks changed. The assembly receipt is `d0a2311294a0f2cfe4bba38ef5d2bfe00d4dba8e3fff9cdae786391e3b97e61d`. The external launcher frozen for these runs is `e20249629eb29db9a75b460a844d5866a9ab2a3336d64180c45e5a7a4c36cadf`. The version in `63e0d29da7bb50d206d083192110eef8f0fc2a90` removes one trailing newline. The offline check verifies the exact difference and the results of all six runs.

The supervisor creates the real child process and SEND capability. The model requires an empty production `UNITES` registry, obtains frames from the guest allocator, and installs a separate synthetic neighbour. The kernel reserves the lot, binds its receipt to the child in `Domain.oem` and publishes it through `Detention::avec_activite`. The child is pinned by a strong reference. Its PID and capability come from the scheduler.

NovaDrivers creates the canonical ten-register plan in Ring 3. PORTAL copies the complete 128-byte request under the scheduler guard. Only owned bytes, protected identity and a strong pin cross the boundary. The kernel takes the same receipt from the occupied deposit and revalidates the title at each transition. It validates again before copying the response and consuming the single-use authority to arm. No IPC wait occurs under the unit lock.

The RAM controller reads the descriptors and buffers mapped by the registered lot. TX and RX have separate submissions, notices, completion checks and settlements. The driver checks every byte of the reply, including the swapped MAC addresses and the changed final byte. Card registers and notices are represented. No Ethernet IRQ or RECEIVE wake-up is claimed. The guest exercises rank 1 and one operation per direction. The 257- and 513-rank results remain historical host tests.

The model consumes invalidation commands written by production code. It checks bounds, both command words, DID, SID or interrupt index, the WAIT destination and sequence. Two groups are consumed during publication and three during retirement. A missing final acknowledgement prevents release even when both traffic accounts are settled. The shared unit service pages remain pinned for the lifetime of the guest instance.

## Results

All six boots used Q35 x86_64 TCG, 384 MiB, one vCPU, no NIC and a VirtIO-blk boot device. Counts are **submitted / completion collected / settled**.

| Scenario | TX | RX | Terminal outcome |
|---|---|---|---|
| TGP nominal | 1/1/1 | 1/1/1 | 258 data pages and five tables released once. Context and route removed. |
| ALX nominal | 1/1/1 | 1/1/1 | 259 data pages and five tables released once. IRQ index freed. |
| TGP process killed | 1/1/1 | 1/0/0 | Exit 125. All 258 pages, five tables and IRQ index retained. |
| ALX process killed | 1/1/1 | 1/0/0 | Exit 125. All 259 pages, five tables and IRQ index retained. |
| ALX title revoked after the plan reply | 0/0/0 | 0/0/0 | No arming. All 259 pages and five tables retained. |
| TGP final WAIT withheld | 1/1/1 | 1/1/1 | Context and route removed. WAIT read 0, expected 5. All 258 pages, five tables and IRQ index retained. |

In the two death scenarios, the synchronous model had already written the receive data. The driver had yet to collect the completion or settle the loan. Reopening failed in all four retention scenarios. A second Ring 3 process and a request carrying an altered incarnation were rejected before effect. A duplicate TX settlement and a second nominal retirement were rejected. The synthetic neighbour's sentinel, context and route survived every run. The seven offline trace mutations exercise only the reader.

## Regression, executable differences and limits

* Each host ISA (Darwin ARM64 and x86_64 through Rosetta) ran 44 reservation tests and 55 Ethernet tests. The two tests needing private inputs were exercised separately. The stored passive reports reproduce 40 Dynabook refusals, 30 MSI refusals and the GM107 veto. The registry still has 48 ABI selectors.
* Builds combining OEM RAM with Arm, Live A8 admission, the decoder diagnostic, native Q35 VT-d or NET4 were rejected. Four model markers and the inspected provider symbols were absent from both ordinary kernels. Those kernels were compiled and examined only.
* NET4 ran on its own Q35 Ring 3 and ArmVirt/GICv2 EL0 binaries at 384 MiB. On each ISA, the scenarios submitted 4,104 TX and 4,044 RX operations, settled 4,100 and 4,040 respectively, and retained four debts per direction in the expected cases. This is separate from the OEM trials.
* At matched NET4 build paths, each actor has 37 changed bytes in source-line records. The remaining loaded kernel differences are 815 bytes of source-line records on Arm and 826 on x86. Executable segments match the previous witness. Across different build paths, the first ordinary-kernel comparison showed 244,591 and 341,957 changed read-only bytes, mostly within twelve embedded executables on each architecture. Building the verified starting revision at the candidate's paths left only 77 and 86 changed bytes in source locations, all referring to unchanged source text. These observations do not establish equivalence for untested scenarios.
* The first candidate `98f986de07e86031e9fa43afe12f1d70fa475910` failed compilation because its final ledger check compared a triple against a pair. The measured candidate checks all three counters. The initial failure is retained. Automatic `rust-objcopy` reported SIGABRT with a missing libLLVM. The build completed and explicit `llvm-objcopy` produced the measured boot ELF. The controlled assembler also rejected a request to use current locks for the older revision. The valid starting assembly was used for the matched-path comparison.
* No additional memory sizes, memory pressure, SMP, physical networking, protocol suite or benchmark was exercised on the OEM route. No new 82574L or autonomous NVMe/AHCI result is claimed. Historical MSI 3/4 and the two late hardware windows remain open.

Physical admission still requires continuous protection from first exposure, an active title and an authenticated 16/32-byte identity binding for each platform. Actual MAC/PHY transport, authenticated completion attribution, interrupt delivery and post-traffic DMA/IRQ drainage with storage preserved remain unverified. A8 stays closed. Version 0.25.0 remains open. No physical mandate has been started.

## Retention and bench state

The private archive `OS-archives/v025-titulaire-invite-1211` occupies 63.1 MiB. All 165 manifest entries were rechecked before removing temporary outputs. The manifest SHA-256 is `add70516b5e0c7ea1e3f96d57689da63a50a4fbccaea1ffce3bcf2847ac2b9d0`. See [the ELF comparison](reception.json) for the loaded-byte counts. The archive retains the original failures and cleanup receipt.

The estimate was 5 GiB and the last measured combined temporary footprint was 3.95 GiB. Free space was initially 314.26 GiB, reached a sampled minimum of 310.15 GiB and was 312.14 GiB after cleanup. OS-build returned to its original 4.38 GiB. All eight boots have firmware receipts. No VM, firmware copy or held lock remains. Both build directories were removed after consumer, link and image dependency checks. Suspended work was preserved.

One development effort used one checkout per repository. Local branch counts for NovaOS, NovaKernel, NovaDrivers and NovaNet were 2, 2, 2 and 1. Cached remote counts excluding HEAD were 1, 1, 1 and 0, without a network refresh. There were no worktree additions or removals. The 120-minute budget includes approximately 69 minutes previously spent on the two host increments.
