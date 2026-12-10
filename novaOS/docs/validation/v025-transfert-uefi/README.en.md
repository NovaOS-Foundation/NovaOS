# UEFI ownership and Ethernet handoff · v0.25.0

10 December 2026 · [Français](README.md) · [Archive results](archives.json) · [Sources](sources.md) · [Qualification](reproduire.md) · [Measurements](mesures.json) · [Checksums](SHA256SUMS)

**Decision requested.** Review a selective handoff under continuous inherited protection. Both physical admissions remain denied. No Live producer, disconnect operation, new authority, push or merge. A8 stays closed, v0.25.0 open and `33bfa7c6` frozen.

## What the archive establishes

[Independent decoding](archives.py) with the NovaOS reader matched all 32 historical file hashes, the full JSON and internal digest of 16 binary records across five campaigns. The 9,376 entries include repetitions. The older observations cannot be joined to [P25-1](../v025-passif-cible/resultats/README.en.md) as a continuous history.

| Finding | Dynabook Tecra A50-J | MSI GE62 6QC |
|---|---|---|
| Records / distinct binary contents | 8 / 5 | 8 / 3 |
| Function and child BAR descriptor | I219-V13 00:1f.6 [84400000,84420000) | Killer E2400 03:00.0 [df100000,df140000) |
| Reported translation / local root ordinal | 0 / 0 | 0 / 0 |
| EFI and post-exit native DWORD 04 in every record | 00100006 at both boundaries | 00100007 at both boundaries |
| NIC PCI_IO in P25-1 only | 43 openings including one DRIVER and one CHILD | 15 including one DRIVER and one CHILD |
| ROOT_BRIDGE_IO targeting NIC in P25-1 | one child row, one opening | one child row, one opening |
| Identifiable managing agent and DXE image | unknown | unknown |

Memory decoding and bus mastering were enabled at both observations in every record. A takeover requiring an already closed command is excluded there. Neither DMA traffic, intervening closure or reopening, nor its author follows. No command write is justified. The child descriptor bounds a future title. Root ordinal zero cannot identify an image across boots.

The PI allocator reserves a parent window. A PCI bus driver may install child PCI_IO and create the root child edge. On the function, BY_DRIVER records a managing opening and BY_CHILD_CONTROLLER another relationship to an unidentified child. The 41 and 13 remaining counts among attributes 1/2/4 cannot be interpreted as distinct drivers. No attribution to PXE, SNP, UNDI, an OEM image or EDK II.

The [probe](../../../boot/passif-cible/transport.rs) compares root/agent equality in memory. Its [summary](../../../boot/passif-cible/sonde.rs) omits these identities and keeps only aggregate counts for NIC openings. Replacing a managing agent with another can preserve those counts. The historical schemas lack the same-boot link from individual rows to the binding handle, image handle, measured image and child. Windows inventory, DMAR and R05 supply context only. Conclusions are bounded to the examined records. Per operator, Secure Boot was disabled during P25-1 and enabled afterwards. Full medium readback was omitted. No new access. Even complete agent attribution would leave SMM, management engines and autonomous masters to be accounted for.

## Transfer options

1. **Preferred selective cooperation before exit.** Under protection already in force, account for the previous manager, close the identified children and release management of this function. Preserve the bus driver, root and neighbours. Reject unknown dependencies, boot consumers, partial stop, reconnects or unaccounted exit callbacks. No such intervention was made.
2. **Closed from origin.** A verified chain could exclude competing management from the start or maintain independent exclusion through takeover. Require coverage from the first trusted pages and the full transaction history. Current observations do not exhibit an already closed function. Absence of a final driver would be insufficient.
3. **Continuous inherited guard.** Retain proven restrictive translation or equivalent hardware coverage throughout transfer. Verify actual protections, authors and routes. An opaque table or uncontrolled manager blocks takeover. A physical producer needs architectural approval.
4. Exit alone, exclusive protocol access alone, network shutdown alone and blanket bridge changes fail to establish the required combination of early protection, persistent agent exclusion, drain and neighbour preservation.

