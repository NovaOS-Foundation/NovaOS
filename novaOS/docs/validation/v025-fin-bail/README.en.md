# Ethernet lease retirement · 9 December 2026 lab

[Français](README.md) · [Recipe and revisions](reproduire.md) · [Platform decisions and sources](plateformes.en.md) · [ELF hashes](elf.json)

**A8 closed. v0.25.0 open.** Both PCs remain mandatory. No new Live caller, permission, public contract, reset, DMA/IRQ enablement or firmware change.

## Responsibilities

NovaKernel retains the port and the reservation token. Under continuous exclusion the private broker rejects a stale key without disturbing the current holder. It blocks use before CPU revocation, masks and freezes interrupts, orders family-specific shutdown and requires drain, purge and IRQ then DMA invalidations. It compares observations across source closure and sealing. After local port return it checks the retained ledger again without reacquiring the PHY. It returns the token at most once. Uncertainty on this path retains the reservation in quarantine even after local return. Dropping an outstanding lease releases nothing.

NovaDrivers provides queue handling and private profile checks. The driver cannot authorize release. The manager must account for loans separately and establish containment. NovaOS connects the two in the [cross-component fixture](../../../tests/ethernet_pci/fin_bail.rs). Build the supplier test in that assembly. The integrator contains no driver copy.

The privileged authority must actually stop concurrent producers and hold the domain, mappings and resources under exclusion through token transfer. The RAM fixture models these effects, including prior Bus Master closure, PCI/PHY ownership and acknowledgements. The descriptor model prepares the queue separately from the broker barriers. There is no Live producer of these guarantees. A final sample cannot establish continuity.

## Separate runs

- Native Darwin ARM64 and Rosetta x86_64, per ISA. Baseline 30 tests, technical build 32 and final fixture 32 passed, retaining the original 30 names. The final fixture replaces literal RX bounds with 296 driver postings and 288 accepted model returns. Eight loans remain after wrap. It consumes the software port and compares absolute counts against the fixture ledger. A previous lap of equal length, stale incarnation or pending TX blocks return.
- Per ISA and profile, one clean return, one drop and 23 common refusals. Add 21 guard failures and 9 specific refusals on TGP, 23 and 5 on ALX. The two lease tests include 53 and 51 refusal paths respectively. Checks cover single return, neighbour preservation and reuse denial for domain, vector, BAR and each of three representative pages. Late injections are RAM events. Three pages represent a reservation. The FIFO distance limit of 255 follows from eight-bit indices with one empty slot. Overflow fails closed.
- Fresh builds at constant paths. Both ordinary kernels and both passive x86 profiles have different raw ELF hashes, equal entry points and loadable segments and identical stripped files. The model ELF matches byte for byte. Q35 differs in loaded bytes. Both builds reported the rust-objcopy stripping warning (SIGABRT, missing libLLVM.dylib). Explicit llvm-objcopy stages succeeded. Uncalled private x86 code may be eliminated at link time.
- Q35 82574L at 384 MiB, five new regression boots. Two incarnations per nominal profile, four wire frames per profile, eight memory frames returned per cycle and second Ring 3 close rejected (10). MSI saw 2 IRQs for 2 remaps each time. The historical 3/4 remains unexplained. MSI-X saw 4/4 with drain at 2 then 4. Six frames retained on multi-fault, eight on driver loss. Unexpected IRQ produced the expected incomplete-retirement error. Independent replay matched, 13 mutations rejected. One locked inactive store copy, PK/KEK/db/dbx checked before and after each boot, removal and originals verified.
- The previous Q35 reader correctly rejected the new ELF before boot. Disassembly confirmed the two calls and returns in the same 88 executable bytes at unchanged addresses. The new profile requires explicit selection, the unique exact ELF and that instruction range. Historical remains default. Two placement tests and 9 + 5 + 4 reader, harness and locking tests passed. Repeated close covers only that operation.

Q35 runs its separate 82574L path. No TGP/ALX guest, ArmVirt, UTM, other menu entry or physical run here. The 4, 16, 32, 64 and 128 GiB points were omitted. The new path runs on host RAM without a memory-size branch, ordinary loaded segments match and Q35 retains its fixed fixture size. No additional capacity, physical interrupt or boot qualification. Both PCs still require validation before merging a physical boot change.

Both atomic IRQ tests also passed separately on both ISAs. Already included in the 32, they are counted once. Unchanged shared code emits a fetch_update deprecation warning.
