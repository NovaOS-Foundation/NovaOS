# From the EFI application to the guest Ethernet holder · v0.25.0

13 December 2026 · [Français](README.md) · [Procedure and revisions](reproduire.md) · [Per-boot results](resultats.json)

**Closed-domain result.** At 384 MiB and 4 GiB the same EFI application, kernel and user executable connected two NVS pages from the current Q35 boot to the real Ring 3 holder for represented TGP and ALX devices. Of 28 boots, four nominal runs passed the final eligibility check and all 24 negative cases were rejected. All lots remained reserved. No context or route was published. No activation, traffic or resource return occurred.

## Three stages of the same handoff

1. **Before handing control to Limine.** In the private `ethernet-oem-amont-ram` profile only, the [launcher](../../../tests/vtd_natif/amont_q35.py) generates a fresh 16-byte challenge and a nonzero 64-bit generation per boot. It supplies two separate inputs, a 32-byte `AMONT.BIN` file for the application and a parameter in the checked Limine configuration. Both also carry the family, variant and six reserved zero bytes. The [test application](../../../tests/efi_cooperation/src/amont.rs) reserves two 4 KiB ACPI NVS pages at 0x06100000 through 0x06101fff, outside the storage and educational receipts. It loads Limine, registers a callback and requests two successive memory maps before transferring control. Version 1 of the network record `NETAM001` and witness `NETOB001` occupies 192 bytes each, including 32 bytes of SHA-256, with zero padding to the end of the page. The producer `Q35-RELAIS-EFI01` has no knowledge of the future PID, SEND capability, frames or BSP identifiers.
2. **At kernel entry.** The `EVT_SIGNAL_EXIT_BOOT_SERVICES` callback checks both pages and marks only the witness, without invoking EFI services. NovaKernel imports the pages in `memory/firmware.rs::remise_oem` immediately after `boot_id::init` on the sole BSP, before secondary processors and loader memory reclamation. It checks unique NVS coverage, address limits, image overlap and virtual mapping conflicts. Two read-only, non-executable reads per page must agree. The first attempt consumes the import opportunity even on failure. The [format checks](../../../tests/efi_cooperation/liaison.rs) require the loader challenge, generation, both record types, family, variant, matching maps and exactly one mark. The [BSP binding](../../../tests/vtd_natif/amont_bsp.rs) owns both complete 16- and 32-byte identifiers from the closed profile. The historical prefix condition is still required. A missing upstream record prevents attachment even with both identifiers.
3. **After reservation.** The [supervisor](../../../tests/vtd_natif/titulaire_ferme.rs) uses `confier_oem` to place the receipt in the sole `Domain.oem` deposit. During `controler_remise_oem` the [guard](../../../tests/vtd_natif/registre_ferme.rs) matches the held receipt, pages, channel and holder against the reservation. An attachment attempt takes the upstream origin out of the handoff. The veto under `UNITES` consumes the binding once while checking both identities, PCI profile, unit, PID and channel alongside the [existing lifetime checks](../../../tests/vtd_natif/remise_invitee.rs). The decision is serialized with the actual Child and SEND capability and revalidated on return to the deposit. This adds no publication rights, retained Core borrow, IPC wait under UNITES or second deposit.

**Memory map evidence.** The two upstream observations cover the map length, stride, version, key and digest of the bytes seen before `StartImage`. The [range checks](../../../tests/efi_cooperation/src/amont_carte.rs) require a single covering descriptor for each page. The lab accepts version 1 descriptors, an eight-byte aligned stride of 40 to 256 bytes and at most 512 KiB per map. Exceeding those implementation limits fails closed. The BSP requests 12 KiB for two pages and a repeat read. The lab fixes the NVS placement and record width. Other transports would require review of those choices.