Equivalent independent technical evidence is acceptable. Without an already established guard or equivalent trusted origin, the kernel cannot retrospectively exclude modification of its first trusted pages. Hardware impossibility has not been demonstrated.

## Required changes after review

- Bind a single-use generation to boot, device, measured images and all trusted pages including tables and evidence. Establish coverage before first reliance. Account for units, groups, aliases, decoders, effective routes, caches, reservations and neighbours, including paths outside VT-d.
- Freeze submissions. Establish manager release, outstanding loans, device idle, posted writes, applicable context/IOTLB/device invalidations, interrupt routing and late notification drain separately. Require scope, generation and terminal acknowledgements. Timeouts grant nothing.
- Finish allocating inspections before the last EFI map. A stale key invalidates its binding. After the first exit attempt restrict retry to permitted memory services and exit. Never reopen protocols. Require independent coverage through notifications, retries and final success before rebinding. No Boot Services after success. Retain exposed pages.
- Verify installed mappings, interrupt destinations and neighbours under privilege. Overlap old and new protection through drain. For PMRs require actual enablement, range and unit coverage, no RMRR conflict and no gap. Capability bits, sampled PRS or DMAR alone are insufficient. Preserve shared roots.
- In NovaKernel review a trusted producer against `remise_plateforme.rs`, `hardware/physical_dma/natif.rs` and `memory/delegation_mac.rs`. Retain cold and dormant checks. The protected RAM model grants no Live origin. The single-use child read title in `mac_passif.rs` grants neither write, DMA nor IRQ rights. Separate future active authority and final lease drain are required. On loss, refuse progression, retain uncertain resources, block reuse and report any inability to contain. The broker owns release decisions.

## Critical paths

**D first.** Earlier PI classification 1 became 4097 under a refined classifier. The [parent evidence](../v025-courtier-passif/physique.md) associates the [6a000000,84420000) producer with a boot services image consistent with bridge entry points. Its name, digest and NIC manager remain unknown. LGMR was inactive at P25-1 samples. Establish exclusive delegation for the 32-page child, aliases and decoders, including planned pages 0/2/3/5. Historical FED91000 had RTPS set and TES clear. Do not follow or replace its root. Protect NVMe and reservations. Resolve initial coverage, SMM/ME, MAC/PHY and SWFLAG scope, D3 history and stepping. Then review closed takeover, bounded TGP service and withdrawal.

**M remains mandatory.** All four MAC records retain the GM107 veto. No equivalent child PI title. P25-1 separates useful +1000 from excluded MSI-X pages +2000/+3000. Obtain bidirectional routing and persistent filter evidence for A113, other PCH branches, DMI, PEG and GM107 including local windows, aliases and posted writes. Check revision-specific ACS semantics. Preserve SATA, GPU and reservations. Then review selective transfer, MSI delivery and ALX withdrawal with INTx masked and no fallback. Memory protection alone cannot cover P2P. The historical 30 M and 40 D directions remain denied.

Only after these prerequisites and recovery review could a separately authorised test cover a pinned image, isolated peer, one identified exchange and stop criteria. Reconcile submission, local completion, peer receipt and reply, local reception, IRQ, withdrawal and neighbour invariants. Network success alone cannot qualify handoff.

## Conditional additional evidence

Seek existing evidence of early coverage and transitions first, plus routing on M. If dynamic attribution remains essential, submit a separate diagnostic for review. Within one boot, use local identifiers for every handle, retain per-protocol rows with attributes, counts, agent and child, offered child protocols, binding → loaded image → path and verified identity, PI producer, parent and child GCD records and observation boundaries. Account for the probe's openings and allocations, map changes and ambiguity. No connection, active driver search, exclusive open, network shutdown or register access for name resolution. Unavailable GCD data remains unknown. Do not publish raw pointers. This could establish whether selective release is feasible. It cannot recover past early protection.

NovaDrivers now checks broker replies and consumes the cycle before offering balances. NovaOS pins the successor and carries regressions and archive replay. NovaKernel, NovaSDK, NovaNet and public ABI remain unchanged. Review the design only. No physical test requested.
