# v0.25.0 · Verified copper link before OEM arming

**12 December 2026. All 30 final Q35 scenarios passed.** The TGP and ALX Ring 3 drivers obtained the broker’s link observation on the programmed lease, proposed its resolution and received the MAC configuration response before the single arming decision. Each family exchanged the two variable-length IPv4 frames and released the lease once. The controller, link and guard were represented in RAM. [French report](README.md) · [Per-scenario evidence and SHA-256](resultats.json) · [Reproduction](reproduire.md)

## Implementation

Previously operation 5 armed the model after copying the ring-programming response. The driver subsequently set fixed favourable link values. The sequence first appears in NovaKernel `b875773a` and NovaDrivers `6c4c30c8`.

1. The broker checks the caller, SEND capability and incarnation. Operation 5 programs the ten ring words, verifies readbacks and captures the link epoch and original sample on the same persistent Port. In the 128-byte reply the epoch occupies bytes 32..40, the represented PHY identity 40..44 and thirteen little-endian words 44..96. The model remains unarmed.
2. The source reads identity words 2/3, BMSR twice, words 0/4/5/9/10, TGP STATUS or ALX word 17, then repeats the identity reads and takes one final BMSR sample. The first status consumes a latched loss. The second reports current status. An ordered loss and recovery between resolution and final status yields hexadecimal `0/24/0` and advances the source epoch from 1 to 3.
3. The Ring 3 Port checks the binding and absence of prior traffic. Its initial observation shares the interpretation used by `phy::negocie` and `Cycle::sonder_negocie`. The driver proposes epoch, speed and duplex in bytes 32..43 of private operation 6. The broker checks its original sample independently. **Only 1000 Mbit/s full duplex is admitted by this profile.** A valid 100 Mbit/s resolution remains supported by the general interpreter.
4. The broker writes and reads back the non-activating family fields. TGP writes 0x8000 under mask 0x8000 at +0x5008, 0x04000000 at +0x0100 and 0x000400f8 at +0x0400, with IMS masked. ALX writes 0x00201ce0 under mask 0x0630fcef at +0x1480. The queues, RX/TX and DMA remain closed, with INTx masked. Preparation issues no doorbell.
5. Successful response copy precedes a new check of holder, lease, epoch, closure and register fields. The scheduler guard serializes closure with the single RAM arming decision under UNITES in this uniprocessor profile. The generic `Geste::Armer` path refuses this branch. IPC waits and user copies occur outside UNITES.

## Qualification

| Final Q35 profiles, 384 MiB and one vCPU | Observed outcome |
|---|---|
| Variable frames and the 64-byte witness, both families | Four unique releases. The IPv4 TX lengths were 47 and 157 useful bytes. The first occupied 60 bytes after zero padding. Outstanding pages reached zero and the neighbour remained intact. |
| Ten pre-arm refusals per family | Missing final status, unsupported 100 Mbit/s mode, contradictory driver proposal, corrupt readback, injected copy failure, loss and restoration, inconsistent resolution, post-copy loss, post-copy closure, final latched loss. Zero arms and zero TX/RX submissions. |
| Insufficient RX capacity, inconsistent length and holder death with RX due | Six post-arm retentions, with independent TX/RX accounting. |
| All refusals | Twenty-six retained leases with 258 TGP or 259 ALX pages and five tables each. Dependent readmission was denied. |

Darwin ARM64 and x86_64 under Rosetta each passed 56 tests. Two tests per host require private platform inventory and were skipped. The legacy copper path exercises the shared negotiation through actual Q35 Ring 3 and ArmVirt/GICv2 EL0 code. Each boot at 384 MiB checked nine cycles, 18 processes, two releases, seven retentions and 30 rejected trace alterations. Both used distinct binaries from the OEM profile. All nine pins were verified, with 48 ABI selectors.

No allocator, address conversion or ring layout changed. The 4/16/32/64/128 GiB points and 257/513-frame runs retain their historical scope. The 82574L, NVMe/AHCI, full boot menu, physical diagnostics and DHCP were outside this replay. Q35 boot storage used VirtIO-blk.

## Evidence and resources

About 32 active minutes of the 120-minute allowance. Free space measured 304.40 GiB at entry, 300.10 GiB at the lowest sample and 303.78 GiB after cleanup. The two build directories occupied 3.70 GiB combined at the highest sample. After checking dependencies, open files, 337 surrounding QCOW images and links, both directories were removed. OS-build returned to its original 4,589,980 KiB. Original firmware digests matched, the bank and shared lock were released.

The private archive retains 416 verified files, about 55 MiB, without boot images. Manifest SHA-256 is `7a2486f014b82755a6f200bcb3735a7c8bf431844c9a41d11b7fcd7fa2849a56`. The intermediate manifest detected two additional disk-measurement lines. Its prefix and all other entries were verified before cleanup and the final manifest was read back. The historical verifier requires its frozen reader. A separate comparison reproduced all ten historical verdicts.

One development effort used the existing branch in NovaOS, NovaKernel and NovaDrivers, each with two local branches and one worktree. NovaNet retained one local branch and one worktree. Cached remote-tracking ref counts were 1/1/1/0 respectively. No remote refresh, publication or merge occurred.

## Provenance and remaining scope

Measured NovaOS `271b0522d2089b8ed78a3dbebd3898f25b774c58`, NovaKernel `d2bed1728ac64de550e3fda9e54b7a66b78f787d`, NovaDrivers `623aa23274634f0c746f048121b37cbb0dbe33de`, NovaNet `2ec802c3eac30bafda509eaa32a383b2714567de`.

The first OEM build at `73de7d26` failed to import FRAME. The fix shares the existing wire definition. All 28 intermediate Q35 scenarios at `589ba40c` passed with reader `3ee8e964`. That RAM source, introduced at `73de7d26`, computed the final BMSR before sampling resolution and reused the initial identity. The corrected order and the latched-status regression were exercised on the final candidate. The historical rust-objcopy library lookup warning is recorded separately from successful compilation and explicit llvm-objcopy stripping.

The remaining Dynabook dependencies include continuous initial guard, UEFI handoff, BAR ownership, exclusion of persistent agents and NVMe continuity. The MSI additionally requires bidirectional DMI/PEG and local routing, GM107 separation, SATA preservation and verified MSI delivery and purge. Each PC needs its own native provider, observed link modes and real idle/drain evidence. The 70 refusals, GM107 veto, historical MSI 3/4 uncertainty and two unexercised late windows stand. A8 is closed, v0.25.0 remains open. [Exit assessment](../v025-identification-phy/bilan-sortie.en.md) · [Family references](../v025-producteur/sources.md) · [Platform references](../v025-obstacles/sources.md)
