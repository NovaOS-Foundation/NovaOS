# D5 · I219 custody from first access through return

13 December 2026 · [Français](README.md) · [Procedure](reproduire.md) · [Reader](relire.py) · [Conditions D1–D5](../v025-garanties-admission/README.md)

**The broker can now reject a request before its first MAC read and retain the domain if the custodian revokes the evidence before the final decision.** This path ran against RAM on Darwin. The x86_64 Live build compiles the check and has no caller for the cycle. No eligible source of platform custody has been identified on either PC.

- **Dynabook TECRA A50-J I219-V13.** Physical acquisition untested. Software admission conditions unmet. Hardware feasibility undetermined.
- **MSI GE62 E2400.** Same status. The TGP evidence does not apply to ALX. Earlier passive observations were never acquisition attempts.

## Scope of the change

The [previous cycle](../v025-cycle-i219/README.en.md) already required exclusion in its unsafe contract. `Port::lier` read FWSM and MANC before the first of seven callbacks. That order alone does not establish a defect or an unguarded physical access. The broker lacked an input for checking a custodian’s period before these reads and remembering its loss.

NovaKernel `f9591d7c5e3cbd6f89192380a088a116da606844`, under `novaOS/kernel/src/hardware/physical_dma/`. The change is private. The ABI and installation path remain unchanged.

| Boundary | Executed check | Remaining custodian obligation |
|---|---|---|
| Before `UNITES` | `natif.rs:6012–6098`. Borrow the previously established `GardeTgp` and consume the period once. Prior revocation or reuse yields `Denied` before engagement. | Establish custody before first exposure, maintain exclusion and signal any loss irreversibly. The kernel issues no attestation. |
| Before binding | `verifier_etat_oem_vide` at 5345 checks the token, current boot, available unit, group, SID and alias, holder, incarnation, epoch, nonzero DID and absence of debt, translations and route. The broker sets quarantine. `GardeTgp::confronter` checks the token, DID and `RemiseFermee::rapprocher_enfant` at 4707 for the same child, PCI identity and full BAR. | PI/GCD authority over every page and a drained domain remain necessary. Identity checks alone do not revalidate the process or its SEND capability under Core. |
| Before first MAC read | Require D0, matching PCI command with MSE, BME clear, INTx masked and no pending indication, no suspected management, free SWFLAG, zero IMS, stopped RX/TX, drain indicators and two matching plausible PHY identities. `ReposActif::conforme` at 1269 checks only supplied MDIC and PCI E4 bits here. `u.verifier` checks the unit profile, PCI identities and tables. `Mac::vue` checks leaves 0 and 0x5000. `Port::lier_surveille` at 391 checks ECAM, PMCSR and interrupt capabilities before FWSM then MANC. | Establish applicable stepping and power history, no ongoing reset or D3 exit, PHY and agent control, completed writes and IRQ silence. Neither current D0 nor PCI revision 20h establishes that history. |
| Before writing | `port_oem.rs:480–647,744`. Recheck revocation before each TGP Port access, compare management words with custodian and first pair, check rest and initial value twice. Each callback rechecks unit, domain, leaves and borrow. | Exclude competing agents between each check and access. An atomic revocation signal cannot prevent concurrent hardware actions. |
| Return | Reread after restoring the original word, execute the seventh callback and perform a final atomic exchange under `UNITES`. Clear quarantine only on full success. A detected loss stops the sequence without compensation. SWFLAG may remain held. | Maintain responsibility on failure. Restoring identical values cannot restore a revoked period. |

The borrow carries pinned facts and a one-way revocation signal. Revalidation checks consistency and reported validity without measuring PHY, MDIC or E4 again. No external callback, Core lock or IPC wait occurs under `UNITES`. The test constructor is only available to Darwin tests. Missing TGP evidence after engagement retains the domain without any Port access.

### Limits of D5

The [retirement contract](../v025-net6/contrats.md) separates masking, interrupt causes and end of use. The reused predicate requires MDIC ready without error and a readable E4 word without a flush request. An unused MDIC without conclusive evidence remains subject to a decision and fails closed. A plausible PHY identity establishes neither exact variant nor exclusion. STATUS and FFLT_DBG indicators do not establish physical drainage.

