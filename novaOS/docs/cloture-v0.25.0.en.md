# NovaOS v0.25.0 — Closure on the QEMU laboratory

[Français](cloture-v0.25.0.md)

**Owner decision of 17 December 2026.** v0.25.0 closes on the QEMU Q35 and ArmVirt laboratory evidence. Physical admission of the Ethernet controllers, the I219-V13 of the Dynabook TECRA A50-J and the E2400 of the MSI GE62 6QC, is postponed. Physical A8 stays closed. Integration into `main` and the annotated `v0.25.0` tag remain subject to the project management review of the references below and to non-regression.

**Closure criterion set by the owner: the network works.** On the integrated tree, under Q35 and ArmVirt, the network test procedures must pass again: ARP/NDP, IPv4/ICMP and ICMPv6, UDP, TCP, `netctl` and static routes, plus frame exchange on the emulated 82574L. No test on the Dynabook or the MSI is required.

## Proposed references

| Repository | Branch | Proposed commit | `main` on 17 December |
|---|---|---|---|
| NovaKernel | `codex/ethernet-pcie-v025` | `1125e002c50faa0c605ce2cf6ac429963b076989` | `f3efc891e01352b49225941d15b74cb28be73910` |
| NovaDrivers | `codex/ethernet-pcie-v025` | `af5747080584ada2f88130b2bdcec0f74b793dea` | `e362d17a641f6885f64853c5bf73e39f9bcebe25` |
| NovaNet | `codex/ethernet-pcie-v025` | `bf3f5920e43b8e17a1a4924e844ef6739a362742` | `2ec802c3eac30bafda509eaa32a383b2714567de` |
| NovaOS | `codex/ethernet-pcie-v025` | `e85ae807a73f7c14c0e988f791298dc86f08dd6c`, before this file | `93b81b25744ff3d19671fcdce50e243660ee3ce1` |

In every repository, `main` is an ancestor of the proposed branch. NovaOS locks the component revisions and is integrated last.

## Scope qualified in the laboratory

| Area | Retained result | Evidence |
|---|---|---|
| Network stack, already in `main` | IPv4/ICMP and ICMPv6 after ARP/NDP, native UDP and TCP, static routes, ephemeral ports and the `netctl` command on Q35 and ArmVirt. | [Foundation](architecture-ethernet/socle-reseau.en.md) · [IPv4/ICMP](architecture-ethernet/ipv4-icmp.en.md) · [UDP](architecture-ethernet/udp-natif.en.md) · [TCP](architecture-ethernet/tcp-natif.en.md) · [Configurable network](architecture-ethernet/reseau-configurable.en.md) |
| Dynamic driver manager | 4D: a selected VirtIO-net driver launched at EL0 on AArch64. 4E.1: 768 restarts of the manager and launcher, p95 of 19.94 ms against a 1,000 ms target. 4F: dynamic NIC group on Q35, with NVMe under its own driver and lease. | [4D](gestionnaire-pilotes/phase4d-v0.25.0.md) · [4E.1](gestionnaire-pilotes/phase4e1-v0.25.0.md) · [4F](gestionnaire-pilotes/phase4f-v0.25.0.md) (French) |
| Emulated PCIe Ethernet | 82574L under Q35: 12 of 12 expected verdicts with the Foundation Ring 3 driver, broker and applications. | [82574L Q35](validation/v025-ethernet-q35/README.en.md) |
| Represented TGP and ALX families | Copper link checked before arming, 30 Q35 scenarios. Ten IPv4 frames out of ten under an OEM lease. Automatic link at 10, 100 and 1,000 Mbit/s. Seven speeds on both architectures. NET4 renegotiation on Q35 and ArmVirt/GICv2. Autonomous NovaNet reception, 514 frames for 513 transmissions per model. | [Link](validation/v025-lien-oem/README.en.md) · [Frames](validation/v025-trames-oem/README.en.md) · [Automatic](validation/v025-auto-oem/README.en.md) · [Speeds](validation/v025-vitesses/README.en.md) · [Renegotiation](validation/v025-renegociation/README.en.md) · [Reception](validation/v025-rx-libre/README.en.md) |
| EFI handover and coexistence | Under OVMF, two closed handovers and four expected refusals over six boots. 90 boots of the closed child-designation profile, four nominal and 86 refusals at the expected bound. A Ring 3 Ethernet Child coexists with the NVMe driver lease. | [OVMF handover](validation/v025-efi-reel/README.en.md) · [EFI child](validation/v025-enfant-efi/README.en.md) · [NVMe coexistence](validation/v025-coexistence-nvme/README.en.md) |

## Limits and postponed items

- **Physical hardware.** The decision of 11 December 2026 declares both controllers not admissible. Gates D1 to D5 stay open. On 7 December, six passive diagnostic boots ran on the Dynabook and the MSI, with 53 of 53 QR codes checked. No take-over, no frame and no active test ran on a PC. [Admission](validation/v025-garanties-admission/README.en.md) · [Passive boots](validation/v025-courtier-passif/physical.md)
- **Models.** The TGP and ALX controllers, their link and their guard are represented in RAM. No figure measures physical throughput.
- **Open decisions.** Several `v025-*` documents are marked as proposed to project management. The review decides whether they stay in the integrated scope or are postponed.
- **Versions.** As in previous closures, the kernel and commands report 0.20.0. The native ABI stays at v1, NovaFS at v0.9.13 P9 and the distributed UTM image at v0.17.0.

## Before integration

1. Project management review of the references and scope.
2. Network non-regression against the criterion above, on Q35 and ArmVirt, under the shared lock and the inactive variable store rule. The 17 December workstation had neither a Rust toolchain nor QEMU.
3. Integration into `main` in the order NovaKernel, NovaDrivers, NovaNet, then NovaOS. Publication without force push, then check of the remote SHAs.
4. Annotated `v0.25.0` tag on the approved references.

## Branches, repairs and backups on 17 December 2026

- **Triage.** The 126 `codex/v025-*` branches were parallel variants. Their content is taken over or superseded by the next commit of `codex/ethernet-pcie-v025`. 97 are stored under `refs/archive/v025/` in NovaOS (50) and NovaKernel (47). The other 29 stay in place: 27 are checked out in Codex worktrees of another workstation and two belong to NovaDrivers.
- **Local branches.** NovaOS 18, NovaKernel 8, NovaDrivers 9, NovaNet 4. Active work: `codex/ethernet-pcie-v025` in the four repositories, `codex/ethernet-debits-v030` in NovaOS, `codex/rtc-aarch64-fenetre-1712` in NovaKernel. The target is exceeded because of the 27 worktrees still to check on their workstation.
- **Repairs.** NovaDrivers: tree `1be768ac` and commit `520ae355` rebuilt identically from the worktree index, and two files imported from Time Machine. NovaNet: commit `49ce1001` imported from Time Machine, then both `refs/replace` grafts removed. `git fsck --connectivity-only` no longer reports any missing object.
- **Backups.** `OS-archives/archivage-branches-v025-20261217/` holds one full bundle per repository, the earlier raw copies of the NovaDrivers and NovaNet `.git` directories, `SHA256SUMS`, the list of archived references and the list of removed grafts.
