# EFI network child designation and PI/GCD handover · v0.25.0

**Q35 ran 90 closed-profile boots using one PE, one kernel and one actor.** Four nominal runs were eligible for the closed check only. The other 86 attempts stopped at the expected boundary. All 90 reservations remained held, including on success. No physical access occurred.

[Français](README.md) · [Recipe and digests](reproduire.md) · [Detailed results](resultats.json) · [Independent reader](../../../tests/vtd_natif/lire_enfant_efi.py)

## Results on 13 December 2026

| Memory and family | Boots | Eligible on return | Rejected before MAC reads | Rejected after reads | Words read per run with transfer |
|---|---:|---:|---:|---:|---:|
| 384 MiB TGP | 39 | 1 | 35 | 3 | 16 |
| 384 MiB ALX | 39 | 1 | 35 | 3 | 10 |
| 4 GiB TGP | 6 | 1 | 4 | 1 | 16 |
| 4 GiB ALX | 6 | 1 | 4 | 1 | 10 |

Each boot creates a real Ring 3 process with PID 1, SEND channel 4611686018427387905, incarnation 1 and epoch 1. The second process, PID 2, uses a new channel 4611686018427387906. It cannot inherit the former capability or resume the receipt. Local numbers repeat across distinct boots. All 90 launch generations and all 90 challenges are distinct. The RAM domain models unit `fed91000`, DID 1, index 6, five tables and 258 TGP pages or 259 ALX pages. The first and last frames are unchanged at the final check. The neighbor stays intact. A second attempt fails.

At 384 MiB per family, 17 cases stop at the BSP, two at domain or holder binding and 16 at the manager before reads. These 16 cases cover producer, parent, function, segment, PCI ID, class, BAR, a competing title on the last page, a different holder or attribute on that page, epoch and five protections removed individually. Both last-page mismatches leave 31 pages validated. The conflict blocks transfer after checking all 32 pages. A hole or overlap fails earlier at the BSP.

Four paths per family reach MAC reads. The nominal case passes. A recorded break after reading prevents a successful decision despite apparently unchanged epoch values. Real SEND withdrawal before the decision blocks it. Withdrawal after a favorable decision invalidates the outcome on return. TGP maps and removes four windows, ALX two. Successful word counts remain unchanged between the decision boundary and return. Missing any protection leaves zero transfers and zero words read. [Reader tests](../../../tests/vtd_natif/test_enfant_efi.py) also reject missing, reordered or altered observations.

At 4 GiB, each family exercises `ok`, `attribut-temoin`, `concurrent`, `detenteur`, `route` and `rupture`. The first reserved frame is `0x140040000` in all 12 cases. NVS pages stay low. At 384 MiB the producer map is 5,904 bytes and the observed Limine map is 6,192 bytes. At 4 GiB the pairs are 5,616/5,808 and 5,712/5,904. Across 62 comparisons with both maps available, the target pages retain NVS type 10, attributes 15 and an 8,192-byte span. Other cases fail earlier or inject a missing map. Late injections affect working copies. Firmware and loader maps remain unchanged.

The 26 BSP-only controls and three EDU controls have separate products and verdicts. They do not add EFI child designation runs. See the recipe for host results, trace mutations and rerun limits.


## What gates the decision