The lease checks in `NovaDrivers/novaOS/user/ethernet-pci/producteur.rs:110–145` and `prise.rs:233–274` and copper link functions in `phy.rs:193,237` have their own scope. This cycle does not negotiate, issue MDIO commands, require link up, create traffic rings or open TX/RX. The scenario has no cable, reset or wake. Successful completion involves five writes to MAC RAM.

## Execution and evidence

Base NovaOS `db322cba556cd9bfe0e114b08cda67ab9a73fcc2` with NovaKernel `077c711a174af8ef24edaa1efee7f6e1a7e712fa`. Candidate `67ac2ecc39b002f083aeded5746f92db9db05ede`. Only the NovaKernel lock changed among nine. NovaDrivers `af574708`, NovaNet `bf3f5920`. The [existing harness](../../../tests/vtd_natif/reservation.py) calls the native function inside its private module in [six tests](../../../tests/vtd_natif/garde_premier_acces.rs). Registers, the AHCI neighbor and leaf correspondence use RAM. The tests do not exercise physical page tables or establish hardware provenance.

| Interruption | Port PCI reads | MAC reads | Writes | Leaf checks | Outcome |
|---|---:|---:|---:|---:|---|
| Just before FWSM | 8 | 0 | 0 | 2 | Retained |
| Before / after setting SWFLAG | 64 | 35 | 0 / 1 | 6 | Retained |
| Before / after restoring SWFLAG | 256 | 138 | 4 / 5 | 14 | Retained |
| After final access, before last callback | 288 | 164 | 5 | 14 | Retained |
| After all seven callbacks, before decision | 288 | 164 | 5 | 16 | Retained |
| None | 288 | 164 | 5 | 16 | One success |

Counts exclude reads by `u.verifier`. The five writes target SWFLAG, IMC, RCTL, TCTL then SWFLAG restoration. Regression tests check every prefix from 0 to 457 accesses, a separate final revocation, missing evidence, expiry, 25 upstream changes and four discrepancies on presented pages. The neighbor stays intact. ALX retains its four-write cycle and rejects foreign TGP custody. The offline reader rejects six trace mutations.

**Per architecture**, Darwin ARM64 and x86_64 under Rosetta passed 73 reservation tests, 75 Ethernet tests covering TGP, ALX and 82574L, 20 cold checks and two targeted upstream tests. Suites overlap. Expected compiler errors E0616 and E0599 protect the private evidence. The general Ethernet suite skipped two private cases, with decoder checks separately rerun by `trajets.py`. Private declarations and the cold test requiring the private Dynabook table were not rerun. **40 + 30 file-based refusals**, GM107 veto, 48 selectors and 13 exclusions remain.

The x86_64 MIR contains five targeted calls inside the broker bodies without a Live caller. Inspection of the `live-admission-a8` and `photo-decodeurs` ELF files confirms the passive path. Both hashes and the inventory actor hash changed from the previous campaign. The e1000e and ALX packages are identical. Cold OEM RAM, OEM RAM and native VT-d Q35 profiles were type-checked only. No guest boot or memory matrix, image, PC, USB or EFI operation. A8 stays closed and e61efb0e intact.

Private evidence `OS-archives/v025-garde-premier-acces-1312`, 39 records. Manifest SHA-256 `fb166191b5a5cc1093a521d4a4df5fb9aee36bf6f81a80c61a44b0b5e784133c`. The `sonde*` logs are preliminary. Both candidate reviews agree. The two assemblies were verified against 9,429 and 9,430 expected files and removed after checking dependencies.

**Next decision.** Before implementing a native constructor, identify a platform authority with a revocable channel spanning first exposure through return and evidence of rest including MDIC. Its absence keeps D5 open. D1–D4 remain separate, covering the shared unit, PI/GCD delegation of 32 pages, closure of DXE uses, NVMe continuity and exclusion of persistent agents. Contacting the integrator and any physical acquisition require separate authorization.
