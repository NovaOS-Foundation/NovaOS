# Ethernet PCIe v0.25.0 · Cold takeover and return

9 December 2026 · [Français](README.md) · [Replay](reproduire.md) · [Comparison](comparaison.json) · [Decision by machine](plateformes.en.md)

**A8 remains closed. Neither PC is ready for a test.** The harness runs the private takeover, stop and return sequence on RAM. The basic diagnostic kernel now builds. Platform custody and the active connection are still missing. The [v0.25.0 exit criteria](../../reconciliation-v0300/connectivite.md) remain open.

## Revisions and assembly

| Role | Revision |
|---|---|
| NovaOS baseline | `941c7f1a532104a71449913b8993732c537f9555` |
| NovaOS reader with the nine original locks | `27c6b2314d1727acf8070613a7655bba4fb403c6` |
| Measured NovaOS | `8c1633f6ed988a1efc002f7accfeed663f6fa10f` |
| Historical NovaKernel delivery | `f3efc891e01352b49225941d15b74cb28be73910` |
| Required NovaKernel child | `e4c8cb630538721f04a826566b61831f91e026ed` |
| Kernel tree | `0ded90b1b1a9886c28ae04beff3f24b577518b2d` |

The [lock](../../../../components/novakernel.lock.json) has SHA-256 `4bab16c99a1646faf18e09211aba9794cd300594cf10ed1e5e46225597c0ba8e`. The other eight locks are unchanged. Delivery 04A and its qualifications describe the baseline. Reproduction also requires the exact child in the local private store before assembly.

The [reader](../../../../components/novakernel_source.py) distinguishes the historical projection and the explicit `novakernel-replacements-v1` format. It reconstructs the historical lock by reversing `previous`, verifies its canonical digest, projection, delivery, inventory and manifest, including replaced historical objects. It then requires a direct child with a single parent, identical paths, types and modes, and exactly the declared replacements across the entire tree. Only ancestor directories also change object IDs. This format covers this first case. Other histories, additions or removals need a reviewed extension. Future work need not be combined into one commit.

The 252 current imports come from verified objects. Nine notices are checked in place. The receipt records the base, historical projection, successor, each before/after pair and the lock digest. Historical assembly with the new reader preserves the identical Kernel receipt. Integrator revisions and neighbour proofs follow each revision. The only assembled changes between baseline and measured candidate are the seven NovaOS diff paths, three replacements, receipt and checksum. The local checksum assumes a trusted writer. Raw calls outside the gate remain outside this guarantee.

## Two separate Kernel changes

1. In `novaOS/kernel/src/hardware/physical_dma/{natif,port_oem}.rs`, the broker and harness now share `cycle_ferme`. Under lock the kernel requires a current token, one identity with no additional aliases, a drained domain with no loan, engine, data translation or active route. It sets quarantine before fallible operations. It checks the unit and the same page mapping at each boundary, including immediately before takeover. The sequence consumes the port and stops at the first refusal. Only success through the final check lets the broker clear this quarantine. A final failure may therefore follow a completed local return. No compensating write. Checks repeat already authorized reads. No new register, right, Live caller, reset, network byte or DMA/IRQ grant.
2. In `novaOS/kernel/src/admission_a8.rs`, the common display calls `interruption`, but its definition depended on two feature switches. This mismatch first appears in NovaOS `507b8760bab9d5ff0b9803e0e964b64aec4f73d6`, projected as Kernel `64a27f07dc3bcba0a0f0272f0143d58f0b9b0f40`. Attribution comes from the historical diff. The locked baseline reproduces E0425 with real passive drivers and manager. Only the formatter condition was removed. It reads previously collected fields. Hardware paths, menus and refusals are unchanged.

## New results

- Native Darwin ARM64 and x86_64 under Rosetta, per architecture, 27 passing tests on baseline and 30 on candidate. The three new tests cover idle state and wrong key, order and refusal at every boundary, and local loss after takeover. They exercise the same port code on aligned RAM with controlled guard results. The fifteen refusal points comprise seven for TGP and eight for ALX, including the last boundary. Synthetic bits make stops visible in a separate case from idle. RAM is compared at boundaries and exit. On success TGP takes and returns SWFLAG. ALX keeps INTx masked. This series does not exercise VT-d tables, the kernel lock, actual quarantine release or continuous physical custody.
- Six successor tests in a disposable store cover both formats, schema and duplicate keys, missing or corrupt objects, parentage, delta, links, mode and alternates. Nine common tests passed, including rejection of stale receipts or incomplete deltas even with recomputed checksums. Make `-j8` sentinels measure delegation. The builds below actually ran Cargo.
- Private index with 863 paths including 239 Kernel paths. Nine ABI checks, 48 selectors, 257 functions and five record checks passed with Apple Clang. The Homebrew libc++ failure also reproduced with the original lock. An initial Apple run omitted `NOVAOS_TMPDIR` for the records. The complete run used the documented profile. No registry change.
- Ordinary x86_64 and AArch64 kernels, x86_64 `vtd-natif-q35` and `photo-decodeurs` built on both sides. Standalone `live-admission-a8` went from E0425 to a successful build. The [comparator](comparer.py) distinguishes twelve pairs including stripped variants. Eight are byte-identical, including the manager, two passive drivers and model actor. For ordinary x86 and Q35 the working ELFs differ outside loadable segments and stripped outputs match. In both optical forms the 22 differing loaded bytes encode Rust line numbers reduced by one, with the same file, column and source text. Instructions match. Checked optical prologue of 49,368 bytes excluding saved registers, without measuring maximum depth. The historical LLVM loading warning from rust-objcopy remains. The compared stripped outputs use llvm-objcopy explicitly.

## Decision limits

The [Q35 exchanges](../v025-ethernet-q35/README.en.md) and [withdrawal](../v025-retrait-q35/README.en.md) retain their original revisions and emulated Intel 82574L scope. MSI 3/4 remains unexplained. Only the second close was exercised in Ring 3, with stale identity checked at the broker, no concurrent holder or late post-seal injection. No qualification transfers to TGP/ALX.

No VM, image, firmware variable, performance run, collection, menu execution or physical intervention in this lot. The 384 MiB and 4, 16, 32, 64 and 128 GiB points were not rerun. No allocator path or menu changed, ordinary and Q35 segments match, and ArmVirt/GICv2 has no such OEM path. The newly buildable profile and optical diagnostic remain untested at boot at this revision. Integration affecting physical boot still requires the prescribed validations on both PCs. No merge or publication in this lot.
