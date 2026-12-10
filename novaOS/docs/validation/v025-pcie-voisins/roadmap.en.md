# PCIe and Ethernet · proposed roadmap

[Français](roadmap.md) · [Qualification](README.en.md) · [Connectivity](../../reconciliation-v0300/connectivite.en.md) · [Server acceptance, French](../../reconciliation-v0300/acceptation-serveur.md)

Code references are relative to novaOS/kernel/src/hardware in pinned NovaKernel or novaOS/boot/diagnostic-5u for VT-d. Release columns propose exit criteria for review. They change no public contract.

| Area | Evidence and limit | Required for v0.25.0 | Server needs for v0.30.0 |
|---|---|---|---|
| Enumeration | pci_inventory, [ECAM](../v025-ecam-pcie/README.md), sparse functions and ranges. Inventory grants no rights | Resolve segment, RID, revision, capabilities, aliases and group for both NICs. Deny unexplained gaps | Renewable versioned multi-root inventory, exhaustion policy and concurrency |
| BARs | Type, 32/64-bit address, prefetch and windows. [PI/GCD](../pci-gcd-ressources-fixes/README.md) remains platform-specific | Reuse only proven exclusive assignments without overlaps or hidden decoders. No relocation required | Central range and reservation arbitration. Transactional reassignment only where required |
| Bridges | pci_inventory/resources, 5U bridges and groups, partial topologies | Verify each ancestor window and both directions, including peers and storage | Hierarchies, shared domains, population changes and propagated withdrawal |
| INTx, MSI, MSI-X | lab_irq, physical_dma/interruptions, net_q35. Separate modes and profiles | Prove source, route, mask, completion and drain. Deny ALX without verified MSI delivery under masked INTx. No implicit fallback | Multi-queue allocation, CPU affinity, synchronised revocation, shared INTx only with attribution |
| DMA and IOMMU | physical_dma, nvme_domain, 5U, invalidations and this joint check | Protect from first pages, pin per lease, exclude aliases, acknowledge and retain uncertain loans | Multi-unit domains, memory pressure, concurrent generations, cost and bounded recovery. ISA-specific equivalents |
| ACS and P2P | [Paths](../v025-trajets/README.md) and named denials | Resolve all relevant directions. Retain 40 and 30 denials and the GM107 veto pending non-interference | Qualify by topology and revision, recompute on change, indivisible group if separation is impossible |
| UEFI handoff | [Withdrawal](../v025-retrait-efi/README.en.md), [guard](../v025-garde-efi/README.en.md), virtual execution | Control actual allocators, holders and persistent agents. Revalidate each EFI retry and kernel handoff | Multi-service handoff, generation records and autonomous refusal on reboot |
| Power | Bounded management and PMCSR checks in port_oem. No general manager qualified here | Require an admissible stable state, deny uncontrolled transitions, handle link loss without extending a lease | Preserve or revoke rights on suspend. Re-admit on resume if supported |
| Reset | Lab profile-specific paths with no general reset authority | No shared reset. If needed prove scope, idle and restoration. Otherwise quarantine | Function or group recovery with degraded service policy and refreshed inventory |
| Hot-plug | No general service demonstrated. QMP creation trials only check fixture options | Fixed controlled population. Unexpected arrival or loss requires withdrawal and retention. Dynamic attachment unnecessary | Safe surprise removal and lease invalidation on removable platforms. Full dynamic insertion depends on server needs |
| Neighbours | Independent table checks and witnesses in this phase | Preserve Dynabook NVMe and MSI SATA including rights, interrupts, data and EFI dependencies | Concurrent services, neighbour failures, load, corruption-free recovery and measured availability |

## Integration order

1. **NovaKernel** owns inventory, resources, generations and interrupts. Bind group identity to the same protection generation on admission. Freeze new operations on loss and retain resources pending drain. Table checks alone never grant ownership.
2. **NovaDrivers** can proceed separately on MAC/PHY sequences, negotiation, link changes, bounded rings, completions and loan balances. Exercise denial, driver loss and link transitions in isolated processes. Keep NVM read-only and require a valid lease for active operations.
3. **NovaNet** can independently prepare reconciliation at existing interfaces. Verify static before automatic configuration, ARP and NDP, IPv4 and IPv6, bidirectional UDP and TCP, DHCP renewal, DNS and absent or inconsistent responses. Retain each service version and scope including lab limits. Models cannot qualify physical cards.
4. **NovaOS** pins candidates, reconciles an independent peer against driver and broker observations and verifies neighbours and withdrawal. After a separate physical decision, start with a bounded Dynabook exchange and require the same evidence on MSI. Then require full protocol coverage, link loss and return, shutdown and restitution on both.

Server qualification then covers continuity, network policy and applicable failures under the [pre-stable milestone](../../reconciliation-v0300/jalon-prestable.en.md). This proposal adds no universal BAR allocator, blanket sleep support or universal hot-plug obligation to the frozen scope.

## Separate Ethernet acceptance criteria

| Decision | Required observation on each authorised machine |
|---|---|
| Admission | Same incarnation throughout, protection from first loans, preserved neighbour. No lease if any platform condition is missing |
| Link and frame | MAC/PHY negotiation, coherent addresses and bounds. Correlate TX, local completion, peer receipt, reply and RX. Distinguish frame loss and returned credit |
| IPv4 and IPv6 | Correct interface addresses and routes, ARP or NDP as appropriate, bounded ICMP exchange and rejection outside scope |
| Configuration and DNS | DHCPv4 and DHCPv6 within documented profiles, renewal, expiry, separate IPv6 route checks. DNS A and AAAA, missing, invalid or late response. No reuse after withdrawal |
| UDP and TCP | Both directions on each stack, matching payloads and counters, deadlines and closure. Distinguish lost datagrams, retransmission and duplication |
| Loss and recovery | Stop submissions, settle RX/TX loans and IRQs or retain in quarantine, verify neighbour and require valid readmission |

Proposed first lab increment without physical claims. Connect a frame from each isolated profile actor to an existing NovaNet operation and back. Require per-incarnation correlation and rejection after withdrawal. Document transport limits before any interface decision. No implicit change of rights.
