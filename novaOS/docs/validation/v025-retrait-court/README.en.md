# Ethernet v0.25.0 · Retirement before the first wrap

10 December 2026 · [Français](README.md) · [Reproduce](reproduire.md) · [Results](resultats.json) · [Platforms](plateformes.en.md)

**Short retirement is closed on both serialized RAM models.** A silent lease can return its allocations for actual reuse in this model. Physical takeover remains denied. A8 closed, v0.25.0 open.

## Cause and change

At the [lot 7 baseline](../v025-net7/README.en.md) the producer populated its inventory through traffic and required every entry at close. An untouched slot was missing. It also assumed paired traffic, a final offer and one ALX notification. The coverage condition first appears in `27d73320a2064c89456c280e517e7eb3d36a6d5f` (source review). This laboratory limitation could force retention. It establishes neither a silicon defect nor a kernel traffic minimum.

1. Under protection before bus mastering, [initialiser](../../../tests/ethernet_pci/files7.rs) checks bases, cursors, causes, no pending access and journal origin, then reads every zero descriptor. TGP has 512 entries and ALX 768 for 256 indices per direction. ALX has separate RX offer and return descriptors. An unwritten ALX doorbell differs from wrap to zero. TGP's two setup writes are accounted for separately from deposits.
2. The supplier RAM bus observes CPU and NIC writes on their common path, without aliasing in this model. Checked absolute rank, address, length and bytes must match. The last four mutations suffice for the current serialized step. Gaps, overflow and even reverted changes prevent return. This instrumentation is specific to the model.
3. The [cycle](../../../tests/ethernet_pci/partage.rs) distinguishes never posted, engaged, completed awaiting settlement and settled by last rank per index. An outstanding internal offer remains an identified liability until safe withdrawal. Foreign loans and unmatched completions are rejected. The profile keeps one outstanding operation per direction, a paired prefix and an optional one-way tail. Silent runs have no cause or notification. With traffic, TGP polls and ALX exercises one modeled notification then polling. These counts apply to the scenario. There is no general MSI bijection.
4. The broker still requires protection, freeze, CPU revocation, family-specific idle, drain, masks and IRQ/DMA acknowledgments. Four complete observations must agree after invalidations, sealing, preparation for loan return and return of local ownership. Each accepted observation covers **every** slot, bytes, ranks, heads, publications and causes. Protection is checked again before release. Driver declarations alone never suffice.

## New evidence

On **each** Darwin run (native ARM64 and x86_64 under Rosetta), 52 tests passed and the two private inventory tests passed separately. The [reader](relire.py) recomputes expected events, checks boundaries, neighbor and decisions in order, and compares architectures. It rejects 21 offline mutations per architecture. The cycles below are nested in the tests.

| Per family per architecture | Observed outcome |
|---|---|
| 13 profiles, two incarnations each | 0/0 and 1/1 with and without final offer, 4/4, 3/0, 0/3, 3/1, 1/3, then 255, 256, 257 and 513 pairs. Four observations per return. Numbers denote traffic, ring depth remains 256. |
| Reuse | 13 reuses plus a transition from 513 pairs to zero without offer. Same allocations and addresses, verified clearing, incarnation 5 then 6, epoch 6 then 7. |
| Denial | Unknown origin, missing slot, modified virgin slot, write then restore, foreign loan, residual cause, missing observation, late cause after local return. A successful first return also precedes rejection of a stale completion presented alone to the next lease. |
| Balance | 29 returns, 9 terminal retentions. Each such denial keeps 258 TGP or 259 ALX pages and denies dependent readmission. The neighbor witness stays intact. A NIC completion alone cannot credit the holder. |

The historical reader recovers the exact 103 balances per architecture and rejects its 13 mutations. Sparse RAM placement at 384 MiB and 4, 16, 32, 64 and 128 GiB covers historical controls including 513 pairs. New cases use 384 MiB because traffic count affects neither allocation nor translation. No memory pressure claim. All 70 path denials match and the GM107 veto stands.

The NV25 host peer imports the changed bus. Across both architectures the reader verified 18 exchanges over pairings of three profiles, 4 refusals and 22 distinct challenges. Rust processes exercise the ports. Python interprets the challenge, prepares the response and checks the reply. Both bare libraries were compiled for both targets without execution there. Two lock chain tests passed on isolated copies.

## Attribution and limits

[Assembly identity](identite.json) isolates three test files, the NovaDrivers lock alone and two receipt artifacts. The other 8,735 files or links are identical. All nine locks are checked including compositions bound to the new integrator revision. No change to contracts, guest code or the 48 ABI selectors.

Guest results remain attributed to lot 7 revision `a9c7a51a03fc1c91a181d4c048a13c960b304b30`. Only its validation directory changed up to baseline. The three changed modules feed host tests. Guest inputs for Q35 Ring 3, ArmVirt/GICv2 EL0, 82574L and autonomous NVMe/AHCI remain identical. No new boots, qualification of those binaries, ALX timing or new protocol. Death between TX consumption and DD and an old DMA or IRQ completing in hardware after sealing remain unexercised. MSI 3/4 remains unexplained.

During preparation, an out-of-scope TX reference in the rejection branch prevented compilation. The scenario now supplies its own payload and remains exercised. The initial reader also expected the late TGP cause on ALX. It now checks 1 and 0x8000 respectively without changing the trace. The recipe documents assembly and comparison preparation failures.

Remaining decisions concern [platform evidence](plateformes.en.md), then integration and separate physical trials for both machines. No Live authority or official roadmap change.
