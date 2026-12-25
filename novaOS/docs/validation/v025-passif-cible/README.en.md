# Ethernet v0.25.0 · Two passive diagnostics on one P25-1 image

[Français](README.md) · [Operator card](operateur.md) · [Reads and effects](lectures.md) · [Replay](reproduire.md) · [Results and hashes](qualification.json) · [Manifest](SHA256SUMS)

10 December · [D and M recovery](recuperation.md) requires MOE review before boot. Identification only for now. Separate explicit consent to erase the identified stick. Mandatory full-device SHA-256 readback after writing. Unchanged image (`d8485bf0489c0b7bd2fae3228bf84ae3916a7e8b`).

**9 December 2026. Local candidate for review. No media written or physical test performed.** A8 closed, v0.25.0 open, freeze `33bfa7c6` retained. No admission, push or merge.

One standalone unsigned x64 EFI program selects the recorded profile. No menu, NIC driver, active mode, disk log or kernel launch. Firmware may reject it before entry. Leave settings unchanged. One layout decision per PC plus sampled UEFI associations and context checks.

| Private delivery | Value |
|---|---|
| Raw P25-1 | 4,005,560,320 bytes, 512-byte logical sectors, GPT and one FAT32 ESP |
| Whole SHA-256 | `31555fe0eb83fc5b63f68a53a43f0694f91987ac4716628323a3ac81b1ce7048` |
| Retained file | P25-1.img.gz, SHA-256 `991cb0bfbbb49faa93e6f52b60e474d502cb17400d6baa6af982579cd5f4142a` |
| Contents | EFI/BOOT/BOOTX64.EFI and LICENCES.TXT. No synthetic backend in that program. |

## D · Dynabook Tecra A50-J first

Reported BIOS 2.90. Match 00:1f.0 8086:a082/20 and 00:1f.6 8086:15fc/20. [Older captures](../v025-courtier-passif/physical.md) give the GbE base but omit LGMR. Two bracketed samples at configuration offset 98 address a specific possible conflict. Ranges below are hexadecimal and half-open.

| Stable result | Decision |
|---|---|
| LGMR 84400001 or 84410001 | Veto. A potentially enabled 64 KiB eSPI decoder overlaps one half of [84400000,84420000). Suspend delegation and establish routing. |
| Disabled or disjoint, reserved bits clear | If the Intel definition applies, eliminate this one conflict at sample times. Continue the ownership inquiry. |
| Reserved bits, read error, change or mismatched identity | No favorable conclusion. Review before another attempt. |

One stable root association narrows the search for the PI producer. Zero or several require another source. Even a unique association cannot bind a measured DXE image to an exclusive allocation. PI 4097 concerned the parent window. Child translations and GCD allocations, other decoders, serial masters, continuous protection from the first trusted page through withdrawal, persistent agents and NVMe sharing remain open. All 40 previously denied directions stay denied.

## M · MSI GE62 6QC after D review

Reported BIOS E16J5IMS.11D. Match bridge A113/f1, child 03:00.0 1969:e0a1/10 and the recorded capability chain. Record bridge 3c as routing context and stop on secondary reset. The old headers showed 16 MSI-X entries without locations. Read dc and e0 only for location. Never touch the table or pending bit array (PBA).

| Stable result | Decision |
|---|---|
| Both BIR zero, disjoint 256-byte table and 8-byte PBA inside historical BAR [df100000,df140000), neither touches [df101000,df102000) | Keep the page as a design candidate only. No mapping permission. |
| Even partial page overlap | Suspend that view. Review privileged mediation or separation. |
| Other BIR, out of range, overlapping structures, changed identity or instability | Retain denial. Establish the allocation or review the profile without following an unknown target. |

Placement cannot establish MSI delivery, INTx suppression or peer isolation. All 30 directions remain denied. Keep strict ACS/P2P, the GM107 veto, SATA, neighboring devices and reservations protected. Defer M until the result informs an actual ALX design decision.

## Qualification and decision

* Two verified archive pairs match 8 and 19 distinct model words. LGMR, bridge 3c, dc, e0 and openings are synthetic in the witness. No new PC observations. Six older boots cannot qualify this image.
* Eleven Rust tests ran on native Darwin ARM64 and the same eleven on x86_64 through Rosetta. Two Python image/media tests and two bench tests cover multiple cases. These include errors at every planned operation, changes, duplicates, attributes, root association, 65,536 LGMR bases, page edges, other BIRs, GPT/FAT corruption and ambiguous media. See [replay](reproduire.md) for preparation failures and fixes.
* Clean builds produced identical EFI executables. Four Q35 x86_64 TCG boots at 384 MiB without a NIC. In serial and VGA profiles the common image refused virtual LPC 29188086. A separate lab binary queried the actual virtual LPC association then exercised both synthetic veto cases. Serial records, guest shutdown and two VGA screenshots checked. One inactive copy per profile, protected databases unchanged, originals verified, copies removed. Neither positive target path ran on its hardware. OEM display and shutdown remain unknown.
* All nine locks unchanged. Nine registry and five sheet tests passed, 257 functions and 48 selectors. No ABI, Live or existing menu changes. This separate EFI program never runs the old menus, kernel, translation paths or system allocator. No new 4/16/32/64/128 GiB, ArmVirt, UTM, throughput or active Ethernet runs. No old binary result reassigned.
* Review each firmware's read, startup and shutdown effects before permission. Retain denial if uncertainty conflicts with restrictions. Snapshots cannot cover PEI, ExitBootServices transitions, SMM/ME, draining or uninterrupted DMA/IRQ protection. Evidence must start early enough to cover every handoff through withdrawal, with separate non-interference evidence.

**Review requested** — assess the image and D procedure first. Writing one identified stick and booting each machine require separate decisions. Revisit M afterwards. No Ethernet exchange is requested.
