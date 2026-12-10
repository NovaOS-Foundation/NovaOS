# P25-2B · Dynabook follow-up and copper link sampling

[Français and sources](README.md) · [Physical findings](../v025-p25-2/resultats/README.en.md) · [Operator and recovery](operateur.md) · [Replay](reproduire.md) · [Image](identite.json) · [Display](mesures.json) · [Isolation](isolation.json)

**Review only.** No new physical trial, operator media access, firmware change, external contact or publication. A8 closed. Keep GM107 veto, ACS/P2P refusals and freeze 33bfa7c6. Version 0.25.0 remains open.

Measured NovaOS 9a3c0084445c29522bf18a17a9046bdda6890797. Lock update 67111fa4951ac67470124f4bbcd9788b05e486fa selects NovaDrivers 430d042a9008cf6283e6d68d035dbc8d2bc6ea2b, direct child of 57cb9e550a2b9efadfbc969928fd54fc7d04700a. Only phy.rs changed there. NovaKernel ccd2d20b7d363c9298a47f24ea80fe9200d0226b and seven other suppliers are unchanged. Later review documents were added after guest execution.

## What changed

The short link probe introduced in NovaDrivers f30015d9c1d58a099c3138b1e0e3168c59e61d5b could return active despite remote fault or missing end-of-sample status. At NovaOS 3adca370e0ebdc9fbd05678243f03e4351be7cee the new regression reproduced fourteen false gigabit full-duplex results on ARM64. For each profile it supplied faults on either initial read and five possible final outcomes (loss, incomplete negotiation, fault, invalid word or absent reply). The old probe never requested that last sample. TGP and ALX now reject either fault and read BMSR once after resolution when initially ready. A retry could clear a latched loss. Uncertainty prevents RX lending and normal release. Previous loss before resolution can clear. Full negotiation already had its own checks. No new rights or lasting link guarantee.

Rebuild historical P25-2 at d4eada055dd1649e8fa0d9d58a88bec0b34d066f. The explicit complement option uses the same acquisition and a focused Dynabook display. The exact 578-handle, 1,282-record synthetic regression reproduces the old STOP and retains a late storage relationship, shared image and exclusive open. Missing physical rows remain unknown.

## Reading the projection

Re-resolve every identifier within this boot. The MSI profile stops before binding inspection. See [acquisition limits and indirect effects](../v025-p25-2/references.md). Temporary EFI queries and PCI identity reads request no disconnect, activation or disk write. Matching snapshots cannot establish continuity.

* Z covers the NIC and its child closure. X counts other opens by involved agents, including related bindings and bus management. S and B mark storage and boot, including ancestors and descendants independently. A sibling does not inherit the flag from a common parent. A question mark means unresolved, a dash means null. Missing flags cannot demonstrate independence.
* Read each H>A>C/ATTR/N/PROTO token as host, agent, controller or child, hex attribute, multiplicity and protocol or GUID dictionary key. 01 means by handle, 02 get, 04 test, 08 child, 10 driver, 20 exclusive and 30 driver-exclusive. Inspect every NIC endpoint, root manager, other local non-test open and marked external dependency of local managing agents or related bindings. Resolve converging paths and shared storage before considering Stop.
* Totals per agent, zone and attribute include detailed rows. Storage and boot row counts can overlap. INCONNUS only counts unresolved endpoints or null children. Compare binding, declared handle and image separately. R1 checks three addresses within declared bounds. A single reported relative FV file GUID gives no binary authentication.
* Offers, most individual tests, some external details and full paths are deliberately omitted. Ambiguity keeps the refusal. No positive result allows disconnect. MSI needs analysis of existing holders and hardware separation. Only Dynabook needs another selection. Both require continuous DMA/IRQ protection, bounded persistent agents, exclusive resources, drainage, neighbor protection and safe release before an exchange.

At most eleven 19-row pages on 80×25, 18 seconds each. Above 209 rows only STOP and the required size are shown. Review the selection before another attempt. The physical size is unknown. The x64 PE is unsigned. Defer if existing policy blocks it. No configuration changes. Only after separate approval and an agreed recovery plan, the operator alone would handle media and photograph every numbered page. On failure keep evidence and await shutdown. If blocked or uncertain keep power and media in place under supervision and escalate. No forced action or retry.

## Results, 10 December

Q35 TCG x64, inactive OVMF, 384 MiB, no NIC. Two identical PE and raw builds, decompression checked. The standalone image refused absent hardware. Four lab-only loaders ran the same PE. Real EFI services with synthetic D relationships gave 843 handles, 1,671 rows, zone 47, four pages, two bindings sharing an image and a marked storage link. MSI, duplicate position and wrong subsystem stopped. Five QMP guest shutdowns, eight captures checked, 44 glyphs. Six altered transcripts and four STOP outputs rejected by the operator reader.

Per Darwin ISA (native ARM64 and Rosetta x86_64), nine legacy tests and twelve with complement including the same nine, 45 Ethernet tests plus two private cases separately and eight P25-1 checks. Seven bridges and 70 directional refusals unchanged. Nine assembly tests, two successor suites, nine ABI checks and five record checks passed. 257 entries, 48 selectors and 12 bilingual pairs.

First isolation launch stopped before VM creation on the assembly directory name. Rebuilt under system with identical receipt. At 384 MiB, Q35 Ring 3 and ArmVirt/GICv2 EL0 each ran nine cycles and 18 processes with two releases and seven retentions. Thirty altered traces per ISA rejected offline. All 1,771 lease lines per ISA match P25-2. Ethernet hardware was modeled. Inactive stores were copied under lock, protected variables checked and copies removed.

No system allocation or translation change. Larger 4/16/32/64/128 GiB profiles omitted. The 16 MiB EFI arena can still exhaust. No UTM, unchanged boot menu or 82574L rerun, Arm EFI diagnostic, physical P25-2B, Secure Boot or real console failure qualification. Boot validations still apply before integration. Linux, FreeBSD and EDK II references in the French report informed interpretation. No external driver code imported.
