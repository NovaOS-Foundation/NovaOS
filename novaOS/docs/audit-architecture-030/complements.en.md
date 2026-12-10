# Follow-up for the 31 partially reviewed areas

[FR](complements.md) · [EN](complements.en.md) · [Audit](README.en.md)

Proposal for review. The lot 2 report and matrix retain their original scope and revision. Each row specifies the next check and evidence to collect. Links lead to existing sources, dependencies, priorities and effort assumptions. This list initiates no additional campaign and makes no official roadmap change.

| Area | Check and criterion to document |
|---|---|
| [PF](matrice.en.md#pf) | Cross-check firmware tables and device trees against claimed resources. Require one owner per sparse segment and documented overlap rejection. |
| [MEM](matrice.en.md#mem) | Exercise simultaneous frame, table and IPC exhaustion with outstanding loans. Check kernel reserve, propagated errors, balances and quarantine at each failure. |
| [PM](matrice.en.md#pm) | Map shared power and reset domains. Define permitted transitions and evidence of restored protection before resume. Decide server hot removal scope. |
| [CPU](matrice.en.md#cpu) | Inventory bounded tables, masks and IDs. Relate SMT/NUMA topology to affinity and placement. Measure fairness, contention and exhaustion on appropriate profiles ranging from small memory to the planned 1,024 CPU threshold with sparse IDs. |
| [FP](matrice.en.md#fp) | List permitted ISA states. Compare two tasks across preemption, migration, signals and faults. Check compiler flags and unsupported extension rejection. |
| [TIME](matrice.en.md#time) | Correlate RTC, monotonic clocks and logs. Exercise drift, missing date, backwards jumps and sleep. Define NTP policy and verify deadlines and certificates. |
| [RAS](matrice.en.md#ras) | Separate AER, MCA, ECC and APEI by platform. Classify corrected faults, page isolation and mandatory stop. Verify durable records and non-reuse after simulated faults. |
| [WD](matrice.en.md#wd) | Identify watchdog ownership across EFI. Review independent clock, deadlines and reboot limit. Require a stalled-progress case during an open transaction. |
| [FS](matrice.en.md#fs) | Compare P9, service and T6 guarantees per durable operation. Exercise exhaustion, concurrency, power loss, repair and readback. Review format changes separately. |
| [USB](matrice.en.md#usb) | Map xHCI, hubs, power and address budgets, classes and transfer authority. Specify balances after simulated removal in flight before any authorised campaign. |
| [LINK](matrice.en.md#link) | Build the USB Ethernet, PCIe/CNVi Wi-Fi and Android/iPhone matrix. Identify firmware, rights, pairing and key dependencies. Verify selection and failover. |
| [FW](matrice.en.md#fw) | Trace both IP families and directions through routing and filtering. Exercise fragments, ICMPv6, expiry, interface changes and state exhaustion. Verify restored policy. |
| [RNG](matrice.en.md#rng) | List consumers before and after entropy readiness. Characterise sources and reseeding. Require refusal under unknown quality and separation after cloning or resume. |
| [AUTH](matrice.en.md#auth) | Map identity, session, ACL, revocation and custody per operation. Check minimal delegation, expiry and restoration without resurrecting rights. Keep R2/H19 suspended. |
| [CR](matrice.en.md#cr) | After design review pin versions, licences, identifiers and vectors for approved primitives and protocols. Verify interoperability, hybrid signatures, downgrade refusal and small-profile cost. |
| [SVC](matrice.en.md#svc) | Trace service graph, identity, configuration, shutdown and recovery. Exercise missing dependencies, restart loops, limits and missed cron jobs without duplicate execution. |
| [LOG](matrice.en.md#log) | Separate console, lab traces and operational audit. Define ordering, timestamps, retention, redaction and access. Verify rotation, full disk, restart and collector loss. |
| [SSH](matrice.en.md#ssh) | Map SSH/SFTP/SCP roles, rights and cryptographic dependencies. Verify host identity, custody, revocation, approved negotiation, recovery and audit with two compatible implementations. |
| [BOOT](matrice.en.md#boot) | Trace verified bytes from loader to mappings and recovery. Verify signatures, revocation and signed rollback. Separate firmware trust, OS trust and post-quantum migration. |
| [BACK](matrice.en.md#back) | Define a consistent unit of data, metadata, rights and secrets. Restore to a separate target and verify modes, links and applications. Record non-exportable secrets, re-enrolment, loss and recovery time. |
| [INST](matrice.en.md#inst) | Trace target selection and confirmation, partitioning, boot and recovery. Prepare neighbouring volume controls and interruption cases on isolated images. Reserve native validation for separate approval. |
| [UPD](matrice.en.md#upd) | Define atomic commit and schema compatibility. Interrupt a copy at each boundary. Require coherent old or new system, preserved revocation policy and usable rescue. |
| [CLI](matrice.en.md#cli) | Inventory shipped commands, nova-cli readers and vi_wire interfaces. Check streams, Unicode, errors, bilingual help and least privilege without resuming suspended ports. |
| [POS](matrice.en.md#pos) | Derive the required POSIX subset from server and compiler builds. Map native semantics, errors, cancellation and dual-ISA port tests per API. |
| [TOOLS](matrice.en.md#tools) | Inventory resolved compilers, assembler, linker, libraries, Cargo and debugger. Define Rust, C and C++ bootstrap stages and require native execution of each essential tool. |
| [SELF](matrice.en.md#self) | Trace all build inputs, generators, EFI tools, auxiliary objects and signatures. Rebuild under NovaOS without host fallback, compare and boot the rebuilt product. |
| [PROTO](matrice.en.md#proto) | Split S01–S16 by approved role. Require external interoperability, access control, failure, recovery, concurrent load and accepted thresholds for each. Re-estimate by family. |
| [GUI](matrice.en.md#gui) | Compare local UI, WM and GPU revisions, host dependencies and native contracts. Bound software rendering evidence and port work independently of server delivery. |
| [COMP](matrice.en.md#comp) | Separate required POSIX from extensions and Darwin/Win32 proposals. List source needs, rights and planned compatibility tests without extra binary commitments. |
| [VFS](matrice.en.md#vfs) | Decide persistent identity, namespace and P9 policy binding. Verify cloning, concurrent rename, private temporaries, quotas and unambiguous restored ownership. |
| [EXEC](matrice.en.md#exec) | Bind manifest, signature, mapped bytes, ABI and capabilities per instance. Verify blocked streams, cancellation, resource return and compatibility of older executables on both ISAs. |
