# Ethernet v0.25.0 · What PCIe paths establish

[Français](README.md) · [70 directions](trajets.json) · [Measurements](mesures.json) · [Sources](sources.md) · [Replay](reproduire.md) · [SHA-256](SHA256SUMS)

**9 December 2026. Neither machine is admitted.** All seven bridges can be read from the retained captures. For each path we can exclude some ordinary memory outputs and examine requests separately from completions. Neither capture establishes every possible requester identity. Both machines remain required, A8 stays closed and v0.25.0 stays open. No useful PC trial is ready.

| Dépôt / Repository | Base | Révision mesurée / Measured revision |
|---|---|---|
| NovaKernel | `4d2079b1fe7ec0433b429342ed7ba222a5218f02` | `e882f61cb0b0815db7788300e8e0d8f1fb47a451` |
| NovaDrivers | `38799c105f02494b4f5020d7c0ce185ceec5ed3d` | `3b2e8cded2fea641916db6fb36408809828bceaa` |
| NovaOS | `bb41d03f22790bd113c34818d0ddc0f7f8edc82f` | `b6b03b4ab95e1e24880906137e027621703e6510` |

Each successor lock adds two named edges. Seven locks are unchanged. Initial children 3d06b31a, df6e3acc and 5b017fd0 were development steps. Results refer to the final inputs above unless marked historical. The report commit adds this directory. The 33bfa7c6 freeze and suspended work remain intact.

## Path decisions in NovaKernel

Historical `PontIsole::lire` requires all five 001f bits in both capability and control, plus a chain of known formats in increasing address order. It already stops at 100 or 220 in these captures. Its [reference output](../v025-isolation/decodeurs.json) was reproduced byte for byte. A lower next address can be valid. The new reader follows links in either direction, bounds accesses, tracks occupied words, rejects loops and known overlaps, then compares two readings. Minimum lengths leave variable formats partially opaque. Reading a record twice checks the reader without proving stability over time.

In `boot/diagnostic-5u/ponts.rs`, `Carte` matches segment, exact secondary bus, functions, possible owner and output of each bridge's two memory windows. For a non-posted read, inspect RR and TB at request ingress, CR at the origin of the completion. Record SV and UF on both sides. Integrated origin, unavailable control, inactive control and active control have distinct meanings. Spatial exclusions cannot automatically cover completions, interrupts, other decoders or translated traffic.

The alternative `reprendre_sur_trajets_ram` runs on a closed memory fabric. Its forwarding table determines the output for each RID and class. Any open peer output, including a return, alias or self path, prevents acquisition. Checks bind windows, domains, interrupt routes, reservations, generation and continuous custody. The fixture succeeds with no ACS bits on its fictitious bridge. The older entry rejects this evidence. The RAM guard provides no device authority. Rejections include both directions, a missing alias, ambiguous decoding, swapped routes, GPU and loss of the table after reservation. The last case retains the isolated reservation.

The proof is separate from the guest portal. No Live producer supplies a complete monitored forwarding function for either actual root. **The alternative to a uniform mask works on the bench. Physical refusal stands.** The origins cannot be mixed implicitly.

The first path profile supports one segment and one tier of directly attached ports. The memory fabric supports one output per peer class and RID and excludes legacy ISA/VGA and reset. Supporting greater depth or fan-out requires following all branches before extending the profile. No truncation is permitted. The 4 KiB configuration space bounds the traversal bitmap. Function and observation lists scale with population and reject allocation failure. List searches can cost quadratic time without a permanent matrix. Seven retained test frames correspond to seven negative scenarios. Revisit this test count before extending the campaign.

## Seven bridges in both directions

Addresses and words are hexadecimal. ACS shows offset then CAP / CTL. ∅ means that the ordinary downstream memory windows miss Ethernet BAR0. * denotes a conditional PCH interpretation. Word 228 is missing on all four Dynabook ports. The word at 3c is available only for PEG, with Bridge Control 0010. All seven retain opaque content.

