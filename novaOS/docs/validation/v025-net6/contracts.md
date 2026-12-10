# TGP and ALX withdrawal contracts

[Français](contrats.md) · [Results](README.en.md) · [Sources and revisions](sources.md)

Read the phases in order. **Every row is necessary.** Deny admission if custody is missing. Once committed, any error, missed deadline, generation change or missing observation requires Q. Q retains the allocation, remaining necessary translations and reservations, forbids reuse and maintains exclusion. Never restore a removed route just to complete the record. Only the last common row may return the allocation. An incident after returning a semaphore does not justify a compensating write.

K, D, B, L, F and V refer to the [sources](sources.md). Registers are hexadecimal BAR0 offsets unless marked PCI. This is the laboratory contract and the evidence required by a future privileged consumer. It authorizes no PC operation.

## Common boundaries

| Phase | Observation and required acknowledgement | Decision and missing evidence |
|---|---|---|
| 0. Scope | K, V. Same unit, group, full SID and alias set, domain, incarnation, epoch, owner, IRQ destination and index. Check continuous custody from the first allocation, UEFI withdrawal and neighbour reservations. Recheck each boundary. | B supplies custody and platform effects in RAM. No admitted Live producer. UEFI success or a final context alone is insufficient. |
| 1. Close producers | K, D. Stop submissions, revoke CPU access, mask sources and freeze IRQ accounting. Snapshot absolute counters, holders and loans. Bound outstanding operations under custody. Before private stop orders require BME off, INTx masked, MSI/MSI-X disabled and port ownership. | Q on any open path or unknown completion. Driver exit leaves possible DMA writes to account for. B exercises the software order. Hardware cut-off and finality still need evidence. |
| 2. Controller | Apply the family matrix below. K checks idle before and after drainage and at source closure. D corroborates the same observation under the same custody. | Q on disagreement, ambiguous access, persistent producer or unexpected transition. Equal modular indices prove neither wrap count nor drainage. |
| 3. IRQ | K, V. Purge local delivery, remove the reserved IRTE, invalidate its IEC index, check WAIT and purge the destination vector again. Check residual causes including PCI Status.Interrupt Status and neighbour routes. | Q if a notification can still reach the successor. A destructive cause read belongs to the single accountable handler. Missing messages settle nothing. |
| 4. DMA | K, V. Under unit custody invalidate contexts for every SID and the domain IOTLB with read/write drainage at the last alias, wait, remove contexts, repeat and wait. Bind each WAIT to queue, status page, sequence and target. Check head/tail progress, errors and neighbours. | Q on gaps, missing aliases, foreign acknowledgements or unbounded transactions. WAIT covers the remapper. The endpoint and paths outside it need separate evidence. Order exercised in RAM and separately on emulated 82574L. |
| 5. Seal and settle | K, D, B. Corroborate, close sources, recheck idle, seal IRQ accounting without incident, confirm and corroborate again. Revalidate DMA completion. Require the exact internal RX loan set, no outside borrower, unresolved TX or duplicate return. An offered empty descriptor counts as no delivery. | Q even with matching low indices if wrap count or independent ledger differs. The eight-bit FIFO distance is a profile implementation limit. Reject overflow without truncation. |
| 6. Return | K, D. Revalidate acknowledgements after settlement, return local ownership per family, reconfirm seal and completion, check custody once more. Only then may the broker return the entire allocation. Require another incarnation for admission. | B also tests failure after local return. Q remains terminal on failure at the last boundary. Physical return is unqualified on both controllers. |

## Dynabook Tecra A50-J · 8086:15fc rev. 20 · TGP

| Phase 2 | Observation, order and acknowledgement | Applicability and refusal |
|---|---|---|
| TX/RX | D, L. Match final TDT (3818), heads and credits to requested DD writebacks. RDT (2818) denotes the last offered RX. Verify DD, EOP, length, status and buffer attribution. Count unused loans separately. | Formats in RAM. Q on an unfrozen producer, incomplete return, unsettled error or possible delayed write. Local TX DD cannot prove remote delivery. |
| Mask and engines | K, D. IMC 00D8 then IMS 00D0 zero. Clear EN in RCTL 0100 then TCTL 0400. Read back masks and engines. Distinguish TXDW, RXT0 and link change. ICR 00C0 may acknowledge causes. | B checks order and refusals. The future producer must exclude delayed, restarted or pending deliveries before phase 3. No MSI count inferred by analogy. |
| MAC/PHY and PCH idle | K, D, L, F. STATUS 0008 bit 19 clear, FFLT_DBG 5F04 bit 12 set, completed error-free MDIC, stable identity and observation. Separately require valid PCI E4 status with flush request bit 8 clear. | Necessary profile indicators. Q if flush required or unknown. External procedures can engage engines. No recovery descriptor, reset or NVM write is authorized. Establish exact PCH semantics and final writes before return. |
| Exclusion and return | K, D, L. Retain EXTCNF_CTRL 0F00 SWFLAG bit 5, watch FWSM 5B54 and MANC 5820. Only at phase 6 restore the original word under custody and check double reads. | Q on loss, suspected management or change. SWFLAG arbitrates local access. Exclude SMM, ME, other writers and BAR aliases, establish PI/GCD ownership and NVMe protection. |

The [UEFI associations](../v025-garde-efi/README.en.md) guide targeted B117 withdrawal while preserving H72/NVMe and H406. These identifiers belong to the capture. Inactive LGMR excluded only that overlap at observation time. All 40 refusals remain.

## MSI GE62 6QC · 1969:e0a1 rev. 10 · ALX

| Phase 2 | Observation, order and acknowledgement | Applicability and refusal |
|---|---|---|
| TX/RX | D, L, F. TPD0 15F2 and RFD 15E0 producers point to the next free index. Match TX consumer 15F6 to wraps and credits. For each RRD check validity, index, RFD count, length including FCS, errors and loan. | Formats in RAM. Q on foreign return, overflow, inconsistent progress or possible outstanding writes. Intel DD cannot substitute for the ALX consumer. |
| Mask and engines | K, D, L, F. IMR 1604 zero, disable RXQ0 15A0 bit 31 then TXQ0 1590 bit 5 then MAC_CTRL 1480 bits 1 and 0. Read back. MAC_STS 1410 bits 0 through 3 all clear. MDIO idle without active command, stable PHY. | B rejects each busy flag and loss of custody. Confirm timing and final writes on the revision. Q on doubt even after apparent idle. |
| Causes and missing notification | D, L, F. Account for TX, RX and link via ISR 1600 on the authorized path. Handle acknowledgement effects and the retransmission timer. Keep INTx masked. If MSI is missing, bounded queue inspection can distinguish local progress. | Q for uncertain event, loan or drainage. No timeout credit. The FreeBSD AR816x quirk motivates the test. Applicability to this E2400 remains unknown. Q35 PBA does not qualify its MSI-X. |
| Exclusion and return | K, D. No SWFLAG. Require platform exclusion throughout. At phase 6 confirm the expected PCI word with INTx still masked. | Q without ownership, on pending IRQ or if a direct path bypasses the domain. Never unmask to simulate transfer. |

Preserve B72/H219, H23 and SATA during targeted B51 withdrawal. Establish bidirectional decoder, alias and P2P separation including GM107 non-interference. All 30 refusals and the veto remain. An MSI-X table outside the first page grants no mapping authority.

The historical `Prise::prendre` model can simulate clearing the INTx mask. That path fails the ALX contract. Require the condition in `prise.rs::confirmer_fin_masquee` and separate drain evidence.
