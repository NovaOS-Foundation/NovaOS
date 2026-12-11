# Acceptance of teardown after ring programming without arming or traffic

11 December 2026 · [FR](README.md) · [Recipe](reproduire.md) · [Guest results](mesures.json)

**Acceptance is limited to the scenarios run.** All twelve boots completed. No guest has the OEM provider required to exercise the new teardown. Its coverage remains the [host tests](../v025-retrait-programme/README.en.md) with represented hardware and authority. No new functional failure was observed.

## Inputs and products

- A · NovaOS `a47a420a4d7cd8193698f2c46e7ee809c5c16466` / NovaKernel `a16d0ebd3c67c7d98f4183cd90e7621a23c30fa3` · `prog-v025-1211/comparaison`.
- B · A → `finprog-v025-1211/comparaison`.
- C · NovaOS `da99d7621338da503b9499a040ac71e704ca00d0` / NovaKernel `94768b06a992f1ad3d3f16d9659a90aa1d41c20b` · `finprog-v025-1211/comparaison`.
- NovaDrivers `e166f119f2294446e3767ccb8ce14d7d8847be97` · NovaNet `2ec802c3eac30bafda509eaa32a383b2714567de`.
- NovaOS docs · `c166a645aec888de4059ee00530299f4b887af0d`.

A and C are archived inputs. B rebuilds A at C's location. The launchers needed additional build outputs including novaos.d and 82574-natif.elf. Both assemblies used their own nine locks and matched the original receipts. Rebuilding C reproduced all six raw files and five stripped derivatives byte for byte. The compared ELF files were never rewritten.

| ELF | ISA · e_entry | C SHA-256 · raw / stripped | B → C · RX / R (bytes) | C |
|---|---|---|---:|---|
| arm | AArch64 · 0xffffffff80075f74 | afc2b488b09b / eb97d75d681c | 0 / 0 | smp-test · raw |
| x86 | x86_64 · 0xffffffff8008c720 | de07b5463057 / 7704670c79cd | 0 / 4 | smp-test · stripped |
| q35 | x86_64 · 0xffffffff800be0c0 | 97b272f7c313 / aef7980fc658 | 0 / 70 | 82574L · stripped |
| live-admission-a8 | x86_64 · 0xffffffff800bd4a0 | dca47b46e2d0 / 6cb83c5214dd | 5 224 / 182 | Analysis only |
| photo-decodeurs | x86_64 · 0xffffffff8011ef20 | 157bf99665b0 / 644f0c978368 | 5 018 / 182 | Analysis only |
| modele.elf | x86_64 · 0x1000000 | a34ee41b919c / — | 0 / 0 | Analysis only |

[Full B/C hashes](commun.json) · [A/C](../v025-retrait-programme/segments.json) · [A/B](chemin.json) · [B/C](compare.json). B and C have matching entry points, offsets, addresses, file and memory sizes, alignments and permissions. PT_LOAD order is RW, RX, R, RW for kernels and RX, R, RW for modele.elf. No RW bytes differ. All fifteen raw/stripped pairs across A, B and C match on load segments, type, architecture and entry point.

### Attribution

- All six archived A/C pairs differ in loaded bytes. With identical sources, the five A/B kernels differ only within [embedded ELF ranges](chemin-inc.json) in R. ARM has 261,691 differing bytes within 12 of 29 ranges. Each x86 kernel has 273,445 within ten ranges out of 30, 34, 32 and 32 respectively. Ranges span the ELF64 header through the section table, excluding double counting of nested objects. This isolates build context sensitivity without attributing every delta to the path.
- A/B [modele.elf](modele.json) has 1,576 differing R bytes including eight extra bytes (2,752 to 2,760) and four path occurrences. The 131 differing RX bytes affect 123 of 7,019 instructions. Only address operands pointing into R change (+8 for 119, +3 twice, +31 and +248 once each). The meaning of each referenced value remains unproven.
- B/C shows [no embedded ELF changes](commun-inc.json). ARM and modele.elf are byte-identical. The [41 source records](attribution3.json) in natif.rs move by 294 lines with matching filename, column and Git source line. This accounts for four bytes in x86, 70 in q35 and four per diagnostic.
- Both diagnostics have 89 keyboard table pointers that track the same instruction offsets after relocation. Recu::annuler_pour, Memory::report and EventDecoder::process_keyevent move without resizing. After pairing by symbol and rank, changed references resolve to the expected targets. The live profile has 45 calls, one jump and 17 RIP references among 309,407 instructions. The photo profile has 22 calls, one jump and 13 RIP references among 339,866. Absolute addresses, diagnostics and indirect use may still be observable. No general equivalence claim or diagnostic execution.

