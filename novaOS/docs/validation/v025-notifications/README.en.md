# v0.25.0 · Ring notifications under a lease

[Français](README.md) · [Provenance](provenance.md) · [Recipe](reproduire.md) · [Results and hashes](resultats.json) · [Full rings](../v025-pages-anneaux/README.en.md)

## Decision on 11 December 2026

At `d0cab0e924ff2177bd769f3a598e1a0c656d92c7`, the test driver inferred a cause from the length reported by the peer after returning credit. The broker now observes progress in the leased pages, notifies the isolated driver and checks delivery state before retirement. The driver decodes the message and reads the slot. TX credit and RX loan return still require descriptor validation and privileged settlement.

| Measured input | Revision or SHA-256 |
|---|---|
| NovaOS | `09317c4ddbd169ec624d6ac748b81a4d459782ab` |
| NovaKernel | `db59f6da6b7187e3448488669130d39ebae37146` |
| NovaDrivers | `a06e57caa4de18776c406208b76339e7399a2721` |
| NovaNet | `2ec802c3eac30bafda509eaa32a383b2714567de` |
| Shared receipt, nine locks | `6ee52aff93d1ab98b651c6e8e07bc1ec5d2ebf16fa01a1c068bbd1de6652feef` |

## Executed path

- In NovaKernel `novaOS/kernel/src/sched/process/ipc/thread_probe.rs`, `commun::appel` handles peer deposits through PORTAL. After the last fragment of operations 23/27, `Livraison::verifier` and `publier` check lease origin, holder role and key, private RECEIVE root, INTx mask, phase, link and translations. The broker reads the committed slot and the ALX consumer again. Independent TX and RX ranks, one outstanding operation per direction, 256 slots, TGP 16 bytes, ALX TPD/RRD 16 and RFD 8.
- The model generates TGP TX/RX 1/128 with ICR read clearance and ALX 32768/65536 with observed bits cleared upon descriptor readback (W1C). The driver checks the NovaDrivers `Port::irq` decoding. The saved cause is separate from the register. INTx remains masked. No NIC MSI or APIC/GIC end of interrupt was observed for these events.
- Actual guest IPC and scheduling run `Domain::add_notification`, `signal_heads`, `Core::flush_ipc` and RECEIVE. The [test driver](../../../tests/ethernet_pci/net2/courtier.rs) receives a root without SEND, checks the message and waits up to 2,500 ticks for a normal notification. Operations 24/28 read the pages. The broker accepts 32/33 only in the expected state. The peer still announces the response length.
- Normal close checks bits, cause, register, balances and loans. Under the same exclusion, driver death removes waits and destroys its root. `verifier_retrait` checks object destruction, absence of waiters and old key rejection before `Suivi::sceller`. There is no hardware interrupt route. Synchronization and purge cover the synchronous software path and its wakeup.

## Results per boot

TCG, one CPU, `-nic none`. Each row ran separately on Q35 x86_64 Ring 3 and ArmVirt/GICv2 AArch64 EL0. Both families are counted together. The six measured boots exclude four preflight boots.

| Profile | Leases purged | Checked blocked → ready transitions | Missing notification timeouts | TX + RX collected | Leases returned | Frames retained at end |
|---|---:|---:|---:|---:|---:|---:|
| NET3 384 MiB | 12 | 6 | 4 | 3,270 | 8 | 1,038 |
| NET4 384 MiB | 37 | 10 | 10 | 8,140 | 6 | 8,045 |
| NET4 4 GiB, same actors and kernels | 37 | 10 | 10 | 8,140 | 6 | 8,045 |

One missing notification and one extra delivery cancel out in long-run counts. The [reader](../../../tests/vtd_natif/lire_notifications.py) checks ordering against slots and balances, identities, bits and acknowledgements. Ranks 1–5 and 255–257 are detailed per direction. The guest verifies the other operations and total counts. Wakeup counts include only instrumented transitions.

| Case | Observed scope |
|---|---|
| First TX | Stale generation and opposite source rejected before delivery. The bit precedes RECEIVE. The previous generation is from the same family when available. |
| Second TX | The peer waits up to 4,096 retries for a blocked driver. Same thread, same IPC cookie, actual transition to ready under lock, followed by driver processing. |
| Third TX | Injected mask, pending cause. The first valid read unmasks and returns WOULD_BLOCK without credit. Collection follows receipt. |
| Fourth TX | Delivery suppressed by the model. Actual two-tick RECEIVE timeout, debt preserved. The driver polls the available descriptor. |
| Fifth TX | 64 repeats retain one rank. IPC coalesces bits without a FIFO to exhaust. One duplicate after settlement is consumed without credit. A second settlement fails and a further wait times out. |
| NET3 | No traffic, one ARP pair and three unanswered TX per family. Two losses with debt and two inactive-slot alterations prevent return. |
| NET4 | Four forced process deaths with one debt in each direction, two with a pending extra bit and a translation fault (16/17). The injected bit before death represents no new completion. Purge with retention. The 27 programming or admission refusals remain terminal in this profile. |

Each long dialogue runs Ethernet, IPv4/IPv6, DHCP, DNS, UDP and TCP (410 TX and 404 RX, 71,434 and 71,066 bytes). The 20 notification mutations per trace are offline tests. Existing readers separately reject 30 isolation, 31/54 page and 196/783 dialogue mutations per NET3/NET4 trace respectively, plus 12/10 ordering mutations. Trace mutations are never counted as hardware faults.

## Regression scope and limits

Darwin ARM64 and x86_64 under Rosetta passed 54 general tests each. The two private-input tests use the separate inventory and passive report checks. The readers checked 36 programming cases, 76 short retirements and 103 historical cases. Balances, locks, 70 PCIe refusals, GM107 veto, 48 selectors and 12 documentation pairs were checked. Compiling the standalone profile does not execute this guest path.

The only supplier change is in test code gated by `ethernet-net3-ram` or `ethernet-net4-ram`. The actor is gated by `net3_ram`. No shared IRQ or IPC implementation, 82574L, NVMe or AHCI consumer, or other supplier lock changed. [Historical witnesses](../v025-pages-anneaux/temoins.json) remain attributed to NovaOS `1f4961b3ebfb762e209aab41d3193f0fd9019887` and Kernel `fe9c48d1a1f8d05d3f32aa0ac161600309d32844` based on unchanged paths. No new binary result for those witnesses. No change to address handling, allocator or geometry justified replay at 16, 32, 64 or 128 GiB. Neither RAM size establishes high placement or pressure. The previous rebuild discrepancy remains open.

The advance covers guest notification and retirement. The connection to an admitted NIC source, actual drainage and [platform guarantees](../v025-retrait-court/plateformes.md) remain open. Dynabook requires initial DMA protection, PI/GCD and BAR exclusivity, persistent agent control, UEFI handoff, NVMe preservation and MAC/PHY idle with SWFLAG. MSI requires initial protection and handoff, bidirectional DMI/PEG and local separation, GM107 non-interference, SATA preservation, ALX idle and MSI purge with INTx masked. MSI 3/4 remains unexplained. Death between TX consumption and DD and late DMA/IRQ after sealing remain untested. No physical test. A8 closed, v0.25.0 open.