| Profil | Port | ID Intel / rev. | ACS | BAR0 NIC |
|---|---|---|---|---|
| TGP | 00:07.0 | 9a23 / 01 | 220, ? | ∅ |
| TGP | 00:07.1 | 9a25 / 01 | 220, ? | ∅ |
| TGP | 00:1c.0 | a0bf / 20 | 220, 001f / 0000* | ∅ |
| TGP | 00:1d.0 | a0b0 / 20 | 220, 001f / 0000* | ∅ |
| ALX | 00:01.0 | 1901 / 07 | — | ∅ |
| ALX | 00:1c.0 | a110 / f1 | 140, 000f / 0000 | ∅ |
| ALX | 00:1c.3 | a113 / f1 | 140, 000f / 0000 | [df100000, df140000) |

In [the inventory](trajets.json), each `base+size/n` gives a PI assignment in hex and the decimal number of ports whose ordinary windows exclude it. Empty lists mean no usable PI range. Both host readers are checked against an independent Python reconstruction of the same captures. Five result mutations must fail per ISA. The 220 exclusions in 241 comparisons count a range again for each origin. They count neither isolated devices nor observed transfers.

### Dynabook Tecra A50-J · I219-V13 TGP

- **Established in identical records 5736/5737**, reported BIOS 2.90. Integrated 00:1f.6, 8086:15fc rev. 20, has BAR0 [84400000,84420000). All four bridges exclude it. From NIC to peers, 66 exclusions in 68 range comparisons, including a possible ordinary output to NVMe 58:00.0 via 1d.0. Seven destinations lack ranges. In reverse, 80 out of 80. The two PCH ports have six headers and a backward link from 220 to 150. CPU ports have a linked null header. Word 1f at 224 cannot establish the PCH layout there.
- **All 40 directions refused.** Window geometry is known. Aliases and internal root filters remain unknown. Preserve fixed SPI at fe010000 outside PI windows and both 15.0/15.2 discrepancies with MSE clear and BME set. Of 21 functions, 18 share the target unit, ten with mastering enabled. All four GSTS indicate RTPS without TES. PMR capability does not establish enablement. Earliest page protection is unproved.
- **Critical path.** Establish verifiable custody before the first protected page, through EFI retries and final drain. Identify the PI producer, exclusive BAR0 ownership, fixed decoders, real RIDs, root filtering, stable population, interrupt routes and SMM, ME, MAC and PHY non-interference. Preserve NVMe and other domains. Then connect page arbitration and SWFLAG, negotiation, engines, conditional flushing and release to privileged observations for the actual revision.

### MSI GE62 6QC · Killer E2400 ALX

- **Established in identical records 5739/5740.** NIC 03:00.0, 1969:e0a1 rev. 10. All 17 assignments agree spatially. Outbound, 44 exclusions in 48 comparisons, five destinations without ranges. Inbound, 30 out of 45. Only A113 covers BAR0. The three 01:00.0 ranges remain within PEG windows. The last GPU window ends just where BAR0 begins. All three SATA ranges fall outside the bridges. Intel's erratum identifies CTL at 148 on both PCH ports. CAP 000f cannot satisfy the uniform 001f test.
- **All 30 directions refused and GM107 veto retained.** The family documents VC0 posted writes from DMI to PEG0. Disjoint windows alone cannot close this path. Require an independent cut in that direction, reverse evidence and coverage of aliases and special GPU, Wi-Fi and PCH decoders. No ACS appears on the observed PEG chain. Of 16 functions, 15 share the target unit, nine with mastering enabled. Both GSTS are zero. Preserve SATA 00:17.0, USB and their routes. Whether hardware can satisfy every condition remains unresolved.
- **Critical path.** Same initial and terminal custody as Dynabook. Prove these cuts and exclude competing agents. Then connect AR816x MDIO, link resolution, queue stop followed by MAC stop, idle and drainage. Establish observable MSI delivery with INTx masked or submit an equally safe distinct route for review. No unmasking or automatic polling fallback.

**Reservations.** Cross-check of separate acquisitions. The private DMAR tables' 72 MiB graphics reservation on each PC and 128 KiB USB reservation on MSI miss BAR0 and the compared root PI and bridge windows. This calculation proves neither their continuing translations nor their state in the same boot. No physical domain was reconfigured.

