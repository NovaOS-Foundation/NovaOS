# Dynabook P25-2B · all nine pages recovered

10 December 2026 · [Français](README.md) · [Counts](observations.json) · [Checks and replay](reproduire.md) · [Guests](invites.json)

**Proposed decision.** Close the transcription issue. Repeating the same photographs would add no missing interval evidence. Keep both hardware refusals. Next exercise two bindings sharing an image, a child with multiple parents and guarded buffer release in the lab. No physical removal requested. A8 remains closed, v0.25.0 open and the `33bfa7c6` freeze in force.

## Evidence boundary

The nine Dynabook HEIC originals, individual hashes and complete text remain private. All pages from 1 through 9 carry ID 3010CC3C8776 and the PHOTO footer. The last shows FIN and a shutdown request. Enlarged readings resolved 8/B ambiguities and confirmed count **2** for H63 on page 4. The delivery reader, the new cross-check and a separate OpenSSL digest agree.

| Object | SHA-256 |
|---|---|
| 159 ASCII data lines joined by LF | `3010cc3c87765aae65ebe1018a10d4465459c8734c5cfb61b1dcb42d80f38c65` |
| Canonical file with frames and final LF | `01a57a7f1989887c5b8d873bfab34991b5925845f46901e3f83909bf583f038c` |
| Ordered private list of nine HEIC hashes | `0f4b0810b200a9eca251ac9c735621bfd4df78572b6de02cd293d39d04a66305` |

Truncation is resolved **for this selection**. The reported totals match [P25-2](../../v025-p25-2/resultats/README.en.md), 578 handles and 1,282 rows. The old display stopped after 159 lines and emitted STOP. The new one reaches the end with 8 × 19 + 7 useful lines. It selects and aggregates, refusing more than 209 lines. The application reports two matching readings. The checksum cannot authenticate firmware, continuity or media. The historical STOP stands.

The [reference image](../identite.json) is unsigned. No incident reported under the operator convention. BIOS, boot menu, Secure Boot, cable, file or media checks, actual shutdown, delay and return were not individually attested for this run. The screen announces a future request. Keep P25-1 conditions separate. Handle numbers are boot-local.

## Dynabook Tecra A50-J · I219-V13 / TGP

