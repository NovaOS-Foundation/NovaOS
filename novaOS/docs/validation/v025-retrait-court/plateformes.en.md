# Platform decisions · 10 December 2026

[Français](plateformes.md) · [Short retirement](README.en.md)

**No new evidence covers either actual boot.** Keep both denials. Missing documentation does not establish hardware impossibility. All machine observations are historical. Handle numbers are local to one boot.

## Two refinements to the evidence request

* Ask for the design and compliance record bound to board, stepping, measured firmware and boot settings. [Microsoft OEM guidance, 5 November 2020, pre-boot DMA protection](https://learn.microsoft.com/en-us/windows-hardware/design/device-experiences/oem-kernel-dma-protection) separates pre-exit buffer protection, bus master exceptions, restoration of power-on IOMMU state and subsequent reserved-region restrictions. This is a Windows design requirement. Even claimed compliance leaves ownership of each page during the transition and applicability to NovaOS unresolved. Require verifiable coverage from first exposure through allocation, UEFI stop, exit attempts, autonomous handoff, revocation and acknowledged drain. For every master and alias prove effective filtering or inhibition with prior accesses drained. Include IRQ routes, reservations, failure and indefinite retention under uncertainty.
* [PI 1.8 II §7.2.4.5](https://uefi.org/specs/PI/1.8/V2_Services_DXE_Services.html) defines an address query. Request all successive descriptors covering the BAR, bounds, type, attributes, allocating image and beneficiary device, authenticated handle correspondence, authority to transfer and exclusion of competing decoders. A null field or a bridge allocation leaves child ownership open. [UEFI 2.11 ExitBootServices](https://uefi.org/sites/default/files/resources/UEFI_Spec_Final_2.11.pdf#page=288) allows partial shutdown at the first call. Exit events need not repeat on retry. Establish the graph beforehand, keep protection in place, invalidate stale observations and bind the accepted final map to that continuous protection. Do not rely on a fresh DXE query after failure.

Implementation on these BIOS versions remains unknown. Equivalent technical evidence is acceptable, including a verified configuration chain with trusted observation throughout. A final photograph, DMAR flag, successful disconnect or Windows status cannot cover the interval.

## Dynabook TECRA A50-J first

[Dynabook manual 960-946 rev. 00, 6 July 2021, §1.1 figure 1-2](https://aps2.support.emea.dynabook.com/kb0/MAN1604010000R01_MM_A50-J.pdf#page=7) identifies the board family. Handoff on reported BIOS 2.90 remains unspecified. See [passive records](../v025-courtier-passif/physique.md), [P25-1](../v025-passif-cible/resultats/README.md), [P25-2B](../v025-p25-2b/resultats/README.md) and [Intel references and limits](../v025-obstacles/sources.md).

| Decision | Available | Missing evidence and consequence |
|---|---|---|
| Accept the origin | I219-V13 8086:15fc rev. 20 hex. Shared FED91000, RTPS observed, TES clear, ten enabled masters at capture. | Require the chain above for each master including NVMe. Protected-region capability leaves actual use and continuity unknown. |
| Permit first BAR read | The 32 pages from hex 84400000 fit the parent window. LGMR was inactive at capture. | Require PI/GCD child ownership throughout and a silicon-specific map of fixed and secondary decoders and aliases. Verify actual states and stability. Keep 40 denials. Intel 631120-002 §8.1.5 gives size. |
| Consider takeover without transmission | B117 on H82, child H61, two bindings linked to I162. Some GET uses remain aggregated. | DXE records or equivalent evidence must resolve residual dependencies and retention through Stop. Preserve H406, the H72 branch, NVMe domains, routes and reads. Require selective disconnect and observed drain. |
| Consider link operation | No continuing quiescence established. | Require bounds and exclusions for SMM, ME, Runtime and wake agents throughout. Check stepping and D3 history against Intel 630747-015 erratum 14, then copper arbitration, MAC/PHY idle and SWFLAG under protection. The semaphore alone cannot establish these properties. |

**Draft only, unsent.** For this board and BIOS 2.90, what verifiable records bind DMA/IRQ filtering or drained inhibition from the first page, each EFI exit attempt and exclusive ownership of all 32 BAR pages and MAC/PHY to the boot? How can selective stop, buffer retention, bounds on persistent agents and NVMe continuity through release be verified?

## MSI GE62 6QC

Historical BIOS E16J5IMS.11D needs confirmation for the target boot, as does Dynabook 2.90. The [undated MSI LAN specification](https://www.msi.com/Laptop/GE62-6QC-Apache/Specification) advertises Killer E2400. Board routing remains unspecified. See [P25-2](../v025-p25-2/resultats/README.md) and [Intel routing passages](../v025-trajets/sources.md).

| Decision | Available | Missing evidence and consequence |
|---|---|---|
| Accept origin and ownership | 1969:e0a1 rev. 10 hex. FED91000 shared with SATA and GM107. Nine enabled masters at capture. | Same interval requirement, separate MSI evidence for firmware, persistent agents, allocations, topology and decoders. |
| Lift a path denial | A110/A113 report ACS 000f with clear control at the corrected offset (Intel 332692-015 erratum 23). Intel 332986-012 §2.2 permits some posted VC0 writes from DMI to PEG0. | Ask board and silicon integrators for effective forwarding both ways, including local paths, aliases, special windows, GPU, DMA, MMIO and IRQ, with verified stable settings. Require demonstrated exclusion or compulsory traversal of adequate protection. Disjoint windows or one-way read restrictions are insufficient. Keep 30 denials and the GM107 veto. |
| Preserve storage | H32, B51/I51, child H6. | Resolve outside users, prove selective stop while preserving H219/B72, H23 and SATA resources. Verify independent kernel read progress and integrity with no extra writes. |
| Permit link operation | MSI-X table and PBA observed outside the examined page. | Require remapped MSI delivery with INTx masked, cleared residual causes and drained ALX queues and MAC/PHY. No implicit fallback. |

**Draft only, unsent.** For the GE62 6QC, E2400 and historical BIOS E16J5IMS.11D, what rules and verifiable states exclude GM107 and peer interference in both DMI/PEG directions and locally, including posted writes? How can they be tied to the boot, initial protection, Ethernet ownership, IRQ, selective stop and SATA continuity?

## Decision

Seek existing platform records first. Otherwise decide separately whether to request documentation, Dynabook first. No contact or test requested here. Without applicable evidence no new physical read is proposed. Only after review decide privileged integration and then each physical stage on an identified candidate. First a bounded non-destructive read if needed, then takeover and return without transmission, then an isolated exchange and Ethernet, IPv4/IPv6, DHCP, DNS, UDP and TCP qualification with storage witnesses and safe return on **each** PC. Stop and retain on loss of protection. External timing unknown.
