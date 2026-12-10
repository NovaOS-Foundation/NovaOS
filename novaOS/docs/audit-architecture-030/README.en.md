# First standalone pre-stable release · proposal of 10 December 2026

[Français](README.md) · [Dependency and evidence matrix](matrice.en.md) · [Ethernet lot](../validation/v025-net2/README.en.md) · [Exit decision](../reconciliation-v0300/jalon-prestable.en.md) · [Existing schedule](../reconciliation-v0300/proposition.md)

## Proposed decision

Keep both PCs mandatory. Prioritise a complete lease with the actual broker and, in parallel, an autonomous neighbour read after EFI. No physical test is ready. A8 remains closed, the GM107 veto and all 70 refusals stand. v0.25.0 remains open. This proposal changes no official milestone.

## Coverage

The [matrix](matrice.en.md) identifies 45 work areas, prerequisites, proposed targets, estimates and open exit criteria. **State** S specified, I implemented within scope, M model-tested, G guest execution, P passive physical observation only, ? complete service not located in the selection. No P denotes active Ethernet qualification. Levels can refer to distinct parts of a row. Historical reports apply at their own revisions. Only the linked Ethernet report describes new executions.

**Review** E means targeted examination of the criterion and evidence, P partial examination. Driver tests, registry and locks were reviewed or replayed as indicated. Other findings come from selected source passages, decisions and older reports. Lexical index of 1,165 versioned C, C++, Rust, assembly and Swift paths outside the generated catalogue, including examples and tests. Paths in different repositories count separately. 121 files have passage references. A search term alone establishes neither implementation nor absence. For example TLS can mean thread-local storage.

**Not examined in depth** were off-profile variants, transitive third-party dependencies, the complete command set, redistribution rights for each firmware, every protocol role, physical failure scenarios and full native reproducibility. Check these against distribution manifests and exit tests. No blanket security, compliance or coverage verdict.

### Revisions

[Objects, trees, hashes and passages](sources.json). Git links identify private objects including unpublished commits. Use `git -C ../NovaKernel show SHA:path` locally with the appropriate repository, SHA and path. From the NovaOS root run `python3 -B novaOS/docs/audit-architecture-030/verifier.py` to check objects, anchors, structural parity and graph. Pass the **measured** assembly receipt to also verify its nine inputs.

- Integrator base 5b9b4f38, measured candidate 70d6012c. Only Kernel 84d23581 → 2c0514f9 and Drivers a2e6093b → e947bc16 locks change. NovaNet 2ec802c3 and six other providers stay fixed. Relevant inputs outside Ethernet are unchanged. CUT is a separate pass.
- NovaCoreUtils is locked at 543aeb99. Local 7567578b adds one documentation commit across nine paths. NovaFS is locked at f38b6404. Local cf61fb95 adds two delivery and recovery commits across 21 paths outside the engine. Do not substitute these tips. The remaining five providers including NovaNet match their locks.
- Outside assembly, NovaUI 303e2269, NovaWM cf27aeb4 (matching NovaUI.rev) and NovaGPU 8b336f02 are local host prototypes. This updates the earlier migration inventory. No desktop dependency is imposed on the server. .github 97684125 holds the documentation profile. No GitHub branch was found for these three prototypes, NovaToolchain or the three NovaCompat repositories at review time. No local sources were found for the last four destinations. Their functional requirements remain separate.

## Proposed sequence for review

Commitments come from the [milestone](../reconciliation-v0300/jalon-prestable.en.md), [platform contract](../reconciliation-v0300/contrat-plateforme.md), [connectivity decision](../reconciliation-v0300/connectivite.en.md) and [server acceptance matrix](../reconciliation-v0300/acceptation-serveur.md). Grouping, estimates and intermediate gates below are proposals. Earlier obligations remain due. New scope defaults to after stable.