The callback signal and subsequent boot were observed. This path does not see the final map or key accepted at ExitBootServices. Equal reads cannot detect an intervening transient change. Coordinated replacement of both launch inputs is outside this proof. **The first represented link is the PI/GCD resource manager’s exclusive handoff of the network child.** The PE observes the memory of both pages. A separate guest fixture supplies the PCI child, BAR, freeze, projected final map and custody guarantees. The guest kernel creates the actual Child process and SEND capability. The launch challenge provides no firmware authentication.

## Q35 x86_64 results

Every row covers both families on one product. Counts combine the two families. TCG, one CPU, no external NIC. The upstream variant places the 0xe9 and serial outputs in the same stream.

| Memory | Variants | Boots | Observed boundary |
|---|---|---:|---|
| 384 MiB | ok | 2 | Positive decision and return, second consumption rejected |
| 384 MiB | sans, incomplete, autre, generation, carte, usage, signal | 14 | BSP rejected import, no usable binding |
| 384 MiB | domaine, titulaire | 4 | Valid import, attachment veto |
| 384 MiB | retrait-avant | 2 | SEND revoked before decision, no approval |
| 384 MiB | retrait-retour | 2 | Decision passed, revocation blocked final eligibility |
| 4 GiB | ok, signal | 4 | Two eligible, two refused at BSP, first allocated frame at 0x14003f000 in both nominal cases |

The `autre` case gives the PE the challenge of the earlier nominal run for the same family. Both pages are freshly issued and agree with each other. The loader carries a different challenge. The `usage` case changes the record tag and recomputes integrity. A separate [host test](usage.rs) replaces either or both pages with the reconstructed 256 bytes and SHA-256 of the EDU record from the real case 0 boot. The `signal` case omits the mark in the callback. No actual ExitBootServices failure is induced.

In each upstream boot process 1 holds channel 4611686018427387905, and process 2 holds the next channel. Lot incarnation and epoch are both 1 in these distinct boots. The 28 launch challenges and generations distinguish them. The second process acquires neither the previous capability nor the receipt. Each final check finds 258 TGP pages or 259 ALX pages, five tables, sequence zero, no deposits and an intact neighbour. The nominal counters 8, 11 and 46 describe the represented handoff checks. Revocations are ordered at supervisor boundaries. No general concurrency result follows.

**Separate controls rerun.** At 384 MiB the 26 [closed BSP boots](../v025-remise-invite/README.md) yielded two approvals and 24 rejections. Three [historic EFI/NVS relays](../v025-retrait-efi/README.md) produced FERME_RAM for case 0, QUARANTAINE for the case 7 digest mismatch and the case 13 stability failure. These decisions concern their own records. Darwin ARM64 and x86_64 Rosetta each rejected 5,036 offline mutations of the upstream series, 840 at 4 GiB and 4,640 for the prior closed profile. Both consolidated reports are identical.

## Outstanding admission requirements

| Archived platform | First missing proof and issuer | Remaining checks |
|---|---|---|
| Dynabook Tecra A50-J, TGP 00:1f.6, 40 rejections | Authenticated initial custody of bus masters by platform firmware and a trusted early monitor before exposure | Continuous exclusive PI/GCD delegation, ME/SMM and Runtime agents, boot binding, shared unit and NVMe 58:00.0 continuity |
| MSI GE62 6QC, ALX 03:00.0, 30 rejections and GM107 veto | Equivalent initial custody on this boot from the legitimate platform producer | Aliases, local, DMI and PEG routes in both directions, GPU 01:00.0 non-interference, child title, masked INTx, boot binding and AHCI 00:17.0 continuity |

**Proposed next local step.** Request the EFI map carried by Limine in this closed profile only. Compare the type, attributes and coverage of the two NVS pages across the upstream observations, the delivered map and the BSP memory view. NovaKernel already uses `EfiMemoryMapRequest` under other guards in `boot.rs`. Preserve the exclusions and keep A8 closed. Test valid splits, missing coverage, type substitution and overlap. Loader allocations can legitimately change the global map. The key actually accepted would require a separate observation point. This software work needs no PC access. v0.25.0 stays open and physical mandate 3 has not started.
