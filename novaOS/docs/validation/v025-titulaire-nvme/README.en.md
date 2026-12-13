# NVMe domain owner and lease retirement on Q35

13 December 2026 · [Français](README.md) · [Recipe and hashes](recette.md) · [Replay](relire.py) · [Prior host work](../v025-emprunt-nvme/README.en.md)

**Dynabook TECRA A50-J, I219-V13. Even a traffic-free takeover remains blocked.** The guest checks the actual Ring 3 driver, the lease owner and its epoch through closure. Platform custody and a complete NVMe neighbour reference remain unavailable. MSI E2400 admission also stays closed. No physical test was performed.

## Four boots, one kernel

Q35 x86_64 TCG, two vCPUs, 256 MiB, no NIC. The CD boots NovaOS. The synthetic namespace uses a 1 MiB read-only file and 512-byte sectors. The final boot has no NVMe controller. PIDs and epochs are local to one boot.

| Scenario | Driver / block / client, VT-d epoch | READ / QEMU completions / client reads | Observed outcome |
|---|---|---|---|
| `lecture` | 3 / 4 / 5, epoch 1 then 6 / 7 / 8, epoch 2 | 6 / 6 / 6 | Two confirmed retirements. Five pages returned each time. Eight service pages remain pinned |
| `retrait` | 3 / 4 / 5, epoch 1 | 1 / 1 / 0 | Driver `BROKER_SEND` closed after submission. No completion harvested. Five pages retained in addition to the eight service pages |
| `client` | 3 / 4 / 5, epoch 1 | 0 / 0 / 0 | Client exited after requesting data. No controller read submitted. Confirmed retirement, eight service pages |
| `absent` | No lease | 0 / 0 / 0 | Admission refused before firmware handover |

For each ordinary incarnation the client checks the first and last sectors and the middle page, 5,120 bytes in total. Commands, IDs 7 through 9, completion records and the client’s byte digests agree. The controller processed 10,752 bytes across seven reads. Clients checked 10,240 bytes. No WRITE or FLUSH occurred. Synthetic media hashes remained unchanged.

During revocation QEMU recorded a completion being queued. Its exact position relative to IPC revocation across the two logs is unknown. The kernel reported one submission and zero harvested completions. The driver’s POLL failed. QMP confirmed BME closed, SID 48 with DID 1 and five retained leaves. Readmission failed. In both clean retirement scenarios QMP found an empty context at the end of the boot. The kernel log distinguishes the two retirements in the first scenario. The client scenario exercises actual process exit. Isolated revocation of a single client capability was not injected.

## Origin and lifetime of the borrowed view

Paths below refer to `novaOS/kernel/src` in NovaKernel `9abc938`.

| Check | Source consulted | Limit |
|---|---|---|
| `sched/process/nvme.rs::run` and `hardware/nvme_domain.rs::Admission::origine` | PCI admission before moving the BAR. Segment 0, SID 48, 1b36:0010, 010802h, 64-bit BAR0 at `0xc000000000`, 16,384 bytes. DRHD `0xfed90000`, width 48 | The later comparison reuses that admission. QMP independently reports the function, two class bytes and the BAR. Programming interface and interrupt routing remain outside this check |
| `sched/process/nvme.rs::exercise`, after `domain.prepare(pid)` and before `Controller::prepare` | Full child identity checked against the process group, the three IPC epochs and live capabilities under Core. The IPC epoch uses the driver number | Engine provides the VT-d epoch. Repeated numbers cannot identify a boot |
| `nvme/broker.rs::Suivi::ouvrir` and `Emprunt::concorde` | Owner, epoch, SID, unit, published DID, identity, 8,192-byte CPU window, CPU addresses, IOVAs and media profile | The domain and the return value of `prepare` hold copies of one result. Two mapped pages cover half the BAR. Page titles and NVMe routing remain unknown |
| `Suivi::actif`, `fin_suivi`, `Domain::fin_emprunt` and `vtd_lab::Engine::fin_emprunt` | A fresh borrow after PCI enable and after supervision. Consumption after retirement or quarantine. Checks include last lease, DID, engine state, no pending invalidation and no remaining view | Resource ownership survives IPC closure. Loss of the view alone cannot establish drainage. Checks are limited to software boundaries |

All four leases crossed all four boundaries, with three retirements and one quarantine. Mismatches follow the existing conservative failure path. The host exercises divergent inputs and rejects double consumption at compile time. No additional hardware access, ABI change or storage driver change. Tracking in `exercise` is limited to the historical read-only modes of `nvme-lab`.

## Ethernet decision and next Dynabook step

The Ethernet connection in `hardware/physical_dma.rs::relais_froid` remains a host projection. `Superviseur::observer` and `Attribution::reference` reject all 19 inputs per ISA before preparation, including two usable storage leases. The NVMe guest does not invoke that Ethernet check. Complete historical fixtures run separately. Q35 grants no I219 takeover.

**Proposed local work.** Extract the BAR title coverage check from `remise_plateforme::partage::voisin::Detention::confronter` for reuse on borrowed inputs before the missing route stops `Attribution::reference`. Compare spans from an independent storage resource manager with the BAR retained from admission. Keep the final veto intact. Distinguish two CPU mappings from a full assignment. Reject an alien last page, a gap or an epoch change through return. Missing titles must stay unknown. This requires a separate mandate.

The platform or its monitor must establish custody before first exposure, maintain it, delegate the I219 child exclusively, end Boot use and exclude persistent agents. The storage supervisor must corroborate the boot, shared unit scope and aliases, full assignment, route and NVMe continuity through return. Availability on Dynabook remains unknown. Native PCI and bridge rules are unchanged. The MSI GM107 veto remains in force with no new evidence on aliases, INTx or AHCI.
