# v0.25.0 · Full guest rings under a lease

[Français](README.md) · [Recipe](reproduire.md) · [Balances and hashes](resultats.json) · [Witnesses](temoins.json)

## Scope on 11 December 2026

Relative to NovaOS `904642adccf18a82eba0938f4101dee6ff4c7a65`, the broker now owns complete pages instead of just the current slot. On both architectures the isolated driver proposes its plan over PORTAL. The kernel checks resources, programs the model, reads it back and copies the response before arming. Station, driver and software peer have separate address spaces. The calls, allocations, exchanges and process exits run in the guest. The card registers, translations, causes and acknowledgements remain simulated. Both profiles run with `-nic none`.

| Executed revision | Identity |
|---|---|
| NovaOS | `977c8c8bbdd65d0ab706d3fa3932a08a3f6259f3` |
| NovaKernel | `fe9c48d1a1f8d05d3f32aa0ac161600309d32844` |
| NovaDrivers | `a06e57caa4de18776c406208b76339e7399a2721` |
| NovaNet | `2ec802c3eac30bafda509eaa32a383b2714567de` |
| Receipt SHA-256, nine locks | `f33c771b923079c734e5b7018cd01fac2903d9d253efa3e1ec15ab7669deadfa` |

Only the Kernel lock advances. NovaOS also changes the lab actor, scenarios, readers and negative checks. NovaDrivers profiles and driver already provided the required dimensions.

## Contract

In NovaKernel, `novaOS/kernel/src/sched/process/ipc/thread_probe.rs` contains the `KernelFrame` registry, `Banque::{plage,complet,case,pret,mouvement,solder,vide}` and retirement. Ownership includes generation, channel, private frame and family. The broker checks the holder and capability. Kernel-only CPU aliases are audited against the three address spaces in batches of 24 (`memory/user.rs`). Logs encode contiguous runs and discontinuities of guest aliases. The reader expands these and checks collisions against retained frames.

| Model | Rings of 256 slots, device permissions | 4 KiB frames |
|---|---|---|
| TGP | 16-byte TX and RX, read and write | 2 + 256 + 1 private |
| ALX | 16-byte TPD and 8-byte RFD read, 16-byte RRD write | 3 + 256 + 1 private |

The 256 data frames cover two sets of 256 buffers of 2,048 bytes. TX is read, RX written. This geometry bounds the registry at 259 entries. One operation per direction. Before exposure the broker checks zero origin, checked arithmetic, alignment, exclusive end, role and translation of every page. During a loan it checks rank, descriptor address and the full 2,048-byte range with permissions. The model uses actual registered pages for descriptors and payloads. The ALX TX consumer stays separate from TPD memory. The normalized 16-byte descriptor in the 128-byte PORTAL message remains unchanged.

Settlement checks completion before credit and clears settled ranges. After exit and revocation, release also requires checking all pages including padding and removing translations. Uncertainty retains frames and registry. NET4 counts three heap allocations per retained lease. NET3 reserves four retention slots. NET4 covers four outstanding cases and 27 terminal refusals. These are scenario limits, with further admission refused on exhaustion. No identical frame reallocation assumed.

## Geometry correction

In `d029d9da121fd9a48b459d91e6b0f387e899865c` (Kernel) and `1bd33d4189aa1f8608e046cd0ec7b4b6a614a380` (NovaOS reader) the 16-byte wire stride was applied to ALX RFD. Addresses diverged from index 1 and exceeded the useful extent from index 128. The old model held one slot. No physical overrun observed. This run supersedes historical RFD addressing claims. Independent identity, IPC and accounting evidence stays attributed to its original revision.

Independent layout reference, NovaDrivers `novaOS/user/killer-e2400/profil-cpu.toml`, lines 10–15. The [reader](../../../tests/vtd_natif/lire_pages.py) reconstructs words, ranks and addresses. At one-based ranks 255, 256, 257 both guests report hexadecimal TPD `1fe0/1ff0/1000`, RFD `27f0/27f8/2000`, RRD `3fe0/3ff0/3000`. The last RFD occupies [0x27f8, 0x2800). The kernel rejects 16 bytes at that address and any start at 0x2800. Rank 1 is rejected while rank 257 occupies slot zero.

## Per-boot results

Q35 x86_64 Ring 3 and ArmVirt/GICv2 AArch64 EL0, single CPU, TCG. NET3 and NET4 at 384 MiB, NET4 also at 4 GiB, first rebuilt then paired with the same kernels and actors per architecture. The second size checks the placements actually obtained. No pressure or forced high placement. 16, 32, 64 and 128 GiB omitted because the profiles bound the population, conversions are checked and generic allocation and translation algorithms are unchanged.

