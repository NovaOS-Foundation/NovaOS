# Closed Ethernet domain and NVMe holder in one guest

13 December 2026 · [Français](README.md) · [Recipe and hashes](reproduire.md)

**Dynabook I219-V13 — physical takeover untested. Software admission conditions are unmet. Hardware feasibility remains unknown.**

**MSI E2400 — physical takeover untested. Software admission conditions are unmet. Hardware feasibility remains unknown.**

## Scope of the private profile

The private `nvme-domaine-lab` profile adds an Ethernet domain in RAM to the [holder checks](../v025-coexistence-nvme/README.en.md). Q35 has no network interface. The NVMe driver, block service, manager, client and control child run in the guest. The NVMe path creates the sole storage owner. The control child takes the role of a cold Ethernet holder without running a network driver.

| Item | Source and lifetime | Limit |
|---|---|---|
| Holders | `titre_froid` reads both processes, channels and SEND capabilities under Core. `controler_froid` checks them at decision time and on return. | Loss invalidates the period even after an earlier successful check. |
| Storage | Borrows from the same Domain and NVMe reservation. SID 48, DID 1, Q35 remapper at `0xfed90000`. Full 16 KiB PCI BAR with two CPU pages covering 8 KiB. | The local registry excludes other claims on the remaining pages. No platform delegation follows. |
| Ethernet | After the Ring 3 reply, `DomaineRam::constituer` creates a privately guarded Domain using the SEND generation, BSP boot identity and a separate increasing period. SID 8, DID 69, unaligned symbolic identifier `0x52414d5f00000001`. | TGP values are model inputs. No entry in UNITES. The NVMe remapper remains unchanged. Each DID belongs to its own namespace. |
| Decision | `verifier_etat_oem_vide` applies the checks from `verifier_domaine_oem_vide`. The OEM identity is checked separately. The historical path retains every check on its modeled neighbor. | The separate empty native registry check cannot establish that the RAM domain exists. |

In NovaKernel, `sched/process/nvme.rs::coexistence` takes the period out of its cell for exclusive examination. The UNITES guard ends before the decision under Core. The callback under Core reads immutable borrows only. The return path checks the domain and its neighbor again. A failed operation cannot restore a usable period. The end of the storage lease closes the model identity. A previous opaque identity can only be used to test rejection at the next lease.

`COEX ... vide=true` retains its meaning of an empty native registry. Separate `DOMAINE RAM` records report presence, state and closure of the private domain. The predicate requires no borrow, engine, published context, page, table, leaf, translation, route, IRQ or reserved destination. This path does not map Ethernet pages, access the MAC, issue network commands, publish DMA or IRQ resources, or take over or return a network controller.

## Candidate `b2f24d12` measurements

One x86_64 ELF, five Q35 boots without a NIC, two vCPUs and 256 MiB. All five embedded actors match those measured at `2a62731d` and delivered at `1c74711e`. Identifiers are local to each boot.

| Scenario | NVMe leases | Checks | Positive decisions | Confirmed on return | Admin | READ completed / delivered | Storage outcome |
|---|---:|---:|---:|---:|---:|---:|---|
| Read | 2 | 6 | 5 | 5 | 16 | 6 / 6 | Two retirements |
| Driver withdrawal | 1 | 3 | 2 | 2 | 6 | 1 / 0 | Five frames quarantined |
| Client exit | 1 | 3 | 3 | 3 | 8 | 0 / 0 | Retirement |
| Controller absent | 0 | 0 | 0 | 0 | 0 | 0 / 0 | No domain created |
| SEND losses | 2 | 6 | 3 | 2 | 16 | 6 / 6 | Two retirements |
| **Total** | **6** | **18** | **13** | **12** | **46** | **13 / 12** | **Five retirements, one quarantine** |

Every lease has three checkpoints at preparation, during activity and before closure. Each includes an examination before the decision and another on return. Of 36 observations, 28 found the RAM domain available for the coexistence check alone and eight found it unavailable. All 18 Ethernet reference checks stopped at `TitresAbsents`.

| RAM period | Driver / epoch | Block / client | Ethernet child / SEND generation | Previous token |
|---|---|---|---|---|
| 1 | 3 / 1 | 4 / 5 | 6 / 22 | None |
| 2, read and SEND loss | 7 / 2 | 8 / 9 | 10 / 44 | Rejected twice, once in each boot |

In the read run, the first driver exited before the last decision. The baseline recorded this early exit on the second lease. In the SEND loss run, the live child lost SEND before the decision on the first lease and between decision and return on the second. At the final checkpoint of both leases, the NVMe driver had also lost SEND. It still held SEND at those checkpoints in the earlier run. Scheduling differences left commands and results unchanged. Quarantine retained thirteen frames overall, compared with eight on normal closure. There was no reuse after quarantine.

LBAs 0, 2047 and 1024 delivered 512, 512 and 4,096 bytes per successful read lease. The controller read 20,992 bytes. The client verified 20,480. A 512-byte completion in quarantine earned no credit. No WRITE, FLUSH or additional command was issued.

## Offline reader correction

The global replacement introduced at `6b938cf6` and reused at `55794e21` targeted the first occurrence of `disponible=false`. In the new withdrawal trace, line 56 reports the RAM return and line 60 the end of the NVMe borrow. The storage reader accepted the first mutation because its fields were unchanged. The initial result is retained in `mutation-initiale`. The [acceptance reader](relire.py) now targets each producer and event. On rehashed copies, a RAM-only change must leave NVMe validation intact and fail RAM validation. A change to the end of the borrow must fail NVMe validation. The historical readers, measured kernel and original records are unchanged.

The 35 alterations at two checkpoints ran on the host. The 62 [independent reader](../../../tests/vtd_natif/domaine_nvme.py) mutations used offline copies of guest traces. Q35 exercised SEND losses and rejection of the old identities.

## I219 decision

This addresses coexistence within the private guard. Further runs without a NIC cannot establish shared physical remapping or delegation of either real function.

The first missing producer sits between PCI resource management and the NVMe supervisor. In NovaKernel, `hardware/physical_dma.rs::superviseur_nvme::Constat::dossier` receives the lease and geometry while `titres`, `preuve_bar` and `origine` remain absent. `Dossier::exiger` stops at `TitresAbsents`. The Q35 polling engine provides no usable interrupt route. The `couverture_bar` check and `TitreBar` type in `boot/diagnostic-5u/remise_plateforme.rs` are host tools.

The next useful integration would borrow revocable evidence from the resource manager that actually holds the storage assignment and exclusive rights over every page. The supervisor must compare the function, full extent, owner, generation, DID and epoch of the same boot. Any lapse or change, including on return, must invalidate the borrow. Acceptance requires verifiable coverage from this independent source and rejection of a foreign last page despite two valid CPU views. Assignment corroboration, origin and route must remain separate decisions. Copying occupancy records from `pci_inventory/lab_resources.rs::Registre` cannot meet that requirement.

The platform authority or an authenticated monitor must establish continuous custody from before first exposure, exclusive PI/GCD delegation of the child, control over persistent agents including ME/SMM and NVMe continuity on the shared unit. No such source has been established on either PC. MSI still requires alias coverage, DMI/PEG paths, INTx, GM107 non-interference and AHCI continuity. The passive `7fde4fa2` results retain their original scope.
