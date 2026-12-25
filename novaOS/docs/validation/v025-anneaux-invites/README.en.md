# Ethernet v0.25.0 · Guest ring programming

10 December 2026 · [Français](README.md) · [Recipe](reproduire.md) · [Results](resultats.json)

**Exit criterion advanced.** At the [baseline](../v025-raccord-famille/README.en.md) only the host exercised the full programming sequence. The isolated driver now submits ten words over PORTAL. The guest broker runs the same validator on both ISAs. Traffic uses the addresses read back. Close checks outstanding work and determines whether the frame may be released. Platform evidence and physical operations under lease remain open.

| Dépôt / Repository | Base | Mesure / Measured |
|---|---|---|
| NovaOS | `c029cd5c7742dff407860d1ec83d7532d41c97d3` | `1bd33d4189aa1f8608e046cd0ec7b4b6a614a380` |
| NovaKernel | `c05bd53625aeaa4c105df13bcbb33488677d3a75` | `d029d9da121fd9a48b459d91e6b0f387e899865c` |
| NovaDrivers | `e4f86417a1c883184ce6ae2ea537f3563861a077` | `a06e57caa4de18776c406208b76339e7399a2721` |
| NovaNet | `2ec802c3eac30bafda509eaa32a383b2714567de` | = |

SHA-256 · Foundation · `032bca010b6a244d9cdc0405100bb2b21336fe979a80b09e9bf362c172d386b1`

Only the Kernel and Drivers locks advance. Subsequent documentation and evidence readers leave guest inputs unchanged. Paths below are relative to novaOS in the assembled tree.

## Authority and execution

- The port supplies the plan in `user/ethernet-pci/acteur.rs`. The driver requires an identical 128-byte reply. In `kernel/src/sched/process/ipc/thread_probe.rs` the broker checks identity, SEND capability, node, incarnation, role, state and caller memory. The domain lock serializes the decision. After validating the holder the broker marks the lease uncertain before attempting programming. Only full readback and successful reply copy allow arming.
- In the kernel’s `hardware/physical_dma/suivi_irq.rs`, `files::anneaux::programmer` checks the entire batch against privileged bases, geometry, bounds and guard. It reads back each store and then the whole set. TGP uses ten words. ALX checks nine and requires the latched image after the pulse. The host retains its own privileged checks. Arm shares the computation and sequence without importing physical x86 access. The historical BAIL control remains separate.
- Processes, address spaces, capabilities, calls, copies and the private 4 KiB frame execute in the guest. `Banque` models translations, registers, mask and causes, bound to generation, channel, frame and family. IOVAs 0x1000/2000 and 0x3000 (ALX returns) are local to each bank. Resolution checks direction, unique page, permissions and offset across 256 slots of 16 bytes. One exchange can be outstanding. Only the current slot per queue is materialized. The peer produces completions. The ALX TX consumer is separate from the read-only submission. Payload uses the private frame. This model establishes no physical VT-d table, full DMA ring page or NIC interrupt.
- After exit and revocation, `Suivi::sceller` requires closure, mask, routes, no pending cause, fragment, debt or occupied slot, and a reconciled journal. It disarms the model. A proven balance removes model mappings before clearing and returning the frame. Otherwise the lease and frame stay private through shutdown. Stale requests are rejected in the current holder’s context. No capability transfer or concurrent holders. Restart checks separation from retained frames. No claim that a particular returned page was reallocated.

## Observations and negative controls

Serial evidence correlates PIDs, generation, stores, reads, latch, order and bytes of the first pair, then ranks 256 and 257. The historical oracle reconstructs the dialogue at all three processes and checks balances. The extra 384 UDP repetitions per direction are checked by cumulative digest and counts. Each armed generation settles 410 TX and 404 RX, 71,434 and 71,066 bytes, exercising Ethernet, IPv4/IPv6, DHCPv4/v6, DNS A/AAAA, ICMP, UDP and TCP. The peer is software. NET3/4 use `-nic none`.

| Generations | Evidence and decision |
|---|---|
| 10–19 NET4 | Six releases. Four imposed driver exits with one TX and one RX loan outstanding (12, 13, 16, 17). Four distinct restarts (14, 15, 18, 19). |
| 20–21 | Model guard absent, zero stores. |
| 22–23 | Driver corrupts the final wire word in the lab. Zero stores. |
| 24–25 | Guard lost after the third store. Two reads. |
| 26–27 | Second read unavailable. Stop after two stores. |
| 28–29 | A previously checked word drifts at the fifth store. Second pass detects it before any ALX latch. |
| 30–31 | Broker suppresses the reply before copy. Driver receives an error. This injection says nothing about real transport loss. |
| 32–33 | Residual cause injected after programming. No arming. |
| 34 | ALX latch missing despite pulse. INTx remains masked in the model. |

