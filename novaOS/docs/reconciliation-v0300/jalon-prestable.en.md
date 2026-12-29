# v0.30.0 · first autonomous pre-stable release

**Required before v0.30.0 by project decision of 4 December 2026.** Qualify cryptographic agility, ML-KEM-768 with X25519, ML-DSA-65, hybrid ML-DSA-65 and Ed25519 signatures on executables and updates, hybrid SSH and TLS 1.3, post-quantum certificates and downgrade rejection. Integrate NovaAuth and NovaKeyStore. Preserve FIDO2, PIV and YubiKey. Follow FIPS 203, 204 and 205 as applicable. Use reviewed libraries and check protocol standards and registries before freezing identifiers. Prepare Secure Boot migration. Fully post-quantum Secure Boot follows v0.30.0. Implementation awaits review approval. PCIe Ethernet was the v0.25.0 priority. Since 25 December 2026, a trial on a real PC no longer conditions its closure. [Audit FR](cryptographie/README.md) · [EN](cryptographie/README.en.md)

**Binding decision, 4 December 2026.** Native PCIe Ethernet was to be qualified first for v0.25.0. On 25 December 2026 Théo replaced that condition: v0.25 closes on networking exercised under QEMU, with no new trial on a PC. Ethernet on a real PC is still required. USB-A/C Ethernet, security and concurrent interface selection and failover are also required before v0.30.0. On 29 December 2026 Théo moved internal PCIe and CNVi Wi-Fi and iPhone and Android USB tethering: they are required between the pre-stable and the first stable release. See [dependencies and acceptance tests](connectivite.en.md).

**Project owner decision, 28 November 2026. Functional scope frozen.** v0.30.0 must install natively on physical hardware, support daily operation of a complete server and native development, and build NovaOS from inside NovaOS. The first stable release will receive its version and date after qualification and feedback from daily use of the pre-stable release. Published revisions retain their original evidence. [Français](jalon-prestable.md) · [Official roadmap](proposition.md) · [Decision register](decisions.md)

