# v0.25.0 — Private reservation and driver process lifetime

11 December 2026 · [Français](README.md) · [Recipe and revisions](reproduire.md) · [Counts and digests](resultats.json)

**Partial completion of function 5.** The kernel can keep an unpublished receipt and reject further use on the first close event. The two halves of the evidence use distinct providers. Darwin exercises the native reservation against a represented unit. Q35 and ArmVirt run isolated processes with the shared deposit logic and NET4 guest pages. Neither VM issues a native OEM receipt. Neither PC is admitted.

## Authority and lifetime

* In NovaKernel `sched/process/ipc/mod.rs::depot_prive`, the supervisor supplies a kernel Child and a non-clonable receipt. The kernel checks the full PID including its non-reused serial, live address space, exact SEND permission, availability and ownership of the endpoint root. The deposit binds PID, capability key and node generation. Failed attachment returns the receipt to the supervisor. Userspace never holds the native receipt.
* One x86 OEM slot in the IPC domain follows the [existing exclusive vector](../v025-reservation-oem/README.en.md) 0x56. No duplicated tables. While occupied the slot rejects another attachment. The unsafe constructor remains limited to hardware. The opaque receipt exposes confirmation and conditional cancellation internally.
* A validated IPC_CLOSE, Domain::death or node removal through unlink records the first closing reason and inhibits further use. An unrelated actor, an old process in the same slot or another node generation cannot settle the deposit. Drop never releases it.
* After reaping on x86, Child::join invokes supervised settlement. The supervisor may also settle revocation with the exact child. Until then, the deposit stays tracked and blocked. Its slot remains occupied throughout validation. The scheduler guard is released before UNITES. No PORTAL wait under UNITES. Native cancellation checks the token, epoch, published structures, private tables and frames. Disabled interrupts at settlement or failed checks leave the receipt retained. There is no transition to an active domain.
* No production caller has the required continuous protection to supply an OEM receipt to confier_oem. No binding between 16-byte and 32-byte identities, new public right, publication, active title, BAR/MAC access or arming.

## Observations

**Darwin ARM64 and x86_64 under Rosetta.** The host harness compiles the supplier's natif.rs and deposit body, adapting four target guards. Process slots, nodes, interrupt state, allocator and unit are represented. Production reservation, confirmation, attachment and cancellation run. Each certain close returns 263 TGP or 264 ALX frames, including five table frames. A new epoch rejects the previous token. Wrong owner, key, extra rights, stale node, wrong supervisor and double settlement fail. Changing the last table after the exit signal preserves the entire lot, blocks reopening and protects the neighbour. TGP also retains with interrupts disabled and the unit mutex already held. No host signal counts as a guest death.

Per ISA, 27 native harness tests including 13 reservation cases and four new tests, 51 VT-d, 32 passive and 55 Ethernet tests passed. Two private inputs excluded from the latter run are covered by dedicated DMAR and route checks. The targeted handover rerun is included in the 55. Compile failure E0502 while a view is borrowed is expected. Both successor chain tests passed. Nine locks checked, only NovaKernel changed. Bilingual registry and 48 selectors preserved. The private reports reproduce 40 Dynabook and 30 MSI denials including the GM107 veto.

**Guests.** Q35 Ring 3 and ArmVirt GICv2 EL0 at 384 MiB each execute the following cases. NET4 keeps a RAM receipt inside the lease with the same generic deposit and signals. Real IPC capability checks reject another process and a stale origin. The driver submits the plan over PORTAL. The fixture inhibits it before the first register write. Stale calls fail. The supervisor checks process death, delivery purge, no loans or outstanding work, authority, page integrity and lack of programming. Free page counts bracket each certain release.

| TGP / ALX generations | Event | Returned TGP / ALX | Retained TGP / ALX |
|---|---|---:|---:|
| 2 / 3 | Holder IPC_CLOSE, duplicate denied, exit 0 | 259 / 260 | 0 / 0 |
| 4 / 5 | Normal exit without a prior close | 259 / 260 | 0 / 0 |
| 6 / 7 | Forced stop_process at checkpoint 19, join observes exit 125 | 259 / 260 | 0 / 0 |
| 8 / 9 | Supervisor closes node before exit 0, no userspace IPC_REVOKE call | 259 / 260 | 0 / 0 |
| 20 / 21 | Injected loss of protection, terminal retention and stale admission denied | 0 / 0 | 259 / 260 |

Each guest lot includes 258 or 259 model pages and a control frame. Per ISA, 2,076 cumulative returns across eight cycles and 519 retained frames in the two loss cases. These totals cover only the ten cases above. The 27 terminal cases retain their own records and preserve the four previous neighbours. No uncertain frames are reused. Stale guest generation rejection and native quarantine blocking group reopening on the host are separate observations.

**Regression checks.** Ten additional NET4 cycles per ISA, each with 410 TX and 404 RX against the software peer, matching dialogue hashes, IPv4/IPv6, DHCP, DNS, UDP and TCP. Each trace rejected 793 NET4, 30 isolation, 54 page and 20 notification offline mutations. Three additional Q35 boots exercised the emulated 82574L with a SATA witness. Both nominal cases released eight frames twice, eight shared in multi-reprise and eight new in multi-neuf. In retard one wait was purged, debt and eight frames retained, readmission denied. None of these results transfers to OEM hardware.

## Remaining scope of mandate 2

1. **Origin and authority.** Evidence consistency checks exist. Authenticity, continuous protection and a valid active delegation are missing. A8 still reaches relever_avec_titre(None) before any MAC access.
2. **Resources.** Conditional private reservation is available. Active OEM publication and readback of real pages, domain and interrupt route remain unconnected.
3. **Transport.** Family plans and validation exist in the lab. Active operations against admitted resources remain to be implemented.
4. **Acknowledgements.** Readers exist. Production of ordered MAC/PHY idle, DMA and IRQ observations remains missing.
5. **Driver lifetime.** Private ownership and close covered as above. Active title withdrawal still needs integration with OEM waits, notifications, loans and revocation during exposure.
6. **End to end.** No complete OEM takeover and release or physical exchange. Qualification requires a separate decision.

[Platform constraints](../v025-garanties-admission/README.md) remain. Dynabook needs initial protection, BAR exclusivity, bounded agents and handover preserving NVMe, MAC/PHY idle and SWFLAG. MSI needs its own protection and exclusivity, bidirectional paths including GM107, SATA preservation, ALX idle and MSI delivery and purge with INTx masked. MSI 3/4 remains unexplained. Death after TX consumption before DD and prior DMA/IRQ completing after sealing remain unobserved. A8 closed, v0.25.0 open. Mandate 3 has not started.