* **Target.** 00:1f.6, 8086:15fc, revision 20 hex. B117=D117=I117 manages PCI and path on H82, version 2900 hex, declared FV file 493618A1-35EE-47FC-BC7A-76F150BE202A. PCI child H61. The 43 PCI opens comprise one driver and one child open, one GET each by A139 and A141, and 39 BY_HANDLE by A578. Only the count is compared with P25-1 here.
* **Graph.** 46 handles in scope, 59 internal child arcs, 19 leaves and 14 children with two parents. H16 depends on both H17 and H30. The photographed arcs form an acyclic graph. Leaves alone cannot determine a safe removal order. Check each agent/controller pair, other parents and the full graph again after each transition.
* **Two distinct exclusive opens.** H19/A137 and H36/A162 show 30 hex on SNP. Both bindings point to I162, file B95E9FDA-26DE-48D2-8807-1F9107AC5E3A. IPv6 use by the first and IPv4 use by the second agree with the branches of [UefiPxeBcDxe](https://github.com/tianocore/edk2/blob/edk2-stable202502/NetworkPkg/UefiPxeBcDxe/PxeBcDriver.c#L813). G30 connects H61 to both children. Exclusive access applies to each of those interfaces. BAR ownership remains unproven.
* **Other consumers.** A139 manages NII 3.1 and PATH on H61. A167 manages SNP there. Declared file IDs match [SnpDxe](https://github.com/tianocore/edk2/blob/edk2-stable202502/NetworkPkg/SnpDxe/SnpDxe.inf) and [MnpDxe](https://github.com/tianocore/edk2/blob/edk2-stable202502/NetworkPkg/MnpDxe/MnpDxe.inf). 28 identities, 25 bindings, 22 listed images. Four images have multiple bindings. R1 locates callbacks within declared ranges. Binary identity remains unauthenticated. No whole-image unload is justified.
* **Neighbours.** Preserve B172/I175 and root H406, which serves the NIC, twenty other direct children and the boot branch H72. Seven handles advertise storage protocols. S/B marks also cover ancestors and descendants. The ten detailed external A139 rows test PATH (25 opens including four on H72). They establish no disk command.
* **Decision limit.** 1,153 rows counted, 203 local and 950 outside, zero unknown handles in this selection. The three detailed sections show 179 individual rows. Other selected uses are aggregated. 129 global rows fall outside the counts. A117 has one external GET without a detailed target or protocol. Two external A141 GET rows are storage-marked, one also boot-marked. Review A185, A430 and A578 as well. A missing mark cannot establish independence. Do not close those uses blindly.

### Transfer implications

In EDK II stable202502, [PXE Stop](https://github.com/tianocore/edk2/blob/edk2-stable202502/NetworkPkg/UefiPxeBcDxe/PxeBcDriver.c#L1575) can return success when the NIC cannot be found. [SNP Stop](https://github.com/tianocore/edk2/blob/edk2-stable202502/NetworkPkg/SnpDxe/Snp.c#L793) calls shutdown and frees buffers. [MNP Stop](https://github.com/tianocore/edk2/blob/edk2-stable202502/NetworkPkg/MnpDxe/MnpDriver.c#L354) distinguishes children and service scope. These implementations provide precedents. Their exact presence in this BIOS is unknown.

The next lab must retain pages **before** any possible release, including inside Stop. Check removal of intended relationships, survival of the other binding and neighbours, prevention of early reuse, DMA/IRQ drain and generation-specific invalidations. Exercise unchanged state despite success, partial removal and premature release. Refuse when pages cannot be protected during callbacks. Resolve identities again before action and invalidate stale observations on EFI retry. See [UEFI 2.11 services](https://uefi.org/specs/UEFI/2.11/07_Services_Boot_Services.html) and [driver model](https://uefi.org/specs/UEFI/2.11/11_Protocols_UEFI_Driver_Model.html).

Use existing records first. Only if decisive, separately propose a targeted observation of aggregated GETs, allocators and the protection provider. Inactive LGMR at [P25-1](../../v025-passif-cible/resultats/README.md) boundaries excludes that one conflict. Child PI allocation, GCD, decoders, exclusive BAR ownership, aliases, ME/SMM/MAC/PHY agents, SWFLAG release, NVMe protection and continuity from the earliest trusted pages through final drain remain open. A later photograph cannot establish that history. All 40 directions remain refused.

## MSI GE62 6QC · E2400 / ALX

No new MSI measurement attributed to the nine photographs. P25-2 was reread and is complete within its selection (133 lines). Resolve H32, B51/I51 and H6 anew. Preserve H219/B72, boot H23, siblings and storage. Review A234, A335 and PATH tests. The observed MSI-X structures outside the required +1000 page establish neither MSI delivery nor isolation. Preserve their pages and keep INTx masked, with no fallback on timeout. All 30 directions remain refused. Require effective bidirectional ACS/P2P isolation, alias and decoder coverage, SATA protection, continuous guarding and drain. GM107 veto maintained.

## Drivers and exit decision

The baseline accepted six in-memory TX proposals despite a remote fault in one of the supplied PHY states. The direct decoder ignored BMSR bit 4, already checked during polling. The TGP/ALX fix clears the usable link, preserves TX/RX accounting and quarantines the port. A later favourable sample cannot reopen that lease. The 82574L and privileged paths retain their contracts. No physical packet or firmware change.

Each PC still requires an admissible privileged producer, guarded acquisition and release, then separate approval for a bounded exchange reconciled with the peer, credits and neighbours. No general recollection proposed. See [measurements, limits and commands](reproduire.md).
