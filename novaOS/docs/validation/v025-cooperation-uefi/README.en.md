# Cooperative Ethernet handoff under continuous protection · v0.25.0

10 December 2026 · [Français](README.md) · [Replay](reproduire.md) · [Measurements](mesures.json) · [Platform decisions and proposed observation](plateformes.md) · [References](references.md) · [Checksums](SHA256SUMS)

**Decision requested.** Keep the targeted laboratory path and both physical refusals. No firmware disconnect on either PC, no additional Live right. A8 remains closed, v0.25.0 open and the freeze at `33bfa7c6` unchanged.

| Repository | Starting point | Measured revision |
|---|---|---|
| NovaKernel | `611a839e372d97808c9aa6c6f798a5481b02779b` | `f7f3c5a3d8025416e81a2cddb5d52ab0431217c2` |
| NovaDrivers | `cc88f55862b0c1f98bc82041ff73ed849abf39b3` | `bc1e1d82a47221cfe134094d78761163c03bab31` |
| NovaOS | `19ade09a79ae347c4ce36757dc15912f3f37c37f` | `8f2437efc8c5ea0e993eca38c942ec3bb2662f4f` |

Both provider commits are direct children. NovaOS advances through 2fda6481, 863710e0 and 8f2437ef. The reporting commit adds only this directory. The build receipt belongs to the measured revision. Two successor locks replace one Kernel file and two Drivers files. Seven other locks remain identical. Local hashes confer no authority.

## Model contract

See `partage::cooperation` in assembled `novaOS/boot/diagnostic-5u/remise_plateforme.rs`. The privileged component defines the producer. The [firmware adapter](../../../tests/ethernet_pci/cooperation.rs) and the [table monitor](../../../tests/ethernet_pci/production.rs) run on the host. Their separation is logical. No Live caller or public selector was added. Existing cold, dormant and protected paths remain distinct.

1. Check scope, consumers, reservations, lease, pages and bridges before effects. Retain the generation. Compare binding declarations with independently expected image measurements. The bus and NIC each have a binding and an image. Their handles may differ. The model assumes a verified measurement source. Names grant no authority.
2. This first implementation accepts one root to NIC child relation, one managing driver and one terminal child of that agent, each opened once. Additional relevant opens, boot dependencies, ambiguity or incomplete coverage stop the sequence. Review the entire graph and its dependencies before supporting more children. This restriction belongs to the implementation.
3. Issue one targeted request for the NIC, driver binding and child. Removing the last child must end management. Require the root relation and identities to remain, both NIC relations and the child to disappear. Reject missing or partial results. Never retry by disconnecting everything or the bus.
4. Require idle state, retired rights, completed DMA and IRQ invalidations and zero outstanding loans, transfers, posted writes, interrupts and callbacks. The adapter must guarantee safe stop before effects, account for persistent agents and retain resources on abandonment. The fixture starts with one debt in each category and tests each missing completion separately.
5. Bind boot, target, rights, generation, ordinal and attempt. The first interval includes the first protected page through the map after stop. On key rejection refresh the map and attempt under the same guard. Reject stale observations. After the first exit attempt only the privileged monitor may supply continuing evidence. No further driver protocol or disconnect calls.
6. Compare the independent estate and page set, consume the freeze once, check final map and exact journal prefix, then require all eleven historical steps. Each later check needs a fresh extension. Uncertainty forbids reuse. Only a closed RAM guard can result. Complete observation and writer exclusion are assumptions. Real EFI would need preallocated storage before the final map and retention independent of the loader stack.

## Drivers and results

In assembled `novaOS/user/ethernet-pci/{acteur,port}.rs`, both isolated drivers now bind copper negotiation at the private gigabit full duplex profile, two acknowledged initial RX loans and MAC start to the same cycle. Each IPC reply must match. Uncertainty consumes the local cycle. The broker retains its own accounting. Later loans use the same check. Interrupts, completions, stop and retention remain exercised. Missing ALX MSI keeps stop incomplete and INTx masked. No NVM writes. Adjacent formatting changes have no functional effect.

| New check | Scope and result |
|---|---|
| Darwin native ARM64 and Rosetta x86_64, each | 51 VT-d unit tests and 43 host tests passed. Two private entries ran separately. Eight P25 and five previous retirement tests reran. The three detailed tests are included in 43. |
| Handoff per profile and ISA | Direct exit at 384 MiB and two retries at 384 MiB and 4, 16, 32, 64 and 128 GiB. Sparse RAM, 257 pairs per nominal path. Page, route, reservation and storage checks. |
| Refusals per profile and ISA | 44 pre-transfer cases including four transient changes restored during retry. Full memory comparison except for the expected incident counters. Four post-transfer faults at 384 MiB retain 258 TGP or 259 ALX pages each. |
| Q35 x86_64 Ring 3 and ArmVirt GICv2 AArch64 EL0, each at 384 MiB | Nine cycles, 18 processes, two returns and seven retentions. All 1,771 BAIL lines match the previous witness byte for byte. Each reader rejects 30 altered traces separately. |
| Integration | Private DMAR inputs, 70 directions still refused, nine ABI checks, 48 selectors, five record checks, two successor tests and nine common tests. |

Guest processes ran in isolation with modeled controllers, frames and interrupts. Guest driver and broker runs are separate from host cooperative handoff. No cooperative firmware execution or physical continuity claim. Larger guest memory points were omitted because guest allocation and translation paths did not change. UTM, Live menus and the dedicated 82574L path were not rerun. No physical boot qualification. Inactive originals checked, copies retired under lock, protected databases preserved. Only the two allowed Q35 initializations were reported as exceptions.

## Preserved counterexamples

The initial harness at 2fda6481 failed to compile because glob imports conflicted over Cas, Gestion and Solde. Explicit imports at 863710e0 exposed two incorrect test assumptions introduced at 2fda6481. The link failure stimulus changed only Intel MAC status while ALX reads PHY register 17. Another test expected a usable journal after a repeated key. Revision 8f2437ef targets the correct observation and requires journal shutdown while comparing neighbour memory independently. No production refusal was relaxed. Permanent checks remain in [partage](../../../tests/ethernet_pci/partage.rs) and the cooperative fixture. Failure logs remain private.

The known rust-objcopy debug stripping warning recurred because libLLVM.dylib was unavailable. Builds completed and guests booted. No debug stripping claim and no reassignment of previous binary qualifications.

## Trust boundary and next decision

The consumer checks its own expectations, freeze ledger and installed tables. Both sides share laboratory sensors. Producer integrity, image measurement, permission to stop, persistent freeze and temporal coverage are model assumptions. Retention survives adapter loss in memory. Power loss was not tested. The first interval aggregates operations up to the first map. Prior authorization must cover every effect even if the reply is lost. Failure after effects leaves the target retained.

Checked operation and attempt counters reject overflow. The journal inherits a 1 MiB logical limit per vector and rejects exhaustion or allocation failure. Multiple journals can coexist. This implementation limit gives no global EFI budget. Size and reserve buffers before porting and test exhaustion. Two initial loans and gigabit speed belong to the guest fixture.

Subject to review, exercise real protocol relations and map changes in controlled laboratory firmware. Observe independently from before the first protected page through retirement. Measure actual partial stop effects on a virtual target. Keep both physical refusals. This result alone warrants no physical collection.