As of 30 November 2026, T1–T6 is integrated for the experimental NovaFS P9 profile on Q35 and ArmVirt. The Ethernet v1 port exchanges filtered frames on both architectures. The [userspace IPv4/ARP and IPv6/ICMPv6/NDP stack](../architecture-ethernet/socle-reseau.en.md) has completed qualification on the private lab link. [Current priorities and proposed mandate (FR)](priorites-apres-t6.md) · [T6 qualification (EN)](https://github.com/NaviStorm/NovaOS/blob/5216a8008ffb96a18d2df03f228acb9d10bd2bce/novaFS/docs/transactions-natives/t6/report.en.md)

## Release order

**Théo's decisions, 18 to 29 December 2026.** v0.25 closes on networking under QEMU. Then come v0.26 (USB), v0.24.1 to v0.24.3, and v0.27 (networking). Phases 0.24.0 to 0.24.3 shipped on 27 December 2026 and 0.24 closed on 29 December 2026. Earlier documents keep the old numbers: v0.26.x became v0.27.x, v0.27.x became v0.28.x, v0.28.x became v0.29.x, the v0.29.x candidate became v0.31.x and the v0.30.0 pre-stable became v0.32.0. Contents are unchanged, apart from the additions of 29 December 2026 below and the move of Wi-Fi and tethering. QEMU qualification is not physical qualification.

| Release | Content |
|---|---|
| v0.26.0 | Full USB xHCI stack, hubs and hot-plug. USB mouse excluded. |
| v0.26.1 | USB mass storage, BOT then UAS. Logs on the boot stick. |
| v0.24.1, v0.24.2, v0.24.3 | Continuation of v0.24.0. Shipped in v0.26.6 to v0.26.8. |
| Before v0.27.0 | Closure of 0.24, then the hardening and backup work listed below. |
| v0.27.0 to v0.29.2 | Networking, SDK, application and distribution lots, formerly v0.26.0 to v0.28.2. Also takes the PC Ethernet trials [deferred from v0.25](../cloture-v0.25.0.en.md#deferred-to-v027). |
| v0.30.0 | AHCI/SATA, read then write, with NovaFS. |
| v0.30.1 | USB Ethernet, CDC-ECM/NCM then AX88179. |
| v0.30.2 | Remaining physical qualifications, including NVMe on a real SSD. |
| v0.31.x | Integrated candidate, formerly v0.29.x. |
| v0.32.0 | First autonomous pre-stable, formerly v0.30.0. |

### Order of 29 December 2026

Accepted by Théo, one work item at a time and with no dates. It approves neither PC trials nor releases.

| When | Added work |
|---|---|
| Done | 0.24 closed on 29 December 2026: general tests rerun, storage failures exercised, defects fixed in v0.26.12, [closure record](../cloture-v0.24.0.en.md). |
| Before v0.27.0 | USB fuzzing. Complete the randomisation of program memory addresses. Backup and restore of accounts and files with their rights. Accounts kept from one release to the next. Then three APIs, in this order, each with its own release and PC trial: limits and quotas, shared memory, threads and floating point. |
| v0.27.0 | Network fuzzing while the stack is built. Network card and USB exercised together. Clock and grouped wait APIs. |
| v0.27.1 | Several parallel sessions, shipped with SSH. Key custody by NovaKeyStore. Sender identity API. |
| v0.28 or v0.29 | API to launch a program with chosen rights. |
| v0.29.0 | ACLs, ahead of NFS file sharing. |
| Before v0.32.0 | Accounts, encrypted files and scheduled tasks on AArch64. Per-account disk space quota. Tests with 4,096-byte sectors. |

These seven APIs are general purpose. The graphical interface will build on them and stays after v0.32.0. [Technical choices, starting quotas and security rules](../choix-techniques.en.md).

**Required between the pre-stable and the first stable release, exact place to be set:** Wi-Fi and iPhone and Android tethering, full SSD encryption, processor microcode, tracking of known vulnerabilities, file and disk fuzzing, an outside expert review, disk health, long runs with power cuts, and power management.

## Critical path and exit evidence

| Stage | Dependency and candidate acceptance evidence |
|---|---|
| 1. Native foundation and contracts | Freeze public ABI and IPC formats per ISA, capability, memory, process, thread and file contracts. Deliver working native APIs for the frozen profile, official Rust/C/C++ SDKs and complete French and English references, examples and errors. Archive v0.30.0 ELF clients and manifests. Subsequent releases must execute these binaries unchanged on the same ISA within the same contracts and grants. This obligation starts with pre-stable. |
| 2a. Installation and recovery | In parallel with tooling, qualify drivers and distribution on both reference VMs. Under separate physical authorization, identify supported hardware and a dedicated target, install, remove the installer, reboot from the target alone, verify data and exercise recovery. Record protection of other media and profile limits. Native installation on physical hardware is a release gate. Earlier Live observations only cover their tested paths. |
| 2b. Daily development | On the native foundation run the Rust, C and C++ compilers, Cargo, linker and debugger inside NovaOS. On both ISAs build and run each sample from source. Exercise a breakpoint, delegated inspection, resume and refusal for another principal’s target. Record commands, symbols, diagnostics, versions and hashes. Deliver French and English help and manuals. Before v0.30.0 qualify the POSIX subset needed by server applications and these tools. |
| 3. Self-hosted build | From the installed system use identified NovaOS sources and a versioned bootstrap toolchain. Build the kernel, required components and bootable distribution with tools running on NovaOS. List external inputs and bootstrap binaries, retain logs and hashes. Boot the rebuilt image, verify revision, memory, scheduler and native application launch. Repeat on announced architecture profiles. Record cross-builds on macOS as separate evidence. |
| 4. Full server and daily use | Retain S01–S16 and existing acceptance gates on QEMU x86_64 and AArch64, including remote administration, networking, backups, recovery, documentation, rights and key security. Combine physical, application and self-build evidence for the same candidate. Record real use across sessions, reboots, update, incidents and recovery. Agree profiles, duration, performance and memory thresholds and stop criteria before testing. Publish gaps, impact and disposition. |

Native tools depend on the native contracts. Physical installation and server qualification can proceed in parallel as their contracts freeze. At integration reviews, track dependencies, reusable evidence and evidence invalidated by changes. All paths converge on the same identified candidate. Existing CPU obligations (including qualification at 1,024 logical CPUs), networking, NovaFS, NovaAuth, NovaKeyStore, scalability, security, performance and memory gates keep their approved milestones. Adapters and services run in userspace. A new microkernel dependency requires a necessity assessment, measurement and authority review. [Server acceptance](acceptation-serveur.md) · [API and SDK audit](../api-publiques/README.en.md)

## Scope control, risk and technical debt

By default new features enter the backlog **after the future first stable release**. Previously approved deferrals retain their own schedule. Extended POSIX/Linux, Darwin and Win32 compatibility were specifically planned **after v0.30.0** in successive releases. On 27 December 2026, Théo dropped direct Linux compatibility in favour of the hypervisor; Darwin and Win32 compatibility remains to be confirmed. The order now in force is: `vi` rebuilt from a light Vim, graphical interface and USB mouse (with Rust windowed applications: egui on NovaWM, then winit), first stable release, CPython, hypervisor, then macOS and Windows if confirmed. [Roadmap, in French](../feuille-de-route.md). The documentary inventory can progress independently. Each change to the freeze needs a scope classification, cost, dependencies, impact on evidence and an owner decision. Fixes and qualification work needed to meet frozen requirements retain their priority.

| ID | Owner | Signal and closure evidence | Status |
|---|---|---|---|
| R1 physical installation | Drivers and distribution | An ambiguous target or insufficient isolation puts other media at risk. Close with an approved dedicated target, separate consent, autonomous boot and tested recovery. | Open |
| R2 host dependency | Toolchain | A generator, library, linker or debugger still runs outside NovaOS. Close with the build dependency manifest, language samples and a booted self-built image. | Open |
| R3 ABI breakage | API and SDK maintainers | An existing client fails to load or requires more authority. Preserve the per-ISA corpus and exercise old binaries and denied operations on successors. | Open |
| R4 service and rights recovery | Services, NovaFS, NovaAuth and NovaKeyStore | Remote management, recovery or revocation fails after an incident. Run approved scenarios and independently check data and rights. | Open |
| D1 loader and adapter costs | Loader and SDK | Demand loading, code sharing or zero unused-layer cost lacks evidence. Measure pages, CPU and latency for each dependent subset before delivery. | To qualify |
| D2 catalogue and language parity | Providers and documentation | External inventory, native mapping or translations are incomplete. Track gaps by edition, address server/toolchain blockers first and schedule the rest by module. | Open |
| R5 daily operation | Integration and operations | Repeated workloads reveal instability, memory growth or latency regressions. Freeze thresholds, link incidents to the candidate, retest fixes and publish the usage report. | Open |

At each review update status, owner, next check and evidence. Escalate unresolved blockers that conflict with frozen scope. Pre-stable acceptance and the future stable decision are distinct. These are acceptance criteria for future candidates. This audit supplies documentary evidence only.