| Scenario | Per applicable VM |
|---|---|
| All, generations 10 and 11 | Injected exhaustion after 129 real acquisitions. All 129 returned before exposure, then a full reservation. |
| NET3, 10–13 | Four long dialogues, two releases and two retained leases with debt. |
| NET3, 14–19 | Per family, idle, one ARP exchange and three sends with no reply. Six releases. |
| NET3, 20–21 | One pair followed by corruption of RX slot 200 after close. Two retentions despite zero debt. NET3 total of 1,038 retained frames including private frames. |
| NET4, 10–19 | Ten long dialogues. Actual forced driver exits in 12, 13, 16, 17 with outstanding TX and RX. In 16 and 17 an RX translation is removed or redirected at rank 405 and access denied. Recovery with distinct resources in 14, 15, 18, 19. Six releases. |
| NET4, 20–34 | Fifteen refusals before arming covering guard, plan, partial loss, readbacks, suppressed reply, residual cause and ALX latch. INTx masked. |
| NET4, 35–46 | Per family, missing middle or final RX page, wrong final direction, misalignment, end overflow and alias to a held frame. Zero stores. Two revoked repeat calls per refusal. NET4 total of 8,045 retained frames, four neighbors preserved, further admission refused. |

Per long dialogue, 410 TX and 404 RX settled, 71,434 and 71,066 bytes. Ethernet, ARP/NDP, IPv4/IPv6, DHCPv4/v6, DNS A/AAAA, ICMP, UDP and TCP. The reader reconciles the three processes, cumulative digest of repeated UDP payloads and balances. Extra injected debts stay separate. Each boot matches the architecture-specific reference for all 1,771 BAIL lines.

Per NET4 log, 54 page mutations, 783 dialogue mutations, 30 isolation mutations and 10 ordering mutations rejected. NET3 counts are 31, 196, 30 and 12. These use offline copies. Darwin ARM64 and x86_64 Rosetta each ran 54 ordinary tests and two separate private tests. Readers checked 36 programming cases, 76 short closures and 103 historical cases. Kernel/Drivers successor and registry checks passed, 257 functions, 48 selectors, 12 FR/EN pairs. The 70 PCIe refusals and GM107 veto remain in effect.

## Comparison, failures and witnesses

The standalone 4 GiB rebuild (`grand`) has the same actors and receipt as the 384 MiB build but different kernel ELF files, even after stripping on Q35. Cause undetermined. The strict binary comparison failed. Both logs remain distinct. Two additional 4 GiB boots (`paire`) reuse the exact 384 MiB binaries. Matching them is mandatory, including per-generation decisions. The eight family boots cover 84 armed leases, 52 releases, 32 retained after arming including 24 forced exits, and 162 retained refusals before arming. Each VM starts afresh.

Preflight 3 failed on Q35 at generation 16 (exit 255). The filter rejected the synthetic test frame. A permanent negative test checks refusal without engagement, then the positive path uses a real ARP request from the stack. See [provenance](provenance.md). Arm replay requires lab Python. The offline reader loads its recipe under a distinct name to avoid colliding with the historical NET6 module `campagne`. Both reader failures were resolved with the original traces.

The rebuilt witness kernels differed from the previous lot. Separate Q35 reruns at 384 MiB covered eight cases per NVMe and AHCI controller, including autonomous read, error, missing IRQ, timeout, interruption, incorrect content and two EFI refusals. Twelve 82574L cases, 30 mutations rejected. Long run of 611 TX, 608 delivered, 319 RX. MSI 2/2 then 4/4, MSI-X 4/4 then 4/4. The historical MSI 3/4 remains unexplained. These witnesses exercise no TGP or ALX DMA.

## Limits

Two windows remain unproven, death between consumption and DD, and actual late DMA or IRQ completion after sealing. Lab execution grants no hardware authority. Retain refusal pending [platform guarantees](../v025-retrait-court/plateformes.md). Dynabook requires initial DMA protection, PI/GCD ownership and exclusive BAR, control of SMM/ME/Runtime agents, UEFI handoff, NVMe preservation and MAC/PHY idle with SWFLAG. MSI requires early protection and handoff, bidirectional DMI/PEG and local separation, GM107 non-interference, SATA preservation, MSI drain with INTx masked and ALX idle. No physical communications or boots attempted. A8 closed, v0.25.0 open.
