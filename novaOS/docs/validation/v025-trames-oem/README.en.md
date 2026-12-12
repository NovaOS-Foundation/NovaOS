# Variable-length IPv4 frames under an OEM lease

**12 December 2026 · All ten 384 MiB Q35 scenarios passed.** For both TGP and ALX the guest transferred two variable-length unicast IPv4 frames under the same lease, settled TX and RX separately and released the lease once on the nominal path. An outstanding RX loan or inconsistent length triggers retention. [Rapport français](README.md) · [Reproduction](reproduire.md)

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
| Candidate Q35 | Ten normal stops. Four single releases and six expected retentions with readmission denied. |
| ABI and physical gates | The 9- and 5-test registry suites passed with the Apple toolchain from the recipe. It reported 257 functions, 17 domains, 48 selectors and 12 bilingual document pairs. The historical register retains 40 Dynabook and 30 MSI refusals. |

The 11 December handover recorded zero boots after two approval refusals. On 12 December Thierry’s consent was verified in his original message and the normal approval process accepted the run. DHCP broadcast is outside this unicast profile. ArmVirt, 82574L, storage and higher RAM points were not rerun. Historical evidence retains its original revisions and scope. MSI 3/4 and both late hardware windows remain open. Physical guard and active title still have no verified producer for either PC.

## Q35 acceptance on 12 December

| Scenario executed for TGP and ALX | Guest observation |
|---|---|
| Two exchanges on the same lease | The Ring 3 driver, RAM peer and recipient check the bytes. The first request has 47 useful bytes and 13 zero pad bytes. The second has 157 useful bytes. Replies deliver 60 and 157 bytes. DMA sentinels and the tail of the user buffer stay intact. Each direction records two submissions, two observations and two settlements, followed by one release. |
| Output capacity 59 for a 60-byte RX observation | TX settles. RX copy-out is refused and the actor checks that the output buffer is untouched. One RX observation, zero RX settlements. |
| Mismatched RX length | The model records one extra byte. The broker refuses the notification check before collection. TX stays settled and the RX loan stays open. |
| Holder death with RX outstanding | The supervisor stops the real guest process after the RX notification. The trace records exit 125 and purge of the pending notification bit. TX stays settled and RX stays outstanding. |
| Two legacy 64-byte exchanges | Four collections, one wake from a blocked wait and one release per family. |

All six retention cases retain five tables and 258 TGP pages or 259 ALX pages. Readmission is refused and the neighbour remains intact. All four nominal cases end with zero pages and zero tables. All eight variable cases also reject a declared 2049-byte TX frame before the first submission. The 384 MiB profile exercises the private transport and copy path on x86. Higher RAM points are outside these claims.

Offline verification reproduced all ten recorded verdicts and matched the ELF identities in all ten images. Q35 ran with one vCPU, no emulated NIC and a VirtIO-blk boot device. PK, KEK, db and dbx were checked before and after each boot. The guest process and IPC executed. The Ethernet controller, guard and invalidation acknowledgements were modelled in RAM. Independent NVMe/AHCI evidence retains its original revisions. [Results and hashes](resultats.json)

## Provenance and corrections

The guest kernel and actor were measured at NovaOS `3afeaf64265f7a1a2004d08d5a347b1a18cde6d9`. Host tests ran at `7e61612fe6fa73e8042128ff8fe96c042a6d1ec7`. Reader tests ran at `032800d68925f9a86ac7d6747b639fd70781ef47`. NovaKernel was `ba45f157fb7da7302505d59d39ea0185dd992b8f`, NovaDrivers `8db2c1e5fca721203515f8e5ac5c0508bd87a806`, NovaNet `2ec802c3eac30bafda509eaa32a383b2714567de`. The two assemblies passed their nine lock checks. Only the kernel and driver locks changed.

## 11 December completion record

Cumulative active time was approximately 108 of 120 minutes, including about 28 minutes for this complement and delivery. Each of the four canonical repositories has a single worktree. NovaOS, NovaKernel and NovaDrivers each have two local branches, NovaNet one. They have 1, 1, 1 and 0 locally tracked remote branches respectively. No GitHub refresh took place. One development task used these branches.

Free space went from 305.3 GiB to approximately 304.1 GiB. The lowest observed free space exceeded 303 GiB. This build used 1.69 GiB before cleanup. Four host intermediates were removed after artifact, dependency and open-file checks. The 0.88 GiB retained on 11 December held the candidate assembly, profile products and cache used by the notices recipe for possible acceptance with the measured inputs. These inputs were removed after acceptance on 12 December. Evidence occupies about 18 MiB. The QEMU bench and lock are free.

The initial host fixture kept a TX payload borrow past the backing array's lifetime (E0597). The corrected fixture retains only the identity and position needed later. The same initial NovaOS revision also added eight scenarios to the historical default selection. The corrected reader keeps its twelve defaults and accepts the eight additional scenarios by explicit selection.

The first ABI invocation selected Homebrew clang++ and failed the C++ header compilation. The repository recipe prioritizes `/usr/bin`. Both suites passed with that toolchain and the same sources.

The automatic rust-objcopy strip step reported SIGABRT. Explicit llvm-objcopy produced a verified stripped kernel. Loaded actor and kernel segments differ from the historical products. The archive `OS-archives/v025-trames-oem-1211` contains both compositions, the measured binaries, checksums, build and test logs, host results and segment comparisons.

## 12 December acceptance record

The campaign ran from 04:00:41 to 04:01:08 Paris time. Acceptance, verification and delivery took approximately seven additional active minutes. The earlier approximately 108 minutes are accounted for separately. The ten receipts and final firmware-store checks are preserved in `OS-archives/v025-trames-oem-reception-1212`. The measured ELF files remain in the 11 December archive. The offline reader reproduces the verdicts using both archives.

Free space before and after acceptance was 303.6 and 304.4 GiB. The working directory occupied 1.04 GiB before removal. All ten temporary images and the working directory were removed after dependency and hash checks. The shared lock and bench are free. The nine locks and supplier revisions are unchanged. v0.25 remains open.
