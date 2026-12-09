# Ethernet v0.25.0 · Copper link through withdrawal

[Français](README.md) · [Platform decisions and protocols](plateformes.en.md) · [References](sources.md) · [Replay](reproduire.md) · [Measurements](mesures.json) · [Digests](SHA256SUMS)

**9 December 2026. Both adapters remain mandatory and denied in Live.** Tecra first. Local review only. No added rights, physical access, NVM, firmware, ABI or unrelated supplier change. A8 closed, v0.25.0 open, 33bfa7c6 frozen.

| Repository | Preserved parent | Build |
|---|---|---|
| NovaKernel | `e882f61cb0b0815db7788300e8e0d8f1fb47a451` | `611a839e372d97808c9aa6c6f798a5481b02779b` |
| NovaDrivers | `3b2e8cded2fea641916db6fb36408809828bceaa` | `47431f0f910694e1ab6a755df5bb16928d593032` |
| NovaOS | `5f956b4e0d02cc441ddadee35d6dd85a9155670c` | `de70a3a0b3c5af877a997c4b8ea8dbe2752efe4c` |

Two explicit successor lock steps pin the two direct children. Seven locks unchanged. The 82574L reader is at `b16b5f9b1d4c948751715556883bda1170ca8fbc`. Only its host reader and regression differ outside the receipts. The reporting tip adds this directory including offline readers.

## Both drivers

* **Reproduced ALX defect.** The shared register 4 decoder returned 7 for 07a40007 after BUSY cleared while START remained set. Now both must clear. Permanent regression and before/after witness. First introduced in NovaOS `5a4de24dd634a7e47a978326b56dcf638f96635f`, projected into Drivers `a3b1e507f4b3e59e136a880609db134d2d4d2f24`. The private path already checked START upstream. No physical incident inferred.
* **Copper.** Before requesting MAC settings the isolated driver requires 13 ordered observations. Identity at both ends, initial double BMSR, BMCR, local and partner advertisements, TGP MAC or ALX PHY resolution and a single final BMSR to retain a latched loss. Reject remote faults, inconsistent resolution, excluded modes and gigabit master faults or unready receivers. Full duplex 100 and 1,000 Mbit/s on fixtures, 17 negative variants per profile. No PHY writes or negotiation restart. Page and ownership still need assurance. Subsequent loss requires freezing service and rechecking.
* **Rings.** Two initial RX offers precede MAC activation, avoiding reliance on the initial index alone. Doorbell conventions remain device-specific. One TX outstanding. The isolated client checks 257 tagged replies per nominal cycle. The broker independently tracks numbers, indices, doorbells and loans. Wrapping 255 → 0 exercises reuse and distinguishes local completion (DD or consumer), IRQ credit and reply. Two loans bound this scenario and 256 indices describe the exercised geometry. No throughput, saturation, reordering or general concurrency result.
* **Withdrawal.** 258 offers for 257 returns. Only the closed RAM producer permits cancellation of the last loan under exclusion after confirmed stop with no residue. Residue retains the loan. Faults, stale generations and missing ALX MSI never return uncertain credits. INTx stays masked here. The old lab variant requiring unmasking remains ineligible as fallback. Silicon still needs engine idle, posted write and IRQ drainage, then invalidation confirmation before release. Uncertainty means quarantine.

## New checks and limits

1. **Native Darwin ARM64 and Rosetta x86_64**, same suites per ISA. 40 bench passes, two archive-dependent cases exercised separately (decoders and DMAR), population checked separately, 51 diagnostics and two IRQ tracking tests. START regression on both targets. Repetitions share identifiers. Decoder and 70 directional findings match [prior evidence](../v025-trajets/README.en.md).
2. **Two boots at de70a3a0**, one Q35 Ring 3 and one ArmVirt GICv2 EL0. Each ran 18 processes across nine generations, two releases and seven quarantines. Isolation and guest calls executed. The privileged broker supplies registers, peer, events and time in memory. No TGP/ALX silicon acknowledgement, PHY or on-wire packet measured. Each offline reader rejected 30 altered traces.
3. **Five Q35 82574L boots**, de70a3a0 products observed at b16b5f9b. The historical guard refused the new ELF before boot. After comparing stop points and the 88-byte sequence, an explicit `cuivre` profile pins the new driver. Eight negative checks, old profiles retained. Across two incarnations MSI delivered 2 guest IRQs for 2 remaps each, MSI-X 4/4 each. Four frames per nominal scenario. Multi-fault retained six frames of memory, driver loss eight. Unexpected IRQ produced the expected terminal refusal. Withdrawal readers checked neighbouring witnesses and media. The earlier MSI 3/4 remains unexplained. These results belong solely to the emulated 82574L.
4. **Composition and ABI.** Nine common tests, six Kernel successor and two chain tests. Private index of 867 paths, nine ABI tests, 48 selectors, 257 registry rows and five sheet tests. Public contracts unchanged.
5. **Memory and omissions.** Seven boots at 384 MiB. Host placement checks at 384 MiB and 4/16/32/64/128 GiB retain their scope. No allocator or translation change, no additional large guests. Five ELFs match the baseline in bytes and load segments (both ordinary kernels, model, two passive profiles). Changed Q35 rerun. Passive profiles, ordinary menus and UTM were not booted. Arm warnings and missing libLLVM for rust-objcopy retained. Explicit llvm-objcopy produced required stripped copies. Physical boot validation remains separate before integration.
6. **Retention.** Seven uses of inactive store copies logged under shared lock, protected databases compared before and after, copies removed and originals checked. Full replay needs private inputs. Local digests are unsigned.

**Decision requested.** First approve preparation of a narrowly scoped passive collector for the [decidable questions](plateformes.en.md), subject to safe reads. In parallel seek verifiable early protection and MSI laptop routing evidence. Preparation, each passive boot and any activation require separate decisions.
