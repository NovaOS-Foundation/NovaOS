# v0.25.0 · Borrowing the NVMe domain before Ethernet takeover

13 December 2026 · [Français](README.md) · [Recipe, revisions and evidence](reproduire.md)

**Dynabook TECRA A50-J, I219-V13. Takeover without traffic remains denied.** The cold check now consults the NVMe lab supervisor's structures. For the prepared and active inputs it sees a matching owner and epoch and a two-page CPU mapping into a four-page BAR. The controller route, titles covering the entire allocation and provenance of the storage history are missing. The first refusal at this junction is `reference NVMe absente` before preparation. On the PC the first blocker occurs earlier, with no independent source for the protected period.

## Sources and limits

Paths below are relative to `novaOS/kernel/src` in NovaKernel `ef70e4e4`. Values come from Q35 inputs represented on the host. This campaign ran no controller.

| Fact | Source and check | Limit |
|---|---|---|
| Segment, SID, ID and class | `hardware/nvme_domain.rs::Bar::admitted` reuses the inventory supplied to `qualify_nvme`. 0000:00:06.0, SID 48, 1b36:0010, 010802h. | The selection describes the Q35 NVMe profile. It identifies no Dynabook device. |
| PCI allocation | BAR0 at `0xc000000000`, 16 KiB from the profile checked by `pci_inventory/lab_resources.rs`. Width, alignment, end and overflow checks. | Size comes from this profile's geometry. The common check imposes no fixed NVMe size. |
| CPU view | `Domain::emprunter_voisin` checks the mapped page count against `Memory.bar` and `len`, media mode and epoch. Two pages at `0xffffc90000144000`, 8 KiB. | The MSI-X table and PBA remain outside the alias. The comparison uses the prefix length from the PCI base. The virtual address stays separate. |
| Lease | `vtd_lab::Engine::emprunter_nvme` checks the domain lease against both the current and published lease. Owner 83, epoch 7. Prepared or active domain, published engine, no queued invalidation. | The engine retains the last identity after retirement. The check also requires the matching state and publication epoch. No new hardware activity or fault reads. |
| Unit and context | `Engine::initialize` retains DRHD base, SID and width. The DMAR fixture gives `0xfed90000` and 48 bits. `Engine::publish` associates DID 1 with its lease using the context words already read through `lire_did`. | Tests supply the states and execute decoding and context readback in RAM. Membership in the PC's shared unit or in `UNITES` remains unproven. |
| Route, titles and origin | `hardware/physical_dma.rs::Attribution::du_domaine` preserves three missing inputs. DRHD fault vector `0x53` supplies no NVMe route. | No controller route index, vector or destination established. No exclusive title for the full range. No boot and producer pair for continuous tracking. Known zero values remain distinguishable from missing fields. |

## Executed path

The [host selector](../../../tests/vtd_natif/emprunt_nvme.py) reuses the kernel's structures and method bodies from the checked assembly. [Inert inputs](../../../tests/vtd_natif/source_emprunt.rs) reuse the PCI and DMAR fixtures. The test explicitly sets prepared or active state, lease values and RAM context words. It never calls `Domain::new`, `prepare`, `Engine::initialize`, `publish`, mapping functions or hardware destructors.

The [test](../../../tests/vtd_natif/emprunt_nvme.rs) passes the borrowed domain into the [handoff](../../../tests/vtd_natif/relais_dynabook.rs). In `Avant::verifier`, `PeriodeSuivie::couvrir` calls `Superviseur::observer` once outside `UNITES`. The probe counts this call. The test reads fields separately for assertions. `Attribution::reference` requires a DID, route, nonempty titles and origin before independent comparison by `Detention`. The combined selection exists only in this private host projection. Rust prevents concurrent lease or state replacement through the tested references. No fallback supplies missing data.

- On each ISA the [19 cases](../../../tests/vtd_natif/contre_emprunt_nvme.rs) produce two partial views and 17 unavailable views. Retired, quarantined, closing or stale states and mismatched owners, epochs, units or mappings fail. Zero preparations, empty registry and zero simulated I/O throughout.
- The complete fixture independently removes titles, route, DID or origin. An empty title list also fails. A present zero index and destination pass descriptive construction. Route comparison is still mandatory.
- The [previous complete setup](../v025-voisin-froid/README.en.md) uses the same completeness test. Three returns in 26 NVMe cases with its own unit, SID 24 and DID 3. Two returns in 22 handoff cases. These check returns release no hardware resources and do not qualify the Q35 domain.

## Next step for Dynabook

In `nvme-lab`, `main.rs:171-173,279-281` calls `discover` and then `sched/process/nvme.rs::run`. The latter receives `Admission` and builds the domain. In `exercise`, `domain.prepare(peers.pids[0].number)` attaches the owner via `Engine::attach`. This guest path was type-checked only.

**Local change proposed for separate approval.** After `domain.prepare(pid)` and before `Controller::prepare`, compare the borrowed view with the process PID, PCI identity saved from admission and resources actually returned. Track the period through retirement and check that revocation or quarantine makes the view unavailable. Success requires agreement with the actual owner and consistent rejection of expired leases, without reconstructing the route or titles. This internal check supplies no independent evidence of prior custody.

**External prerequisites.** The platform or its monitor must establish custody before first exposure, continuity and exclusive delegation of the I219 child, end of Boot uses and exclusion of persistent agents. The storage authority must attest to the shared unit and alias coverage, owner, DID, complete allocation, titles, route and NVMe continuity through return on the same boot. Availability of such a provider remains unknown.

**MSI E2400.** The historical AHCI checks, 30 alias refusals and GM107 veto remain in force. No new SATA continuity evidence. All 40 Dynabook refusals remain. The 010000h entry in `natif::installer`, bridge rules, Live and both machines' permissions are unchanged.
