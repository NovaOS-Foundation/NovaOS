# NovaOS v0.25.0 · NVMe PCI reservation and CPU mappings

13 December 2026 · [Français](README.md) · [Procedure, revisions and evidence](reproduire.md) · [Earlier registry](../v025-registre-nvme/README.en.md)

**Dynabook I219-V13 and MSI E2400.** Physical takeover was never tested on either computer. Software admission conditions remain unmet. Hardware feasibility remains undetermined. The passive observations on `7fde4fa2` are separate. A8 remains closed. Live is unchanged. Physical mandate 3 has not started.

## Before the first CPU mapping

In the private `nvme-registre-lab` profile, the manager that validated the inventory retains the entire memory BAR0 of `0000:00:06.0` and issues a single key to that BAR. The kernel-local counter cannot wrap. Its values stay out of the traces. The key moves with the BAR and carries no PID or predicted lease epoch. Another admission with identical geometry fails the identity check.

`Registre::verifier_alias` checks the key, function, PCI identity, class, physical index and full range. It requires a unique entry and no conflicting memory reservation anywhere in the 16 KiB extent. Two aligned physical and virtual address pairs must match the supervisor’s exact plan in order at offsets 0 and 4,096. The MSI-X table and PBA pages remain outside the mapping. This geometry is specific to the Q35 model. Other devices inherit no size limit. No additional device pages are allocated.

In `nvme_domain.rs`, `discover` checks the complete plan before installing the first mapping while holding an exclusive borrow of the registry. Admission requires both removals to be confirmed. Following the Ring 3 manager’s decision, `Domain::new` checks again before installing its first mapping. The domain needs the same key and both successful mapping records to bind the actual owner and lease epoch. Consecutive leases can share these domain mappings. An expired lease cannot authorize a fresh mapping.

## Memory contract and failure handling

The historical `memory::map_io` accepts an existing identical leaf. Success alone could not show who inserted it. The private profile uses `map_io_nvme_exclusif` under the same page-table borrow. The shared `installer_feuille_io` predicate invokes insertion only for a missing descriptor. The exclusive entry rejects any existing leaf, even an identical one. The ordinary entry preserves its earlier behavior. No actual double assignment was observed.

- In `memory/tables.rs::insert`, returned failures precede publication of the new leaf. After a successful first insertion and a failed second one, only the first entry can be removed. After two insertions, a failed business check or engine creation causes cleanup in reverse order. Admission stays closed.
- Removal checks the plan and the insertion records. `unmap_lab_io` checks the actual leaf. `remove` clears the leaf, invalidates the translation and returns the physical address. The final address comparison can fail after deletion. Each page stays outstanding until positive confirmation. At the first uncertainty the manager stops and retains the exclusion. `finish` prevents a second attempt from `Drop`. Quarantine retains the domain mappings and registry. Removing both mappings does not release the PCI range.
- A kernel stop during an unacknowledged TLB invalidation returns no usable result. The host interruption case uses a private array and controlled unwinding. No guest fault was injected.

The guest reader checks events after each operation, the loaded product and manager exits. The key and virtual addresses are compared inside the kernel and never exported by these messages. The reader does not directly inspect guest page tables or TLBs.

## Acceptance of `5b8d2912`

Four sequential Q35 x86_64 boots with 2 vCPUs, 256 MiB and no NIC. The same loaded ELF was used for all four. Its four actors match `78688864`. All three boots with a controller reported BAR0 at `0xc000000000`. The only page offsets mapped were 0 and 0x1000 in that order. Confirmed removals occurred in reverse order.

| Scenario | Driver / block / client PIDs and epoch | Mappings / removals / retained pages | READ / QEMU completions / client deliveries | Domain result |
|---|---|---|---|---|
| Read | 3/4/5 at 1 then 6/7/8 at 2 | 4 / 4 / 0 | 6 / 6 / 6 | Two retired leases, eight service frames |
| Revocation after submission | 3/4/5 at 1 | 4 / 2 / 2 | 1 / 1 / 0 | Quarantine, eight service frames and five retained |
| Client exit | 3/4/5 at 1 | 4 / 4 / 0 | 0 / 0 / 0 | Confirmed retirement, eight service frames |
| No controller | None | 0 / 0 / 0 | 0 / 0 / 0 | No admission |

Each of the six phases across the three boots with a controller checked the plan before its first mapping. The kernel confirmed 12 insertions and 10 removals. During quarantine both domain mappings were retained without any removal attempt. The completion seen by QEMU gave the client no credit. Seven READs transferred 10,752 bytes in the model and the client verified 10,240. The 30 administrative commands and seven READs match the baseline. No WRITE, FLUSH or additional command was issued.

All 16 conflicting requests were rejected, including four after lease closure. The supervisor observed four leases and twelve `TitresAbsents` refusals. Independent platform titles, corroborated assignment, period provenance and a verified route remain missing. No Ethernet preparation took place.

Mapping and removal failures, identity substitution and attempted reuse ran on Darwin ARM64 and Rosetta. The historical transition fixture now starts with the original registry before lease binding. Substituting a fresh registry is a separate negative test. The [Rust tests](../../../tests/vtd_natif/alias_nvme.rs) exercise the shared loops with inert callbacks. The [reader](../../../tests/vtd_natif/alias_nvme.py) checks chronology, pages and totals. All 33 mapping mutations per ISA use copies.

## Shared I219 and NVMe controls

The existing common decision is `physical_dma.rs::superviseur_nvme::Dossier::exiger`. The guest consumes the actual domain borrow. The host cold path calls this same check through `Attribution::du_domaine` and `Attribution::reference`. A full reference also requires matching the storage holding against the scope, shared unit and continuity evidence. That part of the relay remains host-only. No combined I219 and NVMe registry was constructed in the guest.

**Proposed next step.** Share a descriptive page-offset and overlap check between the reservation manager and the checks in `lecture_bornee.rs::Mac::vue`. Preserve the source of each range, distinguish bus addresses from CPU addresses and keep the existing `memory::vue_io_exacte` leaf check. The host acceptance test should accept a disjoint neighbor and the sparse TGP view at offsets 0 and 0x5000. It should reject an overlap confined to the unmapped NVMe tail, a substituted function or one extra Ethernet page before effect. The Q35 registry targets an emulated NVMe device. Its key cannot serve as an I219 reference.

A platform authority must establish custody before first exposure and maintain it through return, account for persistent agents and justify delegation of each child and page. For the Dynabook, NVMe continuity on the shared unit and the route remain open. On the MSI, aliases, the AHCI neighbor, INTx conditions and GM107 non-interference require separate evidence. These tests establish no PI/GCD transfer, platform title, physical drainage or hardware admission.
