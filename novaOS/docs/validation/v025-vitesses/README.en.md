# NovaOS v0.25.0 · Automatic Ethernet link speed selection

12 December 2026 · [Français](README.md) · [Recipe and revisions](reproduire.md) · [Results and SHA-256](resultats.json)

**All seven link speeds passed on both guest architectures in the lab.** Ten leases used two logical NET4 ports on each guest. The model fixes port and medium capabilities and changes the peer advertisements. The driver and broker calculate the best permitted common mode. An independent offline reader checks the selection and sequence of events. No physical line rate was measured on the Dynabook or MSI.

The decision of 12 December is at `cec5392de0f4d9f8e2fce2cf439a0edfd13dcb88`, in the “Vitesses Ethernet” section of `novaOS/docs/reconciliation-v0300/connectivite.md`, `proposition.md` and `novaOS/docs/architecture-ethernet/vitesses.md`. The decision branch remains separate.

## Candidate matrix

Each cell shows selection, configuration readback and activation, verified TX and verified RX in that order. **g** identifies a lease incarnation. ¹ Settled frames per architecture, summed for repeated speeds. Outstanding operations retained at shutdown are excluded.

| Mbit/s | Q35 x86_64 · Ring 3 | ArmVirt/GICv2 AArch64 · EL0 | g | TX / RX¹ |
|---:|:---:|:---:|:---:|---:|
| 10 | ✓ ✓ ✓ ✓ | ✓ ✓ ✓ ✓ | 16 | 410 / 404 |
| 100 | ✓ ✓ ✓ ✓ | ✓ ✓ ✓ ✓ | 12, 17 | 820 / 808 |
| 1 000 | ✓ ✓ ✓ ✓ | ✓ ✓ ✓ ✓ | 13 | 410 / 404 |
| 2 500 | ✓ ✓ ✓ ✓ | ✓ ✓ ✓ ✓ | 18 | 410 / 404 |
| 5 000 | ✓ ✓ ✓ ✓ | ✓ ✓ ✓ ✓ | 11, 19 | 820 / 808 |
| 10 000 | ✓ ✓ ✓ ✓ | ✓ ✓ ✓ ✓ | 14 | 410 / 404 |
| 100 000 | ✓ ✓ ✓ ✓ | ✓ ✓ ✓ ✓ | 10, 15 | 820 / 808 |

### Same ports across leases

One kernel and actor binary per ISA. Local port and medium masks remained 127. The seven bits represent the rows in ascending order, full duplex. Each lease first rejected an empty intersection before configuration. The peer then advertised the modes below. No expected speed from the offline reader reaches the guest.

| Logical port | Ring layout only | g | Peer masks | Successive Mbit/s |
|---|---|---|---|---|
| 1 | TGP | 10, 12, 14, 16, 18 | 127, 3, 63, 1, 15 | 100 000 → 100 → 10 000 → 10 → 2 500 |
| 2 | ALX | 11, 13, 15, 17, 19 | 31, 7, 127, 3, 31 | 5 000 → 1 000 → 100 000 → 100 → 5 000 |

Both ports stepped down and back up under fresh leases and driver processes. Generations 12 and 13 lost link with TX and RX outstanding. Generations 16 and 17 saw revocation before driver loss. Generations 14, 15, 18 and 19 respectively resumed on the same logical ports with fresh capabilities. Old operations and stale notifications were rejected. Retained resources were never rearmed. In-place renegotiation and outages invisible between samples remain untested.

### Traffic and closure

The three processes in each cycle, PORTAL calls, waits, wakes, pages and journals executed in QEMU TCG, Ring 3 on Q35 and EL0 on ArmVirt/GICv2. RAM models the NIC, link observation, MAC configuration and progress causes. These ports exercise no physical PHY commands, MSI or VT-d. Ring formats confer no additional speed capabilities on the I219, E2400 or 82574L.

The `lire_net2.py` reader checks the reference dialogue byte by byte at the actors in both directions, then checks the counters and digest of repeated frames. Each lease settled 410 TX and 404 RX frames, 71 434 and 71 066 bytes. The dialogue covers the existing ARP, IPv4/IPv6, DHCP, DNS, UDP and TCP cases. Per ISA, 4 100 TX and 4 040 RX settlements, 8 140 harvests, 12 duplicates and 10 wakes. The 37 purges include NET4 negative cases.