### Build warning

Darwin ARM64, rustc 1.99.1 using LLVM 23.1.1, LLVM tools 23.1.7. Original candidate build-apres lines 207, 281, 327, 481, 544 and 766 report SIGABRT when rust-objcopy strips host build scripts. dyld cannot load @rpath/libLLVM.dylib. The messages concern x86, Arm, Q35, NovaFS passive inventory and both passive profiles. Six messages do not establish six distinct processes. Cargo completes and modele.elf builds separately. Explicit llvm-objcopy succeeds on all five kernels, retaining three symbols on passive profiles. No causal link to the binary differences established. No installation.

## Twelve TCG boots at 384 MiB

- Ordinary Q35 and ArmVirt/GICv2, one vCPU each. smp-test completed 1,000 IPC iterations, 106 and 31 ticks respectively. No multicore coverage.
- Eight Q35 82574L boots. multi-msi and multi-msix passed. multi-reprise and multi-neuf used two eight-frame generations sharing eight and zero frames respectively. retard recorded process death, one purged wait and outstanding debt with readmission denied. In these five profiles sata.raw is a **VirtIO-blk** canary according to banc.py, sata=off and virtio-blk-pci. No inference about SATA transfers.
- sata and nvme rejected an active inherited AHCI controller and missing NVMe handover respectively. No read, write, FLUSH or remapping. [PCIe 2 autonomous reads](../v025-pcie-autonome/README.md) retain their historical scope.
- suite completed Ethernet, ARP/NDP, IPv4/IPv6, DHCPv4/v6, DNS, UDP and TCP. Of 930 frames, 611 TX settled, 608 delivered after deliberate losses 7, 8 and 25, and 319 independent RX through PORTAL 6. Last TX notice at IRQ count 1,170, last RX DD at 1,172 and 1,172 remappings, with WAIT 6/7/8 observed. The pause after TX 414 matches the TCP peer delay in liaison_pci.py. Capture gap 633 to 634 was 121.738 seconds. No manual intervention.
- Two NET4 boots on [separate builds](net4-produits.sha256), Q35 de683ef3ddb0 and Arm 30b65318172c. Per ISA, 37 balances, 27 idle and ten cycles of 410 TX and 404 RX, six releases and four retained. 8,140 collections, 12 duplicates, ten timeouts, 37 purges and ten wakeups. Readers rejected 793 NET4, 30 isolation, 54 page and 20 notification mutations. Guest processes ran against software TGP and ALX models.

Six sequential locked runs, inactive originals verified, PK/KEK/db/dbx checked per boot, temporary stores removed and lock released. The teardown change introduced no placement or address conversion requiring another RAM size. No 4, 16, 32, 64 or 128 GiB, pressure, full menu, UTM or physical run. Prior host evidence rechecked offline without rerunning. The 48 selectors, 40 and 30 PCIe refusals and GM107 veto retain the checked candidate scope.

## Outstanding limits

No production change. Reader regressions cover previously skipped short addresses and a jump table previously parsed as source records. Four pointer mutations rejected. MSI 3/4 remains unexplained. Death between TX consumption and DD and an old DMA/IRQ completing after sealing remain untested.

Still needed are an authenticated guard from first exposure, the 16/32-byte identity binding, agent and BAR control, MAC/PHY transport, activation under lease and OEM PORTAL integration for loans and notifications. Post-traffic draining and release remain to be implemented and qualified. Dynabook requires NVMe preservation and SWFLAG coverage. MSI requires bidirectional separation from GM107, SATA preservation, ALX load observation and IRQ verification with INTx masked. A8 closed, v0.25.0 open. No mandate 3 or physical run.

## Retention

All nine locks and suppliers are unchanged. The private 199-file manifest and cleanup receipt were verified after removal of all four working directories. No dependent image, link or local reader required retention. The lsof warning concerned a separate SMB volume from the local disk checked here. OS-build returned to 4,589,980 KiB. Observed peak of the four outputs was 6,320,948 KiB against 15 GiB planned. Free space was 336,006,192 KiB initially and 335,441,128 KiB after cleanup. Private evidence occupies 139,740 KiB with no persistent VM disk. About 32 minutes of development and 27 minutes of acceptance at writing, combined ceiling 120 minutes. Prior accounts of 176/180 and 31/60 minutes are separate.