1. Before `StartImage`, the [EFI program](../../../tests/efi_cooperation/src/amont.rs) samples the memory map twice, [designates the simulated child](../../../tests/efi_cooperation/src/amont_enfant.rs) and writes two integrity-checked records into distinct NVS pages. The exit callback retains its single signal and makes no service call. Neither the accepted final EFI key nor its exact map is known.
2. The [BSP](../../../tests/vtd_natif/amont_bsp.rs) checks the generation and independent launch challenge, page roles, EFI coverage and generic memory coverage. It consumes the upstream origin once and binds it to the full 16-byte and 32-byte guest boot identities. Neither the common prefix nor SHA-256 authenticates this origin. The EFI program has no prior knowledge of the PID, channel, lot frames or SEND capability.
3. [With the receipt held](../../../tests/vtd_natif/remise_invitee.rs), `Suivi::confronter` checks the manager, boot and reserved domain receipt. The [bus projection](../../../tests/vtd_natif/projection_fermee.rs) builds its own functions, PI facts, map, decoders and route without copying imported child fields. Both sides share the laboratory profile definition. The experiment compares separate software paths without independent trusted issuers.
4. [The comparison](../../../tests/vtd_natif/gestion_enfant.rs) requires the same producer, launch, purpose, epoch, parent, segment, function, PCI ID, class and BAR. It covers all 32 pages including those with no allowed register reads. It compares each holder and attribute set with PI facts, checks the route and rejects a conflicting claim. No allocation depends on an imported length.
5. `Observation::avec_remise_mac` and `Etat::transferer` recheck assignment and coverage. The RAM provider must separately confirm service exit, end of Boot use, exclusion of persistent agents, memory continuity and exclusive route/cache ownership. The first three come from modeled cooperation, the last two from the modeled manager and registry. The provider holds the passive test title. The designation cannot create a `Gel`.
6. The Port reads words through intercepted RAM windows only. Mapping, unmapping and successful word counts never drive a decision. The guard remains required after window removal during verification of the lot and upon callback return. The [supervisor](../../../tests/vtd_natif/titulaire_ferme.rs) revalidates the real Child and SEND at the serialized decision and on return. No reopening, DMA/IRQ publication, arming, traffic or return of the lot.

## Next step for both platforms

**A partial, real manager observation is feasible in the laboratory without modifying OVMF or using a PC.** The [existing collector](../../../boot/preparation-a8/ressources_mmio.h) can locate and validate the DXE table, check service code and retrieve GCD descriptors through `nova_ressources_pi`. `nova_ressources` matches root and PCI handles and BAR resources. [Earlier Q35 work](../v025-r02-mmio/README.md) reached ECAM with two DXE services identified and rejected the DRHD because an independent decoder was missing. This evidence covers ECAM.

The next local step is a separate read-only observation of the available GCD and PCI facts for an already emulated function, such as the VirtIO-blk boot controller, before the producer's last map sample. Check its actual identity and ranges, retain unknowns, reject a parent-only claim and prevent any substitution for the network function. This run neither queried the manager for that child nor transferred storage. Q35 without a NIC exposes no TGP or ALX child. The two physical host bridge checks in `nova_titulaire_pi` cannot be applied to Q35. Point observations cannot establish exclusive delegation, continuous custody or the termination of every agent.

| Platform record | What EFI produced and what remained simulated | First external evidence and remaining checks |
|---|---|---|
| Dynabook Tecra A50-J, TGP/I219 `00:1f.6` | EFI generated and transported a synthetic Intel designation. The manager, title and RAM reads are modeled. 40 archived paths rejected. | DMA/IRQ custody from before first exposure, attested by platform firmware and an authenticated early monitor. Then an exclusive PI/GCD child title, ME/SMM exclusion and continued NVMe reads on the shared unit at `58:00.0`. |
| MSI GE62 6QC, E2400 `03:00.0` | The same producer used the synthetic ALX profile. 30 paths rejected. Aliases and local, DMI and PEG routing in both directions remain unproven. | Initial custody for this MSI boot. Routes attested by the platform and silicon suppliers, exclusive title, GM107 non-interference, masked INTx and preservation of the separate AHCI lease at `00:17.0`. |

[Admission criteria](../v025-garanties-admission/README.md) · [Host path](../v025-remise-fermee/README.md) · [Guest holder](../v025-remise-invite/README.md) · [Upstream relay](../v025-amont-efi/README.md) · [NVS coverage](../v025-continuite-nvs/README.md)

No PC action is requested from Thierry. A8 stays closed, physical mandate 3 has not begun and v0.25.0 remains open. The GM107 veto and the historical MSI 3/4 uncertainty remain.
