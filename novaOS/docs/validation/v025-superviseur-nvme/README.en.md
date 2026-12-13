# Checking the neighbouring device through the guest NVMe domain

13 December 2026 · [Français](README.md) · [Recipe and evidence](reproduire.md) · [Replay](relire.py)

**Q35 provided four storage leases and no reference suitable for Ethernet.** Across four boots the kernel queried each current lease three times. The first refusal was always `TitresAbsents` (missing page titles). The storage driver and clients continued reading. Three confirmed retirements and one quarantine made all four views unavailable.

**Dynabook I219-V13 — physical takeover untested. Software admission conditions unmet. Hardware feasibility undetermined.** The same applies to the MSI E2400. The passive observations reported for `e61efb0e` concern a separate product. They did not attempt takeover.

## Executed path

NovaOS `1c47985d`, NovaKernel `6100be4e`. Q35 x86_64 TCG, two vCPUs, 256 MiB, no NIC. The same ELF was loaded on all four boots. The test namespace uses a disposable, read-only 1 MiB RAW file with 512-byte sectors. The `absent` case boots without an NVMe device. Identifiers are local to one boot.

| Case | Driver / block / client PIDs and VT-d epoch | Reference refusals | READ / QEMU completions / client reads | Outcome |
|---|---|---:|---|---|
| lecture | 3 / 4 / 5 at 1, then 6 / 7 / 8 at 2 | 6 | 6 / 6 / 6 | Two retirements. Eight service pages remain pinned |
| retrait | 3 / 4 / 5 at 1 | 3 | 1 / 1 / 0 | BROKER_SEND closed after submission. No completion harvested. Five additional pages retained, readmission denied |
| client | 3 / 4 / 5 at 1 | 3 | 0 / 0 / 0 | Client exited after requesting data. No read submitted. Confirmed retirement, eight service pages |
| absent | None | 0 | 0 / 0 / 0 | Admission rejected before releasing firmware resources. No lease to query |

Each normal client checks the first and last sectors and the middle page. Together they verified 2 × 5,120 bytes. QEMU recorded 10,752 bytes including the undelivered submission. A queued completion provides no proof of collection or exact ordering against IPC revocation. QMP shows an empty context after retirement and the context with five leaves after quarantine. The kernel log separates the two retirements in the first boot.

## Sources and scope

Paths below are relative to `novaOS/kernel/src` in NovaKernel `6100be4ea2f4ca708a97bd2d76df752effedfefb`.

| Fact | Producer and check | Limit |
|---|---|---|
| Function and BAR | `hardware/nvme_domain.rs`, `discover`, `Bar::admitted` and `Origine::relever`. PCI 0000:00:06.0, 1b36:0010, 010802h, SID 48, 64-bit BAR0 at `0xc000000000`. `pci_inventory/lab_resources.rs::profile_extent` provides the profile’s 16,384 bytes. QMP corroborates the function, two class bytes and BAR | Rereading admission supplies no independent allocator evidence |
| Owner and epoch | `sched/process/nvme.rs::exercise` compares the Child, driver PID and group, checking authorization under Core. `hardware/vtd_lab.rs::Engine::attach` assigns the lease epoch. `publish` associates the DID read back with that lease. `Domain::emprunter_voisin` and `Engine::emprunter_nvme` check current state | DRHD `0xfed90000`, width 48, DID 1. The driver PID supplies the IPC epoch. VT-d generation has its own source. No identity across boots |
| Mapping | `Bar::map` and `Domain::prepare` establish two CPU pages, 8,192 bytes. `Emprunt::concorde` compares the view, returned resources and admission | Two copies of the preparation result. Neither these windows nor the five DMA leaves convey title to the four PCI pages |
| Interrupts | `Bar::snapshot` checks PCI configuration, INTx masked, MSI absent, MSI-X disabled. `nvme/queue.rs` creates a polled completion queue with IEN clear | The remapper fault MSI serves a different purpose. No verified NVMe interrupt route |
| Lifetime | `tracer_voisin` between `Domain::prepare` and `Controller::prepare`, after enabling storage and on return from supervision. `fin_suivi` checks closure and queries availability again | A borrow lasts for one boundary. Its disappearance alone cannot prove drainage. Closing a channel leaves resource ownership with the engine |

In `hardware/physical_dma.rs`, the guest calls `superviseur_nvme::observer` then `Constat::completude`. The host handoff calls `Superviseur::observer`, the same borrow and `Attribution::examiner_avec`. Both use `Dossier::exiger`. The domain check comes first, followed by titles and full coverage, independent assignment, origin, corroboration and route. The inspected NVMe path supplies no independent title registry or allocator proof. The two missing evidence types are uninhabited in this guest diagnostic. Positive validation of those inputs stays on the host. All four gaps are reported independently. The reference refusal leaves storage decisions unchanged.

The guest profile imports no test provider, installation relay or Ethernet entitlement. The absence of network preparation follows from the NIC-free composition and executed path. The preparation counter is measured separately in the host relay.

## Decision before a first takeover without frames

- **Dynabook first.** Determine with the platform integrator which manager owns the assignment and every BAR page of NVMe and I219, and how transfer and release can be verified. Require a source covering the shared unit and all aliases before first exposure, the overlap of successive protections, termination of Boot uses and exclusion of persistent agents including ME/SMM through return. No such source was identified in available evidence. Later software cannot reconstruct this history.
- **Integration conditional on this choice.** Borrow the manager’s reference at the native supervisor. Compare it against the [PCI pass](../v025-passe-nvme/README.en.md), owner, generation, domain, route and NVMe continuity. Check it through `Dossier::exiger` and `Detention::confronter` before any effect and through return. Require verifiable full coverage, invalidated on any substitution or loss, including on the last page. The Q35 domain is separate from the native registry. The 010000h entry in `physical_dma/natif.rs::installer` does not cover 010802h NVMe. No extension was implemented.
- **MSI.** Outstanding requirements include initial custody, aliases, DMI/PEG paths, GM107 non-interference, INTx masking and AHCI continuity. The 40 and 30 archived software refusals remain unchanged. Q35 confers no authority on either PC.
