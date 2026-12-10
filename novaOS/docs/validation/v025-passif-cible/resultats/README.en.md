# P25-1 · Both passive runs reached the end marker. Ethernet admission remains denied

10 December 2026 · [Français](README.md) · [Qualification and replay](reproduire.md) · [Measurements](mesures.json) · [References](references.md) · [Checksums](SHA256SUMS)

This supplements the preserved [pre-run record](../README.en.md). A8 stays closed, v0.25.0 open and `33bfa7c6` frozen. No further physical test, Live authority, firmware change, push or merge.

## Evidence per run

[Photo hashes](photos.sha256) identify the private HEIC originals. Visual transcription covers both screens through FIN P25-1 / PHOTO. The operator separately reported the following conditions.

| Condition | Dynabook Tecra A50-J | MSI GE62 6QC |
|---|---|---|
| Display | [IMG_5742](D.txt) | [IMG_5743](M.txt) |
| Secure Boot during / afterwards | disabled / enabled again | disabled / enabled again |
| Ethernet | disconnected | disconnected |
| Shutdown and return | automatic at about 90 s, no incident, normal return | automatic at about 90 s, no incident, normal return |
| Full medium SHA-256 readback | omitted by MOE decision | omitted by MOE decision |
| Unconfirmed for this run, existing information only | actual BIOS (historical 2.90), date, boot selection, pre-write file check | actual BIOS (historical E16J5IMS.11D), date, boot selection, pre-write file check |

No further shutdown detail needed. Normal return does not measure storage writes or internal device state. Preparation excluded setting changes and required readback. Record the reported circumstances and traceability gap without inferring future permission. No Secure Boot qualification. The MOA alone handles physical media.

Reported candidate `e7c02ef7f41b1ad971fa5228235e255ee5af8c13`, expected raw image SHA-256 `31555fe0eb83fc5b63f68a53a43f0694f91987ac4716628323a3ac81b1ce7048`. Full medium identity is unverified. Interpretation through the [probe](../lectures.md) depends on this attribution. Three context checks bracket two readings. There is no atomic snapshot, sizing probe or proof between samples.

## D · Intel I219-V13 / TGP

Zero LGMR[98] on 00:1f.0 A082/20 excludes this one 64 KiB eSPI conflict at the two sampled instants, subject to the applicable Intel definition. Assume the historical hexadecimal interval [84400000,84420000) for 00:1f.6 15fc/20. The current driver plan needs review of relative 4 KiB pages 0, 2, 3 and 5 (mask 2d), including both ring pages. No page delegated.

Establish the child PI allocation, translation and GCD reservation. Record 4097 concerns the parent. Resolve other decoders, aliases and masters, ME/SMM/MAC/PHY ownership, SWFLAG release, DMA continuity from the first trusted pages through EFI retries and final drain, interrupts and the NVMe neighbour. All 40 historical directions remain denied. D retains priority.

## M · Killer E2400 / ALX

A113/f1 [3c] = 001004ff yields control 0010 with secondary reset clear. On 03:00.0 e0a1/10, D8 = 000f0011 describes disabled MSI-X with 16 entries. DC and E0 place both structures in BAR0 (both BIR zero). Assuming the historical 256 KiB span, the 256-byte table occupies [df102000,df102100), the 8-byte PBA [df103000,df103008). Exclude both entire pages. The calculated profile needs only [df101000,df102000), mask 02. This specific conflict is excluded at sampling. Neither table contents nor interrupt delivery were observed.

Keep the GM107 veto. Require bidirectional ACS/P2P isolation or proven equivalence, alias and decoder coverage, SATA and GPU protection, continuous custody and drain. All 30 historical directions remain denied. Keep INTx masked for any future ALX takeover. Missing MSI grants no fallback.

## UEFI associations and PCI command

NIC[04] values 00100006 and 00100007 enable memory and bus mastering on both, plus I/O on M. INTx Disable is clear on both. Neither sample meets closed takeover condition `command & 7 == 2`. These bits establish neither DMA traffic nor actual interrupts.

On NIC PCI_IO, OpenCount totals excluding the probe's own read opening are 43 and 15. One BY_DRIVER and one BY_CHILD_CONTROLLER opening on each leave 41 and 13 unclassified among attributes 1/2/4. These counts do not identify distinct agents. DRIVER requires an ownership review. No attribution to PXE, a named driver or the source of bus master enable.

The separate ROOT_BRIDGE_IO protocol shows one child row targeting the NIC and one opening per PC. The probe compares the unique root/agent pair in memory at the boundaries without displaying identities. On the NIC it compares aggregates. Different agents can yield identical counts. A bus driver can explain the root edge. Neither common agent identity across protocols nor exclusive ownership or continuous handoff follows.

## Qualified software change

In NovaDrivers the port prepares exactly ten ordered proposals for both profiles. It rejects a different lease or partial sequence. The isolated bail_ram actor uses this batch for private operation 5. The unchanged broker independently checks values in its model. In the stepped path visible at `df6e3acc`, local state could become active before IPC returned. The caller propagated failure. The updated path enters quarantine before transmission and requires a full reply for local activation. An uncertain reply precludes retry on this port. Neither hardware acknowledgement nor release follows. The 128-byte wire format, stepped API and public ABI remain intact.

The separate layout check validates the batch and covers current doorbell, station, link, interrupt and shutdown generators. Sizes, profiles, revisions and bridge control are specific to this scope. The 64-page mask accommodates the historical 32/64-page BARs. Ten entries follow the current private format. Review both bounds before adding profiles or registers. Unequal supplied boundaries, conflicts or inconsistent proposals fail. Agreement grants no authority. The offline geometry test uses repeated boundaries and fictional DMA addresses. No privileged Live caller.

## Next decision

Resolve the UEFI owner on D first, then M. Seek same-boot records linking protocol, agent, controller, child, Driver Binding, identified loaded image and translated child allocation. Never join handles across boots. If missing, propose targeted observation with per-run identifiers for review, without disconnects or writes. Another picture of the same totals cannot decide ownership.

In NovaKernel bind independent page checks to trusted topology and generation before delegation. Refuse competing, unknown or changing ownership and retain resources on loss. Check previous manager release, device quiescence and final lease drain separately. In NovaDrivers reconcile the full actual plan and acknowledgements with the broker. In NovaOS exercise agent changes with equal totals and custody loss, then review locks. Continuous platform evidence remains essential. Neither physical exchange is admissible. Stop for MOE review.
