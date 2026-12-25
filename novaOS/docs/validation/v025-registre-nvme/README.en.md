# Reserving the NVMe neighbour’s PCI BAR in the OS

13 December 2026 · [Français](README.md) · [Recipe, revisions and evidence](reproduire.md) · [Offline reader](relire.py)

**The Q35 manager refuses a second request confined to the last BAR page, outside the CPU mapping.** The range list survives admission. The Ethernet supervisor still reports `TitresAbsents` as its first refusal.

**Dynabook I219-V13 and MSI E2400.** Physical takeover was never tested on either PC. Software admission conditions remain unsatisfied and hardware feasibility is undetermined. The reported passive checks on `7fde4fa2` were separate.

## Scope of the manager

In NovaKernel `6100be4e`, `pci_inventory/lab_resources.rs::check_bars` checked overlaps and discarded `occupied` on return. `physical_dma::natif::reserver` reserves a domain and `viommu_partage::reserver` arbitrates a SID. Neither retains the BARs to process a second request. The private `nvme-registre-lab` profile retains the original inventory result. Earlier profiles still discard it.

Paths below are relative to `novaOS/kernel/src` in NovaKernel `93a05b10`. The assembled candidate is NovaOS `f2f2a78e`.

| Boundary | Evidence and decision |
|---|---|
| `hardware/pci_inventory/lab_resources.rs` | `admission_nvme` checks slots and Q35 profile geometry. `inscrire` arbitrates BARs and requests with inclusive endpoints and distinct memory and port spaces. It records valid free requests in the same vector and returns `Bar` on overlap before inserting anything. Invalid caller, range and capacity have separate errors. |
| `hardware/nvme_domain.rs::discover` | The single BSP admission receives the registry before any driver lease. The inventory supplies function 0000:00:06.0, identity 1b36:0010, class 010802h and BAR0. `profile_extent` supplies the model’s size. QMP corroborates the function and region on this bench. |
| `Domain::new`, `prepare` | The registry moves into the domain. After `Engine::attach`, the PID and lease epoch are checked before `map_nvme`. Function, index, identity and full range must match. Observing the reservation also requires the current published lease and engine state. |
| `sched/process/nvme.rs::exercise` | The kernel submits the second software request using the distinct block service PID of that session. The service sends no extra IPC. The supervisor checks the precise error and borrows the reservation again at every live checkpoint. |
| `cancel_prepared`, `enable`, `retire` | Each transition revalidates the association. Confirmed retirement ends the lease binding. The PCI range stays reserved for storage while parked between leases. Rebinding requires a strictly later epoch. |
| Uncertainty or exit | Quarantine rules out reopening and invalidates the view. `Drop` keeps the registry with the engine in `RETAINED`. Abandoning admission before constructing the domain leaves the buffer allocated until shutdown. `DISCOVERED` prevents reacquisition. There is no recovery path for that buffer. |

Exclusive Rust borrowing serializes requests within this admission only. Reservation grants no capability or mapping. Storage for entries grows through `try_reserve` with an explicit `Budget` error on exhaustion. The manager rejects endpoint overflow. Testing the maximum `u64` epoch covers only the registry. The engine retains its own limit. Allocator failure was not injected.

## Acceptance

One Q35 x86_64 ELF, two vCPUs, 256 MiB, no NIC. The same four scenarios and disposable read-only media as [ece95771](../v025-superviseur-nvme/README.en.md). The bench geometry is fixed. The registry adds no device pages or CPU mappings. The 384 MiB and 4, 16, 32, 64 and 128 GiB matrix, ArmVirt, unrelated boot paths and physical hardware were outside this targeted run.

| Scenario | Driver / block / client PID, VT-d epoch | Conflicts | READ / QEMU CQE / client reads | Completion |
|---|---|---:|---|---|
| Read | 3/4/5, 1 then 6/7/8, 2 | 8 | 6 / 6 / 6 | Two confirmed retirements |
| Revocation after submission | 3/4/5, 1 | 4 | 1 / 1 / 0 | No harvest. Quarantine retains five frames in addition to the eight service frames |
| Client exit | 3/4/5, 1 | 4 | 0 / 0 / 0 | Confirmed retirement |
| No controller | None | 0 | 0 / 0 / 0 | Admission refused |

BAR0 spans 16,384 bytes starting at `0xc000000000`. The CPU maps the first 8,192 bytes. The MSI-X table and PBA pages remain unmapped. Each row below was verified four times. Ranges include the last byte.

| Checkpoint | Request | Result |
|---|---|---|
| Prepared, before `Controller::prepare` | `0xc000000000…0xc000003fff` | Full range refused, same lease rechecked |
| Active | `0xc000003000…0xc000003fff` | Last page alone refused, same lease rechecked |
| Before domain closure | `0xc000002000…0xc000003fff` | Both unmapped pages refused, same lease rechecked |
| After retirement or quarantine | `0xc000003000…0xc000003fff` | No lease view, conflict still established |

All 16 denials came from the manager. The four terminal checks distinguish losing the lease view from releasing the range. On IPC revocation after submission, QEMU observed a completion that the supervisor did not harvest. Over four boots the 30 administrative commands and seven READs match the baseline sequences. QEMU read 10,752 bytes, of which the client verified 10,240. Both successful sessions read sectors 0 and 2047, then eight sectors from 1024. No WRITE, FLUSH or extra command.

On Darwin ARM64 and Rosetta the same manager sequentially accepted free adjacent requests and refused overlapping follow-ups. Checks include the last byte, overflow, identity, epoch replacement, abandonment and a remembered loss despite apparently restored values. Host tests supply domain transition states. The guest separately exercises actual storage lease replacement. Reader mutations run offline on copies.

## Limit and proposed next decision

`hardware/physical_dma.rs::superviseur_nvme::Dossier::exiger` remains unchanged. Twelve live checks returned `TitresAbsents`. The supervisor observes the storage owner and epoch. Independent range titles, corroborated assignment, period origin and a verified route remain missing. Polling does not establish a route. No conversion from `ReservationNvme` to `TitreBar`, no Ethernet preparation and no new authority.

**Proposed next software step for Dynabook.** At the start of `Domain::new`, check the reservation held since admission against the exact CPU pages requested before `Bar::map`. Preserve the association through the last `unmap_lab_io` in `finish`. Require refusal before the first mapping for an absent or foreign reservation, and retention if the last unmap is uncertain. This private change would grant no access. It was not started in this mandate.

For Dynabook the platform must still establish custody of the shared I219/NVMe unit before first exposure and continuity of custody and of the neighbour through handback. The resource manager must supply exclusive child and page delegation. Persistent agents and routing remain open. No result transfers from Q35 to MSI’s AHCI neighbour, aliases, INTx or GM107 non-interference. This work established no such supplier and made no external contact.
