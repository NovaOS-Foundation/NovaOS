# D5 · TECRA A50-J I219-V13 · First handover without traffic

13 December 2026 · [Français](README.md) · [Procedure and evidence](reproduire.md) · [Admission requirements](../v025-garanties-admission/README.md)

**The closed cycle passes in RAM in D0. D5 remains open on the Dynabook.** For class `020000`, `8086:15fc` revision `20h`, the Port can acquire and release SWFLAG without wake, reset, link negotiation or frames. It writes MAC registers. The platform must already provide continuous protection when the first access occurs and retain it through return. The ordinary Live build has no such provider or call to acquire the device.

Physical takeover remains untested on both the Dynabook I219-V13 and MSI E2400. Software admission conditions are unmet. Hardware feasibility is undetermined. Passive results and offline rejections did not exercise physical takeover.

## Erratum 14 and evidence

- The project's [Intel notes](../v025-obstacles/sources.md) and [second review](../v025-transfert-uefi/sources.md) cite 630747-015 pages 9 and 15. They report a potential MMIO hang for B0/C0 during GbE reset on exit from D3, observed by Intel in a synthetic setting. No qualified workaround appears in those records. The private `v025-obstacles-20261209/intel.sha256` records `c271ac8ee964065c5bbaeafd98e4e219674d36b7097b8a7223e27791a41a142b` for `pch.pdf`. The original was unavailable in the allowed material during this offline review. Exact wording, exclusion of other steppings and applicability to this machine remain unverified.
- **The cycle initiates neither event.** The risk still matters at first MMIO if a D3-related reset could be in progress or initiated by another agent. A past D3 interval alone does not establish a hang. No delay, blanket ban or wake attempt was added.
- [P25-1-D](../v025-passif-cible/resultats/D.txt) lines 3–6 reports `00:1f.0 a082/20`, `00:1f.6 15fc/20`, inactive LGMR and `NIC[04]=00100006`. The [probe version](../v025-passif-cible/README.md) constrains the displayed target labels. The TGP family and PCI revisions do not establish PCH stepping. BME was set and INTx unmasked in COMMAND. This differs from the synthetic pending-interrupt case.
- A [separate handover record](../v025-remise-ethernet/strategie.md) line 15 reports BAR0 from `84400000h` to `84420000h` exclusive, 128 KiB, COMMAND `0006h`, PMCSR `2008h`, MSI `0080h`. D0 at that instant and MSI disabled. COMMAND would fail the closed Port check. No cross-boot joining or inference about history, descriptor rings or IRQ silence.
- Local Linux `97d73c8251226cf27cc6656b4c542869bb8c69fa` reviewed read-only. Five hashes are in `linux.sha256`. Under `drivers/net/ethernet/intel/e1000e`, `hw.h:96` and `netdev.c:8108–8109` identify V13. `ich8lan.c:1883–1955,4897–4901,5034–5041` separates software arbitration, global reset read precautions and the FFLT_DBG clock workaround. `netdev.c:3894–3927,4146–4149,4352–4357,6925–6976,7051–7089` covers conditional ring flushing, resets and resume. Those driver choices establish neither erratum scope nor a need to initiate a flush in an already idle cycle. `include/uapi/linux/pci_regs.h:51–55` separates mask and status. `drivers/gpu/drm/i915/display/intel_pch.c:191–200,397–402` supports a family match only. No third-party code copied.

## From first access through return

Paths below are relative to NovaKernel `novaOS/kernel/src` and NovaDrivers `novaOS/user/ethernet-pci`. The platform wrapper was inspected and type-checked. Only the shared inner functions ran on host.

| Boundary | Code and checks | Limit |
|---|---|---|
| Live | `admission_a8.rs:278–280,468–471` calls `capturer_avec_gel(None)`. `memory/mac_passif.rs:562–563` requires exclusive handover before a read. | Missing delegation stops the probe at that boundary. The entitled passive path would read STATUS at +8 first. |
| Closed broker | `hardware/physical_dma/natif.rs:5994–6060` requires an empty drained domain under UNITES, quarantines it and checks the unit and both mappings via `Mac::vue` and `vue_io_exacte`. | Platform authority only. Pages +0 and +5000h cannot prove delegation of all 32 pages. |
| Binding | `hardware/physical_dma/port_oem.rs:257–379`, `lecture_bornee.rs:190–274`. Bounded ECAM, BAR, capability and PMCSR checks. COMMAND & 407h equals 402h, no pending PCI interrupt, MSI and MSI-X disabled if present. First MAC read FWSM +5B54h then MANC +5820h. Two matching samples. | These reads in `Port::lier` precede the first `cycle_ferme` callback. The constructor requires prior protection. |
| Acquire and stop | `port_oem.rs:386–500,572–644`. Seven guard checks. Read free EXTCNF_CTRL +F00h, verify idle around setting bit 5, mask via IMC +D8h, reread STATUS, clear EN in RCTL +100h then TCTL +400h even if stopped. | No destructive ICR, reset, power transition, BME enable, MDIC, transmission or route publication. IMS offset +D0h is unrelated to power state D0. |
| Return | Restore the initial EXTCNF_CTRL word, verify it, then check the guard again. The broker lifts quarantine only on full success. | Failure stops further action without compensating writes. SWFLAG can remain held. Returning it does not release buffers. |

