# Attributing 82574L work to a lease · 10 December 2026

[Français](contrat.md)

The existing Q35 path copies PORTAL requests from the isolated driver. The kernel checks the PID, the private reference and the domain token (boot, group, owner, incarnation, epoch). The driver selects neither physical addresses nor routes. The NVT1 path has one TX credit and one outstanding RX offer. The broker lends a page to the engine and copies the result to the driver on collection.

Each ring has eight 16-byte entries in this profile. IOVA, slot, lengths and DD describe work within an identified queue. Extended RX write-back overwrites fields of the offer. Indices wrap. DD, the interrupt vector, the remapping index and repeated payloads carry no NovaOS generation. Interrupts prompt inspection. For MSI the guest count at DD must be positive and bounded by observed remappings with the expected source and destination. MSI-X requires its own drain at two then four. An interrupt alone returns no credit.

Before reuse, stop submissions, reconcile completions, indices and loans, mask notifications, stop engines, disable bus mastering and check pending transactions. Withdraw the route, await invalidation, synchronize the vector and check causes and tracking state. Require domain invalidations, WAIT acknowledgements, sealing and a clean incident record. Match them to the token, observed tables and actual frames. Repeated close must fail. Compare physical sets to distinguish fresh allocation, partial overlap and reuse. Intermediate CPU allocation is a separate observation.

On driver loss, software revocation must prevent collection. A delayed peer response can still cause RX DMA and an interrupt in the open interval. Keep the pages and deny readmission while drainage is uncertain. Timeout, bus cutoff alone and stable snapshots cannot establish drainage.

Scope is the closed Q35 fixture and its known sources. TGP and ALX stay excluded from physical admission. Public ABI, authority, PCIe refusals and the GM107 veto stand.
