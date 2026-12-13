# Decision · TECRA A50-J, reference BIOS 2.90

[Stage 8](README.en.md) · [Français](decision.md)

**Two separate owner decisions.** Observing launch alone is useful when current acceptance of the file is unknown and determines whether the diagnostic can be used. The second screen would supply machine-specific information for I219 development. No physical action is authorized here. Offline development can proceed independently.

| Possible scope | Question it could answer | Limit |
|---|---|---|
| [LAB 6 prompt alone](../v025-amovible-dynabook/decision.en.md), no D or V | Did the current firmware execute the identified file up to the prompt on this path? | Internal image, product and map checks come later. No I219 evidence. A missing screen cannot establish Secure Boot rejection. |
| [Manual diagnostic](../v025-unique-dynabook/decision.en.md) by separate decision | The first reason may locate a failure before PCI. If checks succeed, the [report](../../../boot/dynabook-remise/inventaire.h) shows I219 scope in DMAR, unresolved paths, possible neighbours, instantaneous BME, NVMe class if visible, declared IRQ sources and page totals. A discrepancy guides work on scope resolution or memory resources. | “DRHD UC?” is a count. Detailed attributes per unit, NVMe owner identity, VT-d state and DMA/IRQ continuity are unavailable. |

The [LAB 6 reference](../v025-unique-dynabook/README.en.md) is the 37,888-byte PE with SHA-256 `6adc8ad9fd10c121cea8777977a5e41490bf75464f22e529836e33131dd97b8b`. Observation would require specific media and machine approvals, compliance with current policy and a controlled firmware return. Known denial, uncontrolled fallback, possible network activation or an anomaly preclude proceeding. No settings change or repeat attempt.

## One proposed software step

In a separately approved future edition, add a **bounded GCD query for each DRHD page** during Boot. Reuse [DXE service checks](../../../boot/preparation-a8/ressources_mmio.h) and `GetMemorySpaceDescriptor` (lines 629–660) without running the A8 inventory. Query only selected ranges after `pages_boot` and before `prealable`. Validate the service table, integrity, code type and lifetime before any call. Require agreement at both page boundaries and revalidate the map and period on return. Discard results without fallback if unavailable or uncertain.

**Exit criterion** — For each unit distinguish an individual GCD assignment, a larger window, conflict and absence. Preserve type, extent, capabilities, attributes and verifiable provenance without exposing handles. Agreement supplies exclusion data. Classifying the producer as DXE or bridge (33/65) additionally requires the Boot image, code and corroborated root route checked by `nova_producteur_mmio`. No permission to read registers.

| Remaining unknown | First evidence needed from the same boot |
|---|---|
| Decoder ownership | Stable active Intel host bridge decoding independent of DMAR, matching scope, PI provenance and full exclusions for competing windows, RAM and reservations. |
| Method | Identified Boot owner, revocable mandate, effective UC page without aliases, authorized non-destructive operations and widths. |
| Continuity | Masters and interrupts including NVMe, invalidations and proven overlap from the first takeover action, no later than first EBS entry, until return. |

Neither this proposal nor the two screens supplies these guarantees. [D2–D5](../v025-garanties-admission/README.en.md) remain in force.
