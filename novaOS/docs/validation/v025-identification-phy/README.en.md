# PHY identification under persistent OEM ownership · 11 December 2026

**The kernel reads both PHY identity words on the same programmed port for the I219-TGP and ALX profiles.** Production code ran on Darwin ARM64 and x86_64 under Rosetta. The host provider intercepts every access in the port’s RAM. Physical admission on either PC still requires platform authority. [Rapport français](README.md) · [Recipe](reproduire.md) · [Measurements](resultats.json)

## Call path and authority

The supervisor selects `Detention::avec_identification` before publication. After the canonical ten-word ring plan and its readbacks, `identifier_phy_oem` obtains the same lot using its owner’s title. The authority key, IPC channel and incarnation have separate checks. `Port::registre_identification` validates the taken port, PCI identity, BAR and end of the 32-bit access. The broker rechecks the lot, translations, port, continuous guard and closure before effects and on return. `IdentificationPhy` requires exclusive command-engine ownership, control of other agents and the assigned standard page. Both host compilers reject entry with ring programming authority alone (`E0599`).

| Lab profile | BAR offset and selection | Kernel-issued commands | Fictional observation |
|---|---|---|---|
| I219-TGP, 8086:15fc rev. 20h | MDIC +0x20, HV PHY address 2 | 08420000, 08430000 | 1234a5bc |
| E2400 ALX, 1969:e0a1 rev. 10h | MDIO +0x1414, integrated PHY | 07a20000, 07a30000 | 3456789b |

`identifier_phy` calls the existing `lire_phy` for Clause 22 registers 2 and 3. The transport checks the previously completed transaction, inspects the engine and writes to the same RAM BAR. The model consumes each issued command and supplies its associated reply. The broker checks correlation, completion or error bits and the register number. The second command requires confirmed completion of the first. Four polls per command are a laboratory limit. A busy engine, a stale reply and a command echo fail validation. The two-word operation is single use per incarnation.

`port_oem::Port` retains the existing TGP SWFLAG acquisition/release and the ALX stop sequence with INTx masked. Ring programming checks TGP pages +0x2000/+0x3000 and requires a separate loaded-image observation on ALX. PHY access has a separate filter. The passive allowlists and the 82574L driver retain their existing scope. [Pinned e1000e and alx references](../v025-producteur/sources.md)

## Qualification

- All 45 reservation tests passed on each host ISA. One regression runs 15 scenarios for each family, yielding 60 scenario observations across both ISAs. In the nominal case, two commands and four polls in total produce the identity. The port remains held and a second invocation is denied.
- A missing title, wrong page, busy engine, unknown agent ownership or unknown previous completion produces zero PHY commands. A missing completion stops after one command and four polls. Stale transactions, a mismatching echo, an engine error, a continuity break and a changed prior completion prevent the next command. An empty identity or ordered closure at the return boundary prevents delivery. The terminal checks account for all 258 TGP or 259 ALX pages and five tables, with the neighbour intact.
- In the first candidate `03424f84`, the test provider compared IPC channel 43 to authority key 71. The first ARM64 nominal test retained the lot before issuing a command. `a7be0dd9` uses the existing lot validator to check both identities separately. `472f8d8f` adds two negative cases independent of the apparent engine state. The original failure and executable are archived.
- The MAC suite passed 55 tests with two ignored cases per ISA on the first candidate. The only later input change was the separate reservation test fixture. The final ABI registry check found 48 selectors, 257 functions and twelve pairs of FR/EN records.
- Four 384 MiB Q35 boots of the final `ethernet-oem-ram` image exercised the shared kernel lot registry. Each family’s nominal case yielded four notifications, four harvests, one wake-up and a single release. Closing the channel during RECEIVE produced TX 1/1/1, RX 1/0/0, purge and retention. The process and IPC were real in the guest. The sole provider for the PHY identification dialogue resides in the host test.
- The Ring 3 actor matches the `541c327e` baseline byte for byte. Three loadable segments differ in the raw and stripped kernels. Automatic `rust-objcopy` reported SIGABRT. The build and the explicit `llvm-objcopy` strip completed. The loaded ELF hash was checked for every boot and segment comparisons are archived. General binary equivalence remains undetermined.
- Prior 257/513 exchanges and NET4 Q35/ArmVirt runs retain their measured revisions. No Arm caller or memory-size-dependent allocation changed. The 4/16/32/64/128 GiB points, ordinary products and passive diagnostics are outside this reception. The Ethernet canaries use VirtIO-blk. The 82574L, NVMe and AHCI evidence retains its own inputs. [Previous qualification](../v025-avis-oem-invite/README.en.md)