## Execution and limits

- **Isolated drivers.** One Q35 Ring 3 and one ArmVirt GICv2 EL0 boot, no NIC, 384 MiB each. Each guest ran nine generations and 18 processes with separate roots, two releases and seven quarantines through normal shutdown. The unauthorized client was refused. Each profile exercised exit with a loan, stale generation, residual transaction despite balanced counters, and nominal exchange with revoked repeat close. ALX also exercised missing MSI. The reader rejected 22 serial mutations per ISA.
- **Responsibilities.** In NovaDrivers, the user driver decodes the station, prepares ten ring settings and two producer updates, checks fictitious PHY identity around two BMSR reads and link resolution, processes interrupt, completions, frame and MAC start/stop proposals. The client checks returned bytes. In NovaKernel the broker checks holder, capability, generation, order and exact proposals. It supplies simulated registers, a RAM peer and events. One descriptor per direction at index zero exercises 256-entry plans. No real NVM, BAR, PHY or DMA access in these scenarios. The model fixes the INTx mask by construction and the fixture imposes the residual transaction.
- **Missing MSI.** The ALX fixture shows consumer 1 at logical times 11 and 12 without notification and with INTx masked. At deadline 12 the driver quarantines. The late callback at 13 is a local driver counterexample. The broker accepts stop proposals, records incomplete closure, refuses release and revokes. No credit returns by timeout. Neither electrical failure reproduction nor hardware idle is established.
- **82574L regression.** The embedded driver is identical. The loaded Q35 kernel differs, hence five new boots at 384 MiB. MSI over two incarnations with 2/2 then 2/2 interrupts/remaps. MSI-X with 4/4 then 4/4. Eight frames released per cycle. Fault and driver loss retain six and eight frames respectively. Unexpected IRQ ends with the expected refusal. Neighbour and storage witnesses were checked within bench scope. Thirteen result mutations were rejected. Eight placement counterexamples were refused. The historical 3/4 remains unexplained. No transfer of these results to either NIC.
- **Hosts and composition.** Per Darwin ISA, native ARM64 and x86_64 under Rosetta, 51 diagnostic tests, 38 bench tests and two IRQ tracking tests passed. The two conditional tests ran separately with DMAR and passive records. The eight selected lifecycle tests overlap the bench. Two Python decoder tests. Nine common, six Kernel lock, two chain, nine ABI and five documentation checks. Private index of 867 paths, 257 functions, 48 selectors, 12 language pairs. No public ABI, Live authority or policy extension.
- **Matrix.** Both hosts exercised hypothetical placement of 258/259 pages at 384 MiB and 4, 16, 32, 64 and 128 GiB. Allocation and translation width are unchanged. Population, 4 KiB configuration space and retained scenario frames are independent of guest RAM. The five larger sizes were not booted. No physical capacity claim follows.
- **Separate builds.** Freestanding libraries and freestanding/UEFI diagnostic for both ISAs. Of six rebuilt ELF files compared to baseline, loaded segments match for ordinary kernels and the model. They differ for Q35 and both passive profiles. These two profiles were only built. Warnings from rust-objcopy stripping (missing libLLVM) remain recorded. Reduced copies were produced explicitly with llvm-objcopy. Arm image and TPM messages are retained. No ordinary menu boots, general campaign or physical trials. Both PCs still require boot validation before integration of affected paths.

## Decision requested

Next increment proposed for NovaKernel and the NovaOS bench. Bind each path finding to an independent producer observing the same configuration generation, PI authority, covered internal outputs, DMA/IRQ tables and any loss of custody. Start with Dynabook fixed decoders and the MSI DMI/PEG pair. Require a localized refusal for a missing direction, alias or interval. Equivalent technical evidence remains acceptable. Another final snapshot cannot prove past continuity.

In NovaDrivers, connect private portal sequences to validated family operations with negotiation, link changes, full ring rotation, observations of notification and drain under broker authority. Before any physical exchange require the preceding proofs, a separate decision, an identified candidate, an isolated peer, neighbour witnesses and a stop and recovery procedure. Preserve quarantine on uncertainty. No physical medium prepared, publication or merge.
