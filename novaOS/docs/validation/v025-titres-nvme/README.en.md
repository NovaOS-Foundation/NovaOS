# Checking the entire NVMe BAR at borrow time

13 December 2026 · [Français](README.md) · [Procedure and evidence](reproduire.md) · [Reader](relire.py)

**Dynabook I219-V13 — physical takeover untested. Software admission conditions unmet. Hardware feasibility undetermined.**

**MSI E2400 — physical takeover untested. Software admission conditions unmet. Hardware feasibility undetermined.**

The reported passive checks on `e61efb0e` did not attempt takeover. Their image and procedure are unchanged.

## Software result

The baseline defect affected an intermediate reference. Since NovaKernel `ef70e4e4ce7614cf43fd6e49e8433cf14bc1a556`, `Attribution::reference` checked for a route first and required only a nonempty list of resource entitlements. Missing routing information hid incomplete coverage. With a route and origin present, the [same probe](../../../tests/vtd_natif/avant_titres.rs) obtained six references on ARM64, including five invalid ones. The downstream check already rejected these errors. No improper admission was observed.

On both host architectures only the valid case yields a reference. A prefix, gap, overlap, different last-page owner or changed generation prevents reference construction. The complete reference still has to pass every downstream check.

| Boundary in NovaKernel `928ee657` | Facts and limits |
|---|---|
| `hardware/nvme_domain.rs::Emprunt` and `hardware/vtd_lab.rs::Engine::emprunter_nvme` | The lab domain retains the PCI identity and admitted extent. The mapped CPU prefix covers two pages. The lease supplies owner and epoch, the engine retains the published DID. The DRHD fault MSI cannot establish the controller route. |
| `hardware/physical_dma.rs::relais_froid::Attribution::du_domaine` | The host projection borrows the domain view. It leaves page entitlements and period provenance unavailable. The 16 KiB extent comes from the Q35 PCI profile independently of the 8 KiB mapping. |
| `Attribution::examiner` and `reference` | After the DID, the code checks entitlements over the entire PCI extent before routing and origin. The local reason distinguishes missing entitlements, invalid coverage and an unavailable route. The historical optional result is preserved. The handoff receives “reference NVMe absente” when no reference can be delivered. |
| `boot/diagnostic-5u/remise_plateforme.rs::partage::voisin::couverture_bar` | One pass over ordered borrowed intervals, no allocation or fixed count. It compares segment and RID, DID, owner and generation. It checks inclusive bounds, 4 KiB pages and a naturally aligned power-of-two BAR. Adjacent disjoint ranges are allowed. Gaps, overlaps, ranges crossing an endpoint and arithmetic overflow fail. |
| `PeriodeSuivie::couvrir` and `Detention::confronter` | Fresh borrow on entry, transition, decision and return. The same rule is applied with independent scope, identity, origin, continuity, mapping and exclusion checks. The gap, overlap and generation faults are also injected after reference construction to exercise the second check. A recorded break remains disqualifying. |

The descriptive rule builds for macOS hosts. The cold handoff connection is test-only. No native provider has been added. Positive entitlements in the [test cases](../../../tests/vtd_natif/titres_nvme.rs) come only from an independent fixture. These results cannot establish actual inventory completeness or continuous protection.

## Outstanding conditions for the first no-traffic trial

| Dynabook priority | Responsible party and missing evidence |
|---|---|
| Before first exposure | A platform authority or authenticated monitor already in charge must establish origin and continuous protection, coverage during transitions, the full scope of the shared NVMe unit including SIDs, aliases, DMA and IRQ sources, drainage and preservation through return. The host replay stops at “source de perimetre absente”. |
| I219 child delegation | The PI/GCD manager and platform authorities must transfer exclusive control of all 32 BAR0 pages and establish attributes, decoders, exclusive routing and cache control, end of Boot Services and Boot users including A117 on H61, and exclusion of persistent ME/SMM agents. A parent window alone is insufficient. |
| NVMe preservation | An independent resource manager and storage supervisor must supply the entire assignment, interval entitlements, owner and generation, same boot and period, real unit and domain link, SID/DID context, mappings and verified route including index, vector and destination. They must corroborate continuity through return. The Q35 engine establishes no native registry link. |
| No-traffic decision | The kernel must revalidate the holder and SEND, the empty Ethernet domain, absence of commitments and retirement confirmations. Pre-existing storage has a separate lifecycle. Classes 010802h and 010601h remain distinct from 010000h. A fresh root behind bridges remains excluded. |

**Proposed next local change.** Before forming a reference, compare the retained PCI words with the NVMe BAR0 assignment and independent decoder windows. Reuse 5U `RegistresBar::bases` and the checks in `Exclusions::confronter` to bind the slot, both words of a 64-bit BAR, the assigned function and the full extent. The [test supervisor](../../../tests/vtd_natif/nvme_froid.rs) currently rereads the base and `Source::verifier_barres` checks two declared ranges for overlap. The exit test should reject a mismatched high word, a different BAR index or a decoder missing the last page before the freeze and on return even with consistent entitlements. An unavailable source must stay unknown. This work cannot produce prior protection or create a registry of entitlements.

MSI retains the GM107 veto. No new evidence for aliases, DMI/PEG paths in both directions, INTx masking or AHCI continuity. No physical trial authorized. See [Dynabook protection](../v025-garde-dynabook/README.en.md), [handoff](../v025-relais-dynabook/README.en.md) and [NVMe holder](../v025-titulaire-nvme/README.en.md).