Pairs alternate TGP then ALX. Each of the fifteen failed attempts uses three processes. The station is denied as a third party. The driver presents a stale generation and then its current plan. A second local submission is prohibited and two PORTAL retries return revoked. Each failure retains exactly one frame and two allocations, accounting for heap pages. Earlier frames remain distinct and witness bytes are checked. The fifteen terminal NET4 slots match the fifteen injections after ordinary runs. None is available for ordinary admission. Further admission fails. This test bound changes only if the case list changes. No uncertain resource funds a restart.

## Qualification at the measured revision

| Profile per ISA | Memory | Decisions per boot | Offline mutations rejected |
|---|---|---|---|
| NET4, Q35 Ring 3 then ArmVirt/GICv2 EL0 | 384 MiB then 4 GiB | 10 traffic generations, 6 releases, 4 losses with debt, 15 terminal refusals | 783 NET4, 30 isolation, 22 programming, 10 ordering |
| NET3, same ISAs | 384 MiB | 4 traffic generations, 2 releases, 2 retained without forced termination | 166 NET3, 30 isolation, 11 programming, 4 ordering |

Six measured boots. In total, 48 traffic generations, 28 releases, 20 retained with debts including 16 forced exits, and 60 retained programming refusals. Each boot reproduces the historical digest of 1,771 BAIL lines for its architecture. Guest execution uses architecture interrupts separately from modeled NIC causes. The minimum exercises reservation and retention. A second placement exercises NET4 at 4 GiB. No changes to the memory translator, general allocator or high address handling. The 16/32/64/128 GiB points were omitted for this connection. No memory pressure or performance claim.

On Darwin ARM64 and x86_64 under Rosetta, 54 tests passed per ISA and both private inputs were then exercised separately. Readers matched 36 programming cases, 76 short retirements and 103 historical cases. The two lock chain tests reject a removed fixture blob among other controls. The corresponding Git diagnostics are expected. The 9 + 5 registry checks cover 900 paths, 257 functions, 17 domains, 48 selectors and 12 FR/EN pairs. All 70 PCIe refusals are unchanged. The standalone broker build was checked separately.

[Comparison](comparaison.json) with baseline. For both default kernels, generic Q35 and both passive profiles, executable segments match. Stripped differences are confined to source positions shifted by six lines in the IPC module. The small standalone model is identical. Dedicated witness kernels also have matching executable segments, but their images differ and this narrow explanation does not cover all embedded data. Those witnesses were rerun. Compiler warnings remain, including two lab re-exports unused in some profiles.

[Witness replays](temoins.json) at 384 MiB. Eight conforming scenarios each for NVMe and AHCI, covering nominal read, error, missing IRQ, timeout, interruption, inconsistent content and two EFI refusals. The emulated 82574L ran twelve scenarios with 30 rejected trace mutations. The long sequence reconciled 611 local TX, 608 deliveries and 319 RX against captures. The three delivery losses do not cancel local TX credit. This emulated card’s IRQs do not qualify either physical NIC.

Procedure incident. After producing the 82574L evidence, zsh exited with a syntax error at the end of the script. An SPDX line had been added while the runner was reading it. The final check was repeated separately, the results reconstructed identically and the stores verified. The delivered recipe loads the verified main command into memory, checks its manifest before and after and includes a synthetic regression. This runner was tested separately. VMs used the original scripts. No VM rerun solely for this launcher change.

Three NET4 prechecks on both ISAs preceded measurement. They remain attributed to intermediate assemblies. The first launch was rejected before boot because the directory name was wrong. The required path was restored. An Arm read started before copying completed was repeated on the closed log. The initial comparison reader incorrectly expected all dedicated witness differences to be line positions. Comparison and replay are separate. None of these preparation errors counts as a guest result. No reproduced functional regression or established first faulty commit.

A local fixture reproduced the zsh read offset issue without a VM. Trace checks correlate evidence within one lab. They provide no independent observation of the physical machines.

Prechecks in order · `55e3a4206f1a041c837cf14106e300d94b4037c9` · `4a37f8d7bd7333044a4b2f3f4de0f7400f455f73` · `f1993d876d1d9bf5b995f3316819dbb742a09d42`

## Remaining physical work

[Platform requirements](../v025-retrait-court/plateformes.md) remain open. Dynabook needs initial protection, PI/GCD ownership and BAR exclusivity, persistent agent control, handoff and NVMe continuity, MAC/PHY idle and SWFLAG. MSI needs initial protection and handoff, bidirectional DMI/PEG paths and GM107 non-interference, SATA continuity, MSI delivery and drain with INTx masked, and ALX idle. Bind privileged observations and actually admitted resources, then separately authorize and qualify acquisition, exchange and release per machine. The two late windows (death between TX consumption and DD, old DMA or IRQ completing after sealing) remain unexercised in hardware. MSI 3/4 is unexplained. No rights, menu, public ABI or QEMU model changes. A8 closed, v0.25.0 open.