Six lots were returned once per ISA. Each of four interrupted leases retained one TX operation and one RX loan. The first ten leases accounted for 1 038 retained pages including tracking pages. The 27 additional refusal cases are separate. A notification never settles a loan and a local completion never settles the other direction.

**Observed payload rate per direction.** Per lease and size, 3 × 64 UDP round trips at 250 guest ticks/s. Calculate bit/s in each direction as `3 × 64 × bytes × 8 × 250 / sum(ticks)`. Ranges across ten leases in Mbit/s rounded to three decimal places.

| UDP payload | Q35 | ArmVirt |
|---|---:|---:|
| 16 bytes | 0.293–0.341 | 0.293–0.341 |
| 256 bytes | 2.809–3.072 | 2.657–2.891 |

The model does not pace transmission at the selected speed. TCG and tick granularity influence these measurements. Per-lease timings are in `resultats.json`.

## Implementation and compatibility

- NovaDrivers uses `silicium::Lien`, `phy::meilleur`, `preparer`, `Configuration::confirmer` and `Port::lier_ram_auto`. The driver selects the maximum from the port, medium and peer intersection, then checks resolution, duplex and readback. The copper path retains Clause 22 priorities and existing profile restrictions. Unknown bits or conflicting observations block preparation.
- NovaKernel uses `thread_probe.rs` and the [shared dialogue](../../../tests/vtd_natif/vitesses.rs). The private `ethernet-vitesses-ram` variant requires NET4. Private operations 6–9 handle the offer, driver proposal, confirmation and driver acknowledgement after ring programming. Within the 128-byte message, byte 1 identifies the port, 8..16 the generation, 16..22 the offer masks, 22..31 the observed mode and 16..25 the mode in subsequent exchanges. The broker checks SEND ownership, port and incarnation. After a successful copy it revalidates the deposit and configuration before a single activation. Traffic requires confirmation. Wrong port, stale generation, reversed duplex, conflicting confirmation and replay were exercised.
- 100 Gbit/s is 100 000 Mbit/s in eight little-endian bytes followed by a duplex byte. The full-duplex OPEN word is 200 001. SET_LINK/LINK preserves 100 000 000 000 bit/s in 64 bits. Zero, absent mode, invalid duplex and values over `u64::MAX / 1_000_000` Mbit/s are rejected on conversion. Seven modes have assigned bits. Other modes require explicit assignment and compatible profiles. The host case at 1 600 000 Mbit/s tests representation only.
- Legacy NovaNet diagnostics at `user/ethernet/service.rs:87` reject values from 65 536 Mbit/s before serializing `PortStatus`. REFUSED carries no status data. NovaDrivers `acteur.rs` uses `vers_etroit` before the two-byte OEM proposal. Opening and reading status are distinct. Host tests intercept service IPC and exercise the real Endpoint separately. The complete 100 Gbit/s service chain was not exercised in a guest.

## Regressions, incidents and limits

