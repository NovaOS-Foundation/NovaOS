# Ethernet v0.25.0 · I219 proposal checked against the guest NVMe domain

13 December 2026 · [Français](README.md) · [Reproduction, revisions and evidence](reproduire.md)

**The guest driver’s NVMe domain was checked against an I219 page proposal at three points in each of four leases.** All twelve geometric checks accepted the disjoint plan and rejected both conflicts. None yielded an Ethernet reference. The emulated NVMe controller had the only actual device owner involved in the comparison.

- Dynabook I219-V13 — physical takeover untested. Software admission conditions unmet. Hardware feasibility undetermined.
- MSI E2400 — physical takeover untested. Software admission conditions unmet. Hardware feasibility undetermined.

## Same-product results

NovaOS `23a7ed91`, NovaKernel `947f7d3f`. Four sequential Q35 x86_64 boots, two vCPUs, 256 MiB, no NIC, synthetic read-only RAW media. The final row checks the absence of an NVMe controller. Page counts include both storage CPU mapping phases.

| Scenario | Driver/block/client PID and epoch | Admin | READ / QEMU completions / delivered | Plans checked | Pages mapped / removed / retained | Lease outcome |
|---|---|---:|---:|---:|---:|---|
| Read | 3/4/5 at 1 then 6/7/8 at 2 | 16 | 6 / 6 / 6 | 6 | 4 / 4 / 0 | Two confirmed retirements |
| Revocation | 3/4/5 at 1 | 6 | 1 / 1 / 0 | 3 | 4 / 2 / 2 | Quarantine, exclusion retained |
| Client exit | 3/4/5 at 1 | 8 | 0 / 0 / 0 | 3 | 4 / 4 / 0 | Confirmed retirement |
| No controller | None | 0 | 0 / 0 / 0 | 0 | 0 / 0 / 0 | No view |

The controller read 10,752 bytes. The client verified 10,240 bytes over six deliveries in the two read leases, at LBAs 0, 2047 and 1024 for 512, 512 and 4,096 bytes. The 512-byte completion observed during quarantine credited no delivery. The 30 administrative commands and seven READs match [eea73837](../v025-alias-nvme/README.md). Zero WRITE, FLUSH or added commands.

NVMe function 00:06.0, SID 48, reserves the entire 16 KiB BAR0 at `0xc000000000` in the lab registry. The CPU prefix is 8 KiB. All 24 NVMe leaf checks cover the same two pages at successive boundaries. The historical registry check also rejects twelve competing requests during the leases and four at end boundaries. Conclusions apply at the measured points.

## Scope of the comparison

The private `nvme-vues-lab` selection requires `nvme-registre-lab`. The driver supplies the offsets through `lecture_bornee.rs::Mac::pages`. In the kernel, `physical_dma::plan_tgp` selects TGP and checks the minimum length. The proposal describes a fictional 128 KiB function at aligned base `0x81000000`, with offsets `0` and `0x5000` only. Its proposed parent window provides no bridge evidence. The [reader](../../../tests/vtd_natif/vues_nvme_q35.py) checks that neither proposed function exists in QMP and that the plan avoids all reported PCI memory ranges, including AHCI BAR5. Reusing the host fixture base `0x80000000` would have overlapped that BAR in the reference run. An offline test preserves this case.

1. In `sched/process/nvme.rs::exercise`, the first check concludes `EpreuveRegistre::verifier` after the historical preparation check and before `Controller::prepare`. The remaining active checks occur at `actif` and `avant_fin`.
2. `Domain::verifier_vues` borrows `registre_nvme` and `emprunter_voisin` together. It checks the current driver, epoch, function, BAR0 and lengths. `Registre::separer_vues` confirms registry instance identity, compares whole PCI ranges and then checks proposed pages. The plan changes no entry.
3. The second proposed TGP virtual address first follows the NVMe prefix, then collides with its second page. The latter produces `ConflitVirtuel`. A fictional 4 KiB claimant covers only the final NVMe BAR page at `base + 0x3000`. It produces `ConflitPci` before virtual comparison. The TGP BAR's 128 KiB alignment precludes that specific overlap. The third party registers no reservation.
4. Only the two addresses derived from the domain’s validated NVMe mappings reach `memory::vue_io_exacte`. The x86 check reads the leaves and cache type. No proposed address is queried. The 8 KiB NVMe suffix stays unmapped. No Ethernet leaf is installed, read or validated.
5. The final checks distinguish driver view loss, retained exclusion in quarantine and final CPU unmapping. On the second read lease the old pair and both cross-generation combinations return no view. Identifiers are local to each boot.

Reservation and borrow data come from one domain. QMP independently reports topology. Page table checks establish actual CPU translation. These inputs supply no per-page titles, independent corroboration of assignment, origin or route. `Dossier::exiger` still reports `TitresAbsents` first at three boundaries per lease. NVMe polling cannot establish an interrupt route.

## Two live owners

The [older hybrid test](../v025-voisin-autonome/README.md) held a RAM OEM network lot with a real process and a storage lease from the PCIe 2 EFI/NVS handoff. Its NVMe leg used DID 3, vector 227 and three 512-byte kernel reads at LBAs 13, 13 and 14. The last QMP measurement gated network release. Storage remained reserved. The current case uses the polling NVMe driver, block service and client. There is no second network owner. The campaigns cannot be combined to establish simultaneous ownership.

The next useful integration, subject to MOE approval, is to extract [cold holder](../v025-froid-invite/README.md) revalidation from `sched/process/ipc/mod.rs` (`titre_froid`, `controler_froid`) and bind it to a live NVMe domain borrow. A separate real `Child` and SEND capability must remain distinct from the storage driver. Verify the empty network domain, release UNITES before the Core decision and revalidate both owners on return. Keep the existing profile exclusions. The decisive test invalidates the combined observation on SEND loss, NVMe generation change or quarantine while preserving reads. No publication right follows.

This Q35 has neither an I219 nor an E2400, nor the Dynabook shared topology. Platform custody authenticated from before first exposure, exclusive child and page delegation, persistent agent control, NVMe continuity and the route on the shared unit still require independent evidence. MSI also needs alias, DMI/PEG isolation, INTx, GM107 and AHCI continuity evidence. Passive results on `e61efb0e` remain separate from physical takeover.