## Dependencies before a physical exchange

| Function | Available evidence | Missing evidence and next decision |
|---|---|---|
| Admission | The BSP calls `relever_mac` with no handoff and denies exclusive delegation. The historical matrix records 40 Dynabook and 30 MSI denials. | Establish guard continuity from the first DMA/IRQ exposure, UEFI handoff, PI/GCD BAR ownership and the authenticated 16/32-byte boot identity binding. |
| Dynabook I219 | Intercepted SWFLAG acquisition, ring programming and MDIC reads for this variant. | Establish MAC/PHY handoff and quiescence, SMM/ME/Runtime agent exclusion and NVMe continuity through withdrawal. |
| MSI ALX | INTx remains masked. The lab separately checks the loaded image and intercepts MDIO reads. | Establish bidirectional local and DMI/PEG routing, GM107 exclusion, SATA preservation and actual MSI purging. |
| Active authority and network | Persistent ownership, ring plan, two PHY reads and accounting have evidence in their respective profiles. | Supply legitimate per-machine authority and actual link, engine-control and drainage observations before authorising physical transport and testing. |

The result is a modelled identification. Negotiation, page changes, reset, ALX register 19 and engine activation remain outside this right. The public ABI is unchanged. The GM107 veto remains in force. The MSI 3/4 observation and both late-event windows remain unresolved. A8 is closed, v0.25.0 remains open, and physical mandate 3 has not started. [Platform requirements D1–D5 and M1–M5](../v025-garanties-admission/README.en.md)

## Provenance and closeout

| Repository | Input | Measured revision |
|---|---|---|
| NovaOS | `3452130911b413787b92dd112fa494905a9c6c83` | `472f8d8fdedd1d3c0f05362c6844fd3623792747` |
| NovaKernel | `9220036063b7c05c51b8509900f963bfd0416747` | `928629e51403ef8221568f454d89c07d3b9c5ac6` |
| NovaDrivers | `d4d1337c67f1bef9391eb79dc14abc6b75c081e5` | Same revision |
| NovaNet | `2ec802c3eac30bafda509eaa32a383b2714567de` | Same revision |

All nine component locks were checked. The NovaKernel lock projects three changed files. Automatic review initially denied the test write. The MOE confirmed the canonical SynologyDrive checkout. The filesystem device and inode matched, and a new request using that path was approved. The initial test failure is archived separately.

QEMU stopped, the shared lock was released and the inactive OVMF copy was removed. All four before/after PK, KEK, db and dbx checks matched the original. Initial free space measured 305.29 GiB, the lowest observation was 302.31 GiB and the post-cleanup measurement was 304.88 GiB. The build directory reached 2.58 GiB before removal, above the initial 2 GiB estimate. The private evidence archive uses about 23.3 MiB and retains 80 files under `MANIFESTE` plus the final checks linked by `FIN.sha256`. Total `OS-build` usage returned to 4.38 GiB.

The four repositories share one development effort. NovaOS, NovaKernel and NovaDrivers each have two local branches and one worktree. NovaNet has one of each. Cached remote branch counts are 1/1/1/0 respectively. GitHub was not queried. All four worktrees are clean at delivery. This increment used about 25 active minutes, bringing the notification and PHY mandate to approximately 70/120 active minutes, excluding the pause.