- Darwin ARM64 and Rosetta x86_64, each with 3 conversion and service tests, 4 fixed and 6 automatic profile tests. All 2 097 152 triples of known masks, unknown bits and invalid configurations were exercised. 55 reservation tests, 67 shared tests and 2 separate private checks per host ISA. The ABI registry retains 48 selectors. Builds combining the automatic profile with admission, passive decoder diagnostics, native VT-d or OEM RAM fail as intended. NovaFS remains pinned to `f38b6404a2b0a7b14dabf732706744b76b408ebc`.
- First Q35 candidate panicked when the new loan check required NET4 agreement from the older BAIL case. The exception is restricted to `LAB-PRIVE-RAM-01`, 0x88b5, no NET4 filter and fixed full-duplex Gigabit. A permanent regression failed before the fix and passed afterward on both hosts.
- Second Q35 candidate exited with code 255 at rank 4. The saturation probe directly imposed a link on its local port. It now has a separate identity, checks the initial loan refusal and validates its own copper plan. The 8 TX and 255 RX pressure case is separate. Both failed boots and their teardown records were retained.
- The mutation reader matched `port=1` inside `support=127`. It now targets one complete field and has a dedicated regression. The original guest logs were reread. Per ISA, 152 chronology mutations, 27 full-series mutations, 793 NET4 and 30 isolation mutations were rejected. The 54 page and 20 notification refusals have overlapping scopes.
- Both fixed NET4 controls passed on separate binaries. The 18 Q35 OEM scenarios at fixed Gigabit cover both families, variable frames, refusal at 100 Mbit/s in that profile, conflicting readback, closure, recovery and loss with debt. Five emulated 82574L cases include MSI and MSI-X. The old reader rejected the new layout before boot. Four calls moved down 22 bytes and UD2 moved up 19 bytes. The new reader pins the addresses and hashes independently. Old evidence reread identically and cross-profile inputs were rejected. The delayed case purged its wait and kept its debt. VirtIO-blk canary. MSI 3/4 and the late hardware windows remain unresolved.
- There were 27 final boots plus two early candidate stops. All four EFI key databases were checked before and after each boot. Only inactive copies were used and removed, and the lock was released. 384 MiB and one vCPU exercise the changed fixed-size path without changing resource allocation. No 4, 16, 32, 64 or 128 GiB sweep, memory pressure or general concurrency claim. The hybrid storage profile, long OEM series and ordinary boot menus do not exercise NET4 selection. No new NVMe or AHCI proof.
- Host `rust-objcopy` reported SIGABRT due to missing libLLVM. Compilation and explicit verified `llvm-objcopy` completed. All nine ELF comparisons against the previous campaign show loaded differences. In the ordinary kernels the differences fall within 16 of 29 embedded ELF ranges on Arm and 10 of 30 on x86. Their impact remains unknown. Ordinary kernels, the standalone model and two passive diagnostics have build and analysis coverage only. No general binary equivalence claim.
- The lab supplies neither initial platform protection nor a physical capability. All 40 Dynabook and 30 MSI refusals and the GM107 veto remain. No external connection, PC, USB, physical firmware change or publication. Both PCs still require physical qualification within their own hardware limits. Version 0.25.0 stays open.

## Coordination, evidence and storage

Three concurrent tasks, one integrator and one VM at a time. Representation took about 17 minutes, negotiation 16 and transitions 16. These times overlap. Total elapsed work was about 64 minutes out of 180 including delivery. Agents ran no VMs. The first negotiation work copy did not preserve file modes including NovaAuth/LICENSE. The corrected copy preserved modes and passed verification. The readers support Python 3.9 after replacing `zip(strict=True)` with explicit length checks.

NovaOS, NovaKernel, NovaDrivers and NovaNet have 8, 5, 4 and 1 local branches respectively and 7, 4, 3 and 1 worktrees including primary checkouts. One active integration task, four clean agent worktrees preserved pending publication, six older worktrees kept for the same reason and a separate decision checkout. Locally known remote-tracking counts are 1, 1, 1 and 0 excluding HEAD. GitHub counts were not refreshed because remote operations were excluded. The legacy OS checkout stayed at `accf28479ba381577ac6ab9e572b28e95fdbc26c`, with 67 local branches, 47 remote-tracking references, 11 worktrees and four pre-existing local changes. The official roadmap, `33bfa7c6` freeze, suspended work, Time Machine and CodexGUI pause were preserved.

30 GiB free required. Free space went from 293.58 GiB to 286.51 GiB immediately after cleanup, with 278.86 GiB minimum sampled. Projected build outputs were below 22 GiB. The observed private build peak was 8.01 GiB, the worktrees occupied about 1.49 GiB and the evidence archive about 272 MiB. Total archive usage includes prior work and exceeds the initial 100 GiB planning figure. Review dependencies before any separate removal. Changes in overall free space are not attributable solely to this task.

All three agent manifests, 614 files before cleanup, executables, logs and summaries were read back. The dependency check examined 933 links, 337 QCOW files, 39 campaign image files and 267 417 nearby configuration and recipe files up to 1 MiB. No consumer was identified. The `lsof` warning was for a distinct SMB share. Only `OS-build/NovaOS/vitesses-v025-1212` was removed. The shared lock was released and no QEMU VM was left running. Measurements and the final manifest are in the private archive.