| Window | Parallel work and exit gate |
|---|---|
| v0.25.0 | Bind rights, queues and credits to the broker incarnation. Measure loss and removal under that authority. In parallel keep NVMe then AHCI/SATA operating separately across Q35 handover. Require a **new command issued by the autonomous kernel**, a distinct witness sector, completion, attributable IRQ, zero writes and continuous protection through drain. [Lot 1](../validation/v025-pcie-voisins/README.en.md) parked storage. Submit the timing of this gate for review. Close Ethernet only after continuous protection, distinct physical decisions and complete traffic on both NICs. |
| Before and during .26 | Start memory, SMP, time, entropy and ABI contracts in parallel. Address accounts/ACLs, protected data and cron. Complete operational configuration, routing, DHCP/DNS, NTP and firewall. Gate .26.1 SSH/SFTP/SCP on custody, rights and cryptography. Start USB and radio dependencies early. |
| .27 and .27.1 | Rust/C/C++ SDKs, bilingual documentation, required POSIX, loader, instances and packages. Cross bootstrap can precede native tools. Decide P9 object identity before freezing persistent rights and restoration. |
| .28 | Signed distribution, standalone installation, rescue, atomic update and verified rollback with compatible rights and formats. Exercise interruption. Encryption, backup and re-enrolment must work together. |
| .29 | Integrate server and required connectivity. Run Rust, C, C++, Cargo, linker and debugger on NovaOS on both ISAs. Rebuild and boot NovaOS from installed sources. Freeze review inputs and repeat affected checks after changes. |
| .30 | First standalone pre-stable only after S01–S16, DOC, SVC, CRON, networking matrix, CPU load, authorised physical installation, recovery and self-hosting. Archive clients by ISA and start backward binary compatibility tracking. Stable requires a later decision. |

Server scope also includes VLAN, bonding, mDNS/DNS-SD, LDAP(S), Kerberos, HTTP/1.1 and 2, WebDAV, QUIC/HTTP3, 802.1X, WireGuard, IPsec/IKEv2, NFSv4.1/4.2, SMB 3.1.1, iSCSI, SNMPv3, Syslog over TLS, SMTP, IMAP and MQTT. Preserve the exact ratified roles. G10/H13, multi-interface support, bilingual SDK, native custody and hybrid cryptography are mandatory. Fully post-quantum Secure Boot and extended compatibility retain their separate schedules.

## Early decisions

1. **Time and identity**. Authenticated time can depend on networking and certificates that already require reliable dates. Define a bounded boot time source and explicit refusal when unavailable. Keep lease deadlines monotonic.
2. **Custody and recovery**. Separate minimal NovaKeyStore bootstrap from full authentication to avoid a cycle. Decide who authorises the first key, what survives restore and when to re-enrol. Repeat identity checks on a P9 clone. Software rollback must never restore revoked rights.
3. **CPU, memory and IRQ**. The 16 CPU cap and fixed masks must evolve before the 1,024 CPU qualification minimum. Exercise partial allocation failure, SMT/NUMA fairness, removal during acknowledgement and the small 384 MiB profile. SRAT presence alone cannot establish placement.
4. **Tool bootstrap**. Separate cross SDK, native build host and rebuilt product. Inventory generators, lateral Git objects, signing tools and licences before removing host dependencies. Review the crypto redesign and check standards, libraries and identifiers before freeze.
5. **Server scope**. Decide hardware error, watchdog, sleep and dynamic removal profiles. Propose safe stop where bounded recovery is unavailable. This grants no extra rights and imposes no universal hot plug requirement.

### Estimates

P0 opens the next exchange, P1 gates autonomy or an approved requirement, P2 needs a profile decision and P3 is outside the critical path. Targets 25–30 abbreviate v0.25.0 through v0.30.0. Dependencies concern exit within each stage. For example .25 needs a subset of IPC, with broader CPU work later.

Ranges are remaining five-day person-weeks for a team familiar with the code, including integration, evidence, documentation, reuse of compatible libraries and one correction cycle. Confidence is low for hardware, protocols, cryptography and compilers, at most medium elsewhere. External delays, replacement hardware and unexpected rewrites excluded. An impossible hardware proof makes duration indeterminate. Do not sum overlapping rows. Re-estimate after the first autonomous handover, custody decision and first native compiler.

## Replay and counting limits

14 areas received targeted examination and 31 partial examination. Four reserved repositories had no usable revision in this survey (NovaCompatPOSIX, NovaCompatDarwin, NovaCompatWin32 and NovaToolchain). There is no supplier source to cite there. Recheck their refs before detailed planning. Private unversioned state is outside scope.

From the root, `python3 -B novaOS/docs/audit-architecture-030/termes.py | cmp - novaOS/docs/audit-architecture-030/termes.json` reproduces the [counts](termes.json) per repository and term including comments. Zero counts depend on extensions, revisions and spelling. The 140 passages in 121 files come from additional targeted reading. Hashes alone establish no execution.

The check compares the projected CoreUtils subtree to the receipt. A negative case with an incorrect identity is rejected. The assembler remains required. Revisit changed inputs and dependent rows when qualifying another tip. This proposal changes no official decision.
