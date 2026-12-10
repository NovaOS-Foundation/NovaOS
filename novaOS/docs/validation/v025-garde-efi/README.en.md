# Protecting the first loan through EFI withdrawal with VT-d

[Français](README.md) · [Revisions, tests and replay](reproduire.md) · [Sources](sources.md) · [Measurements](mesures.json) · [Isolation](isolation.json)

**Proposed decision.** Accept the result only for the Q35 TCG x86_64 fixture. Keep both PCs denied. Even a favourable verdict returns no page to the allocator and grants no Live rights. A8 stays closed, v0.25.0 remains open and the 33bfa7c6 freeze stands.

## Executed path

The privileged [EFI producer](../../../tests/efi_cooperation/src/unite.rs) runs only in the lab. OVMF starts the PE. Two test bindings share an image. The UEFI dispatcher actually calls both Stop stages. A read-only RAM GPT lets Limine start the standalone kernel without giving a disk controller a broad domain. Neither I219 nor E2400 is emulated. The management handles are fixtures. The producer explicitly associates a QEMU EDU function with the loan.

1. Coverage has a defined start. OVMF leaves Command at 7 on both EDU functions. The fixture requires fresh idle devices with no preceding DMA command under this closed model. It disables bus mastering, masks INTx, checks registers and reserves eleven NVS control pages. Earlier firmware allocations remain outside coverage. There is no live replacement of an active root.
2. The producer installs a root with no present context, queued invalidation and interrupt remapping with compatibility disabled. It explicitly publishes 64-byte lines with barriers on this profile without ECAP.C. After the first WAIT and verified activation, it reserves three NVS pages for the record, loan and witness. The first loan follows bounded grants and a second WAIT.
3. At IOVA 0x1000, 00:04.0 (SID 32, domain 1) can only read page 0x6001000. Function 00:05.0 (SID 40, domain 2) can read and write page 0x6002000. Routes 1 and 2 check the SID and deliver vectors 225 and 226. Transfers and MSI are triggered separately. The target read translation is observed. No independent comparison covers the target EDU internal data.
4. After one read and one target interrupt the producer stops target traffic before Stop. The context and route remain installed during callbacks. The neighbour completes five round trips with distinct markers and five handled MSI, before Stop, inside child and parent callbacks, on return and after target invalidation. The CPU descriptor can be freed. Five attempts to reallocate the payload through EFI fail and its pattern survives at observed boundaries. The three block interfaces and monitored openings stay stable.
5. Withdrawal clears the target context, leaf and route. Descriptors request context, IOTLB and interrupt entry cache invalidation with read/write drain according to CAP. WAIT writes sequences 4353, 4354 and 4355 for generation 17 to distinct slots. QEMU broadens context cache invalidation to the unit. The neighbour translation and route persist and work afterwards. The fixture deliberately parks the neighbour before EFI exit.
6. After the exit callback and Limine handoff, NovaKernel independently reads registers around a copy, checks all eleven pages, the witness and the NVS record. Control addresses are fixed by the profile. The supervisor resume signal grants no rights.

## Independent observation and denials

The [QMP observer](../../../tests/efi_cooperation/observation.py) pauses the guest ten times per boot. It reads memory and registers before and after allocation, before the loan, before Stop, inside both callbacks, on return, after withdrawal, in the EFI exit callback and in NovaKernel. It independently reconstructs tables including absent entries. The [reader](valider_garde.py) correlates samples with VT-d engine events, EFI openings and kernel serial output. It checks ordered command writes, consumed descriptors, WAIT stores, translations and MSI destinations. No disable was recorded during this interval.

| Case at 384 MiB | Distinguishing observation | Kernel decision |
|---|---|---|
| 0, 3 | Complete withdrawal, including early return request in case 3. All three acknowledgements present | FERME_RAM, pages held |
| 1 | Child detached, parent error, two remaining openings | Quarantine |
| 11 | Aggregate success with three remaining openings | Quarantine |
| 4 | Model DMA debt despite unit acknowledgements | Quarantine |
| 13 | Model callback injected after sealing | Quarantine |
| 15 | Final WAIT deliberately omitted in the actual queue. Head and tail both reach 176. RAM balances alone would allow closure | Quarantine, negative kernel table and acknowledgement check |

Case 15 distinguishes queue consumption from acknowledgement. Physical acknowledgement loss was not exercised. Manager claims, model residual transactions and the late event remain simulated. QMP is external to the producer but shares QEMU with the VT-d engine. Samples, trace and closed fixture code support continuity on this path. They cannot detect every transient table write between reads or a hidden agent. No forbidden DMA transaction or MSI from a wrong SID was injected into a device. Permissions were read back and corrupted traces rejected offline. Physical cache coherence, PCIe fabric drain, cross-boot freshness and SMM control remain unproven. There is no continuous IRQ service claim after parking the neighbour and no visibility into each internal Limine retry.

## Drivers and machines

NovaDrivers strengthens the private masked closure check. Missing, inconsistent or changing aligned Command/Status readback, or a pending interrupt even with INTx masked, blocks return. No W1C write. TGP also requires stable FWSM/MANC across sealing and retains the SWFLAG check. RAM reader regressions cover missing status, pending status, management change and loss of SWFLAG. A clear bit alone guarantees neither MSI delivery nor quiescence. A provider without observations fails closed. Neither EDU nor the isolated actors exercise this check on silicon.

**Dynabook Tecra A50-J, I219-V13.** Keep [40 denials](../v025-trajets/trajets.json). Establish protection from the first real pages and control of allocations by B117 and other agents identified by [P25-2B](../v025-p25-2b/resultats/README.md). Require PI/GCD authority and exclusive BAR ownership, resolve decoders, aliases, SMM and ME. Preserve H72/NVMe and root H406. Establish MAC/PHY idle, SWFLAG, IRQ ownership and terminal drain.

**MSI GE62 6QC, E2400.** Keep 30 denials and the GM107 veto. Resolve both directions of ACS/P2P paths, aliases, decoders and GPU non-interference. Bound B51 and preserve B72/H219, H23 and SATA per [P25-2](../v025-p25-2/resultats/README.md). Require equivalent initial protection, MSI delivery with INTx masked, MAC/PHY stop and drain. EDU MSI does not establish these ALX properties.

**Next decision.** Introduce an emulated PCI storage neighbour with a bounded domain, witness reads and IRQ checks around Stop. Then exercise a second generation and EFI retries, withholding reuse until closure is verified. Each platform still needs demonstrated guard origin and control of all allocators before delegating Stop. Otherwise keep denial. Only after controller-specific qualification, submit a bounded exchange with peer reconciliation and verified withdrawal. No physical run is requested here.