The Port checks IMS, enable bits, STATUS and FFLT_DBG. A clock bit cannot prove drainage. `producteur.rs:110–145` and `prise.rs:237–272` use `mac_au_repos`, PHY identity and `anneaux_pch` on the corresponding lease path. `ReposActif::Tgp` checks MDIC and rings on the active path. `phy.rs::liaison` and `negocie` access copper on a separate path. **A passing `cycle_ferme` supplies none of those additional proofs.** D5 still requires guarded MAC/PHY state, error-free MDIC completion, valid PCI E4 without a flush request, completed writes and IRQ silence. No new access granted.

## Fixes and discriminating tests

The [retirement contract](../v025-net6/contrats.md) lines 16 and 26–28 separates interrupt mask and status and requires exclusivity through return. The Port in `3bb22243` matched PCI against its input and then used only COMMAND. Management comparison covered a single double read. The grouped read introduced in `b88e4675` ignored SWFLAG within its own sample. These are source milestones. Failures were reproduced on `ae396dff`.

| Identical probe on both ISAs | Before | NovaKernel `077c711a` |
|---|---|---|
| Stable PCI word `80180402h` matching the input with bit 19 set | Accepted through seven callbacks | Rejected before first MAC MMIO |
| FWSM 40h or MANC 04h changes between independently acceptable states | Each first injection passed seven callbacks | Retain the initial pair. Stop at callbacks 3 and 6, before IMC or before return. SWFLAG retained. |
| SWFLAG lost in the idle sample alone then apparently restored | Internal idle check wrongly succeeded | Compare the whole word with the phase value. Reject the sample. |
| Selection and power | Pass | Pass |

Existing reads are reused. An event entirely between samples remains invisible. The [cross-component test](../../../tests/ethernet_pci/fin_bail.rs) expected management refusal at the second profile check. On `5e67a3d3`, source closure already detects it. The old expectation fails on ARM64. `8b77236c` requires the exact two paths with injections before and after sealing. Both isolate the domain, retain SWFLAG and prevent return.

## Qualification and decision

- On each Darwin ARM64 and Rosetta x86_64 host path, 6 × 256 TGP selections. Only revision 20h matches 15f4, 15f5, 15f9, 15fa, 15fb and 15fc. Six successful D0 cycles and 24 binding refusals covering D1, D2, readable D3 and unavailable PMCSR. No independent D3cold observation. The 32 KiB fixture at 8000h differs from the physical BAR.
- `identites_et_variantes` checks 120 reference IDs and 10 profiles including ALX e091/e0a1/e0b1 revision 10h and 82574L 10d3 revision 00h. The latter remains outside the OEM Port. The resource plan in `registres.rs:286–326` targets 15fc and e0a1 more narrowly. Existing 520-exchange family tests use a model separately from the no-frame cycle.
- Per ISA, 67 reservation, 75 Ethernet, 20 cold checks and 2 targeted upstream checks passed. Overlapping suites include the 5 D5 probes. Two private Ethernet tests and one private origin-table test are ignored by default. The private decoder then ran separately via `trajets.py`. No new DMAR records or NVMe study. The 40 + 30 rejections for unestablished aliases match the previous campaign. GM107 veto retained.
- Two passive x86_64 ELFs built and inspected, plus Live MIR. ELF hashes differ from the prior lot, e1000e and ALX package hashes match. No observed direct takeover call in the reviewed product. Two strict OEM type checks and 13 expected exclusions. Isolated `vtd-natif-q35` shows the same strict undeclared `ethernet_auto` failure before and after. Type checking passed with `--check-cfg=cfg(ethernet_auto)` without enabling it. Build rules unchanged. ABI registry, 9 + 5 successes and 48 selectors. Eight pre-existing rustfmt differences unchanged. No guest, memory matrix, EFI, image or hardware run in this offline campaign.
- **Next decision** — subject to separate authorization, obtain exact PCH identification and time-bound evidence covering D3 transitions, concurrent resets and management agents through return from the platform integrator. Define how the holder supplies MDIC, PHY, ring and IRQ state before first access and revalidates it. D1–D4 remain separate, including initial protection, PI/GCD delegation and NVMe continuity. No contact made. The [protected owner decision](../v025-detenteur-protege/README.md) stands.

## Lineage and evidence

Branch `codex/ethernet-pcie-v025`. NovaOS `1af4f5f27eacfbbaf127d71eaafbd8220a501272`, product `5e67a3d33bd4b2cd3db11f33758270064cb2a609`, test `8b77236c591540328c1ec2d65a1a56ae9c40af5b`. Only the NovaKernel lock changed among nine, from `ae396dff56ba9bb69fea199a77187011b7dcf70e` to `077c711a174af8ef24edaa1efee7f6e1a7e712fa`. NovaDrivers `af5747080584ada2f88130b2bdcec0f74b793dea`, NovaNet `bf3f5920e43b8e17a1a4924e844ef6739a362742`.

Private archive `OS-archives/v025-cycle-i219-1312`, 48 records, manifest SHA-256 `f79df39f6319434b1aee037017d15b0e01e079eb16258eec9c77b226ae239b86`. The [procedure](reproduire.md) distinguishes initial failures, regressions and replay. Three verified assemblies (9,424, 9,425 and 9,425 files) removed with this campaign’s temporary directory after verification. Observed peak 3,255,192 KiB, evidence 2,460 KiB, archives 93,314,512 KiB. 30 GiB free reserve maintained. Image e61efb0e, ordinary Live policy, rights and suspended work preserved.
