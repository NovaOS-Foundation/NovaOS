# Two holders during NVMe reads · v0.25.0

13 December 2026 · [Français](README.md) · [Recipe and hashes](reproduire.md) · [Reader](relire.py)

**Q35 ran a Ring 3 Ethernet control Child during the NVMe driver's lease.** Each holder had its own SEND root. Revalidation of both roots in a single critical section establishes coexistence at that instant. Continuity between observations remains unproven. All 18 storage observations returned `TitresAbsents` before any Ethernet transfer.

- Dynabook I219-V13 — physical takeover untested. Software admission conditions unmet. Hardware feasibility undetermined.
- MSI E2400 — physical takeover untested. Software admission conditions unmet. Hardware feasibility undetermined.

The passive observations on `e61efb0e` retain their original scope.

## Kernel checks

The private `nvme-titulaire-lab` feature extends the `nvme-vues-lab` read profile. It excludes OEM profiles, physical entry points and other compositions. NovaOS `e6fbb86f` uses NovaKernel `c2f783ab`. All five boots loaded the same ELF on x86_64 Q35 with two vCPUs, 256 MiB, no NIC and a read-only synthetic disk when the controller was present.

1. `sched/process/nvme.rs::session` creates the [control Child](../../../user/nvme_titulaire.rs) after the storage group. The kernel designates its only SEND root as the bootstrap channel. The process checks its privilege level, confirms that RECEIVE fails and sends its PID and privilege level. The kernel checks the source, length and contents of the message. The IPC table supplies the node generation. No channel key appears in the traces.
2. In `exercise`, checks of the [I219 plan](../v025-voisin-invite/README.en.md) and NVMe domain precede the joint check. The storage BAR spans 16 KiB. The two CPU mappings cover 8 KiB. The TGP proposal uses offsets `0` and `0x5000`. Inspection of the new process's page tables found no aliases of private storage frames. No Ethernet page was mapped.
3. `Controle::verifier` borrows the same domain and registry and checks the PID and lease epoch. `titre_froid` checks both processes, channels, nodes and endpoints under the same Core guard. `controler_froid` releases Core before checking the native registry. The UNITES guard has expired by the time the decision reacquires Core. The guard callback under Core reads only immutable borrows. Both titles are revalidated on return. The handshake and waiting happen outside these critical sections.
4. `vide=true` records that `natif::registre_reseau_vide` found zero registered native units. IPC validation also requires the absence of an OEM deposit. This selection has no Ethernet domain with a token. The historical `verifier_domaine_oem_vide` check on an existing domain remains separate. Only the NVMe domain is identified by `domaine=true`. The independent storage decision uses `superviseur_nvme::observer` and the unchanged `Dossier::exiger`.
5. Closing SEND removes the bootstrap designation. The process may exit immediately. The test actor fails after one million yields. The supervisor allows four seconds each for contact and collection. These are test failure bounds. Neither limits the capacity of an interface. Both borrows become unavailable after the lease. The second lease rejects the old SEND generation and the previous storage identity.

## Guest results

Identifiers are boot-local. Both the normal read scenario and the variant created driver/block/client groups 3/4/5 and 7/8/9, control processes 6 and 10 and SEND generations 22 and 44. The NVMe epoch advanced from 1 to 2. The reference series used 6/7/8 for its second storage group. The four storage images are unchanged. The three boundary columns count successful checks confirmed on return.

| Scenario | Leases | Prepared | Active | Before close | Admin | READ issued / delivered | Storage outcome |
|---|---:|---:|---:|---:|---:|---:|---|
| Read | 2 | 2 | 2 | 1 | 16 | 6 / 6 | Two confirmed retirements |
| Driver revocation | 1 | 1 | 1 | 0 | 6 | 1 / 0 | Five quarantined frames |
| Client exit | 1 | 1 | 1 | 1 | 8 | 0 / 0 | Confirmed retirement |
| No controller | 0 | — | — | — | 0 | 0 / 0 | Stopped before creation |
| Ethernet SEND losses | 2 | 2 | 0 | 0 | 16 | 6 / 6 | Two confirmed retirements |

Of 18 checks, 13 passed at decision time and 12 remained valid on return. In the variant the first SEND revocation occurred on a live process before decision. The second occurred after decision and before confirmation. In the ordinary second lease the driver had already exited at the last boundary. The NVMe revocation scenario had already withdrawn SEND. These observations refer to this run. Driver exit order can vary.

The four reference scenarios reproduced 30 administrative commands and seven READs. The controller read 10,752 bytes. The client verified 10,240 bytes. The 512-byte completion in quarantine earned no delivery credit. The variant repeated the 16 administrative commands and six READs of the read case and delivered another 10,240 verified bytes. LBAs 0, 2047 and 1024 supplied 512, 512 and 4,096 bytes per normal read lease. There were zero WRITE or FLUSH commands. Confirmed retirements left eight service frames in guest accounting. Quarantine left thirteen including the five retained frames. The [independent reader](../../../tests/vtd_natif/coexistence_nvme.py) checks sequences and bytes. Mutations used offline copies.

## Next evidence for I219

The next integration point is `physical_dma/natif.rs`. Within `relever_froid`, separate `verifier_domaine_oem_vide` from the fixed description of the test storage neighbour. Preserve the existing path. In the lab only, compare a registered, closed network domain with no published resources against the live NVMe driver's borrow. The [domaine_froid](../../../tests/vtd_natif/invite_oem.rs) constructor already installs its own neighbour. Adding a second storage instance or treating two units as one would invalidate the result. This composition needs a separate decision.

The proposed acceptance test would bind the token to the current Child under UNITES in the presence of a single storage owner. It must reject a unit mismatch, stale token, residual mapping or route before effects and detect a neighbour lost on return. If the units cannot be matched, the refusal must stand. This could establish software domain state. The I219 and Dynabook topology remain absent from Q35.

Dynabook still requires authenticated custody from before exposure through return, exclusive delegation of the child and BAR pages by the resource manager, control over persistent agents including ME/SMM and NVMe continuity with routing on the shared unit. The local reservation and polling do not supply these titles or a route. MSI also requires alias coverage, DMI/PEG isolation, INTx, GM107 exclusion and AHCI continuity. No Ethernet preparation, DMA/IRQ publication, takeover, traffic or return took place.
