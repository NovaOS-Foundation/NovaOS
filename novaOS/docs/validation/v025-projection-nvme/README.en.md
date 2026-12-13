# NovaOS v0.25.0 — Passing PCI geometry to the NVMe neighbour check

13 December 2026 · [Français](README.md) · [Recipe and evidence](reproduire.md)

**Dynabook TECRA A50-J I219-V13 — physical takeover untested. Software admission conditions unmet. Hardware feasibility undetermined.**

**MSI GE62 E2400 — physical takeover untested. Software admission conditions unmet. Hardware feasibility undetermined.**

The host check now receives the function, PCI words and ancestor windows of the NVMe controller. Local geometry agrees in Dynabook record R05 5725. Full replay stops at the first missing individual slot observation. This record supplies no current storage authority. The earlier passive checks on `e61efb0e` did not attempt takeover.

## What reached the check

| Source | Observed or checked | Limit |
|---|---|---|
| [Record 5725 reader](../../../tests/vtd_natif/projection_r05.py) | One acquisition. Binary and both optical series verified. 21 EFI functions and 21 native word sets. NVMe `0000:58:00.0`, class `010802h`, bridge `0000:00:1d.0` | The historical summary reports four units and 8,857 withdrawals with none uncertain. The aggregate cannot replace an individual observation. |
| [PI call context](../../../boot/preparation-a8/collecte_pci.h) and [resource appendix](../../../boot/preparation-a8/ressources_mmio.h) | GetBarAttributes index 0. Proposed offset 10h checked against configuration and the child descriptor. Physical BAR0, six words at 10h through 24h including the upper half of the 64-bit BAR | The appendix alone lacks the PI index. The optional association rejects a different call context. |
| [Register and projection](../../../boot/preparation-a8/ressources_natives.rs) | Separate CPU and bus addresses, equal in this record. The child spans 16 KiB. One of three root memory windows and a 1 MiB bridge window cover the range. [arbre_pci::chemin](../../../boot/preparation-a8/arbre_pci.rs) verifies nesting. | Source and role codes are a targeted projection from descriptor shapes. A covering window conveys no per-page title. |
| [Host replay](../../../tests/vtd_natif/projection_nvme.rs) | Reads use archived words. The bridge and child pass local checks. The walk visits `00:00.0` then requests `00:01.0` (RID 8). | No individual result for this slot is available in 5725. The reader leaves occupancy unknown. The first rejection is `Parcours`, before downstream checks. |

Historical results remain separate from replay. The projection does not reconstruct the full original appendix, missing isolation state, negative probes or continuity over time. The 14 altered inputs and six altered text records were isolated copies. The 40 and 30 dossier rejections are separate checks.

## Executed path

The [host harness](../../../tests/vtd_natif/remise_fermee.py) compiles the assembled sources. The projection is limited to macOS tests. The new NovaKernel `9c6c996a` check is private to `hardware/physical_dma.rs`, `remise_froide::relais_froid` under `emprunt_nvme`. No boot, device operation or installer call was involved.

1. `natives::relever_nvme` borrows the existing view, functions and register without a read callback. `avec_appel_bar0` separately records the observed PI index when supplied.
2. `Attribution::examiner_parcours` consumes the record. `natives::explorer` uses the target view only at its address. Every other visit, population completeness and uncertainty count matter. `natives::corroborer` calls `Registre::rapprocher`. A later error, opaque observation or `Ok(true)` blocks the reference. `Bilan::retour` describes a backward capability link, separate from the final handoff check.
3. After the global result, `projeter_nvme` verifies ancestry and window nesting. Only the root goes to the flat 5U check in `verifier_affectation_nvme`. The logged local diagnostic has no decision role.
4. [Stockage::instantane](../../../tests/vtd_natif/nvme_froid.rs) takes the identity from the local domain and later from the protected registry. Comparison occurs after releasing `UNITES`. The check still requires identity, independent allocation, titles covering all pages, owner, period and route. Period evidence is modelled only in tests. Rust error `E0505` prevents retaining a projection across consumption.
5. [The existing handoff](../../../tests/vtd_natif/relais_dynabook.rs) exercises four boundaries on a separate direct-function fixture. Each ISA ran 32 paths with 83 borrows. Both runs of the complete control passed. Fifteen entry failures stopped before preparation. Fifteen final failures reached preparation, comparison and decision, then prevented validation on return. Five additional bridge cases include valid geometry without a current storage source, rejected as `SansAffectation`.

The first test expected a later error. Changing the child's CPU base already triggers `titre BAR0 ambigu`. Changing only the root window exposes `translation PCI incertaine`. The initial ARM64 failure and preflight differences are preserved. The mutation generator also distinguishes a root lacking a BDF from the child. No acceptance rule was relaxed.

## First missing information and next step

**Replay gap.** The ordinary call in `admission_a8.rs:415` invokes `Observation::recenser`. In `memory/mmio_passif.rs:675–768` each read result is available after page removal. A useful next local change is to borrow the complete result of `recenser` with observations from that walk only, after final veto and repeated-pass stability checks. Consume it before constructing the storage reference. Reject any omitted or failed late visit even when the target geometry survives in the error traces of `parcourir`. The existing record cannot supply the missing observation retrospectively.

**Admission gap.** A complete enumeration would still require independent current NVMe custody bound to the same period. Lab `Attribution::du_domaine` leaves titles, manager evidence and origin absent. A native storage supervisor would have to provide domain, owner, generation and route. The resource manager must establish page assignments and exclusive delegation of the Ethernet child. The platform or its authenticated monitor must corroborate custody before first exposure, alias scope and NVMe continuity through return. No such source is established by the available material. MSI routing, aliases, GM107 non-interference, INTx masking and AHCI continuity remain unresolved.

[19e47e1e](../v025-titres-nvme/README.en.md) and [fe806764](../v025-affectation-nvme/README.en.md) retain their original scope. No boot, new data acquisition, hardware access, ABI change, activation or expansion of authority.
