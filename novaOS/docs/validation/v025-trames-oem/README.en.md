# Variable-length IPv4 frames under an OEM lease

**11 December 2026 · Partial acceptance.** Kernel frame-length checks and family descriptors passed on Darwin ARM64 and x86_64 under Rosetta. The NovaNet encoder produced the expected bytes in both directions. The Q35 kernel and Ring 3 actor built successfully. No Q35 scenario ran with these binaries. Guest delivery, independent settlement and release remain open. [Rapport français](README.md) · [Reproduction](reproduire.md)

## Private format

The supervisor selects the variant before admitting the holder in `ethernet-oem-ram`. Legacy profiles keep their 128-byte envelope and 64-byte data field. The new envelope starts at an eight-byte-aligned address. Bytes 4..6 and 6..8 are little-endian u16 fields. Byte counts are exact. Each direction allows one outstanding operation.

| Operation | Fields on entry | Extent and effect |
|---|---|---|
| TX submission (1) | Payload length 14–1514, zero | Exactly 128 + payload length. The kernel checks the user range, captures the payload once under the process guard, and submits that snapshot. Submitted length is at least 60 bytes. Padding bytes are zero. |
| RX loan (1) | Zero, zero | 128 bytes. The kernel obtains loan size and permissions from the leased slot. |
| Observe TX/RX (3) | Zero, output capacity 1–1514 | Exactly 128 + capacity. The kernel returns the useful and observed lengths and copies only the verified span. The return value includes the 128-byte header. Output capacity does not extend the loan. |
| Other supported operations (2, 4, 5, 8) | Zero, zero | 128 bytes. Notification, observation and settlement remain separate operations. |

The TGP model reports RX descriptor length excluding FCS. The ALX RRD includes four FCS bytes, excluded from delivery. ALX RFD stride stays at eight bytes. The journal and per-direction slot records bind length to rank and reuse. Uncertain observations or copies after exposure retain the lot. Copy-out rechecks holder and authority. The code keeps user references outside UNITES.

## Acceptance

| Check | Result |
|---|---|
| Host suite | 46/46 on each ISA. The length regression covers 14, 47, 60, 64, 129, 157, 256, 1501 and 1514 bytes, rejection at 13 and 1515, padding, untouched tail and both descriptor formats. |
| NovaNet encoder | Two unicast Ethernet/IPv4/ICMP requests and two replies compared byte for byte with an independent Python calculation on each host ISA. Request one has 47 useful bytes and 13 zero pad bytes. Request two has 157 useful bytes. Reply sizes are 60 and 157 bytes. The encoder round trip and adjacent byte passed on host. |
| Historical reader | Two selection tests passed. Offline replay of 12 archived serial logs reproduced their original verdicts. |
| Candidate Q35 | 0/10. The four variable scenarios and one legacy 64-byte control per family remain unexecuted. Guest IPC, tail preservation at the recipient, independent TX/RX settlement, death with an open loan and release remain unverified on this binary. |
| ABI and physical gates | The 9- and 5-test registry suites passed with the Apple toolchain from the recipe. It reported 257 functions, 17 domains, 48 selectors and 12 bilingual document pairs. The historical register retains 40 Dynabook and 30 MSI refusals. |

Automatic approval rejected the campaign and the subsequent submission with the MOE budget clarification. It requires direct consent from Thierry after the rejection. No temporary firmware store, campaign image or shared lock was created or acquired. DHCP broadcast is outside this unicast profile. ArmVirt, 82574L, storage and higher RAM points were not rerun. Historical evidence retains its original revisions and scope. MSI 3/4 and both late hardware windows remain open. Physical guard and active title still have no verified producer for either PC.

## Provenance and corrections

The guest kernel and actor were measured at NovaOS `3afeaf64265f7a1a2004d08d5a347b1a18cde6d9`. Host tests ran at `7e61612fe6fa73e8042128ff8fe96c042a6d1ec7`. Reader tests ran at `032800d68925f9a86ac7d6747b639fd70781ef47`. NovaKernel was `ba45f157fb7da7302505d59d39ea0185dd992b8f`, NovaDrivers `8db2c1e5fca721203515f8e5ac5c0508bd87a806`, NovaNet `2ec802c3eac30bafda509eaa32a383b2714567de`. The two assemblies passed their nine lock checks. Only the kernel and driver locks changed.

## Completion record

Cumulative active time was approximately 108 of 120 minutes, including about 28 minutes for this complement and delivery. Each of the four canonical repositories has a single worktree. NovaOS, NovaKernel and NovaDrivers each have two local branches, NovaNet one. They have 1, 1, 1 and 0 locally tracked remote branches respectively. No GitHub refresh took place. One development task used these branches.

Free space went from 305.3 GiB to approximately 304.1 GiB. The lowest observed free space exceeded 303 GiB. This build used 1.69 GiB before cleanup. Four host intermediates were removed after artifact, dependency and open-file checks. The remaining 0.88 GiB holds the candidate assembly, profile products and cache used by the notices recipe for possible acceptance with the measured inputs. They can be removed after acceptance or an explicit decision to discard this candidate. Evidence occupies about 18 MiB. The QEMU bench and lock are free.

The initial host fixture kept a TX payload borrow past the backing array's lifetime (E0597). The corrected fixture retains only the identity and position needed later. The same initial NovaOS revision also added eight scenarios to the historical default selection. The corrected reader keeps its twelve defaults and accepts the eight additional scenarios by explicit selection.

The first ABI invocation selected Homebrew clang++ and failed the C++ header compilation. The repository recipe prioritizes `/usr/bin`. Both suites passed with that toolchain and the same sources.

The automatic rust-objcopy strip step reported SIGABRT. Explicit llvm-objcopy produced a verified stripped kernel. Loaded actor and kernel segments differ from the historical products. The archive `OS-archives/v025-trames-oem-1211` contains both compositions, the measured binaries, checksums, build and test logs, host results and segment comparisons.
