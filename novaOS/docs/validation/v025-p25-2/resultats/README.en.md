# P25-2 · Physical observations, 10 December 2026

[Français](README.md) · [Original diagnostic](../README.en.md) · [Proposed follow-up](../../v025-p25-2b/README.en.md)

The operator reports normal operation and automatic shutdown on both machines. No incident reported. Exact timing, effective BIOS, boot menu, Secure Boot during and after, cable, file checks, medium readback and subsequent OS return were not separately documented. Do not inherit P25-1 settings. For future sessions record “no incident reported” by default and distinguish explicitly confirmed checks.

Reference d4eada055dd1649e8fa0d9d58a88bec0b34d066f and [expected file](../identite.json). All 19 original HEIC files and hashes remain private. Photos 5744–5752 give [MSI](M.txt) pages 1–9 and 5753–5762 give [Dynabook](D.txt) pages 1–10. Visual transcription included expansion of repeated rows and GUIDs. Two ambiguous glyphs were resolved against the photos and the full digest, in 87C8BAD7 and at the end of 51DD8B21…C748. Run `python3 -B relire.py` here to check 20 reconstructed FV paths, page order, both SHA-256 values over ASCII rows joined with LF without trailing LF, rejection of the partial record by the original reader and ten negative cases. A display hash authenticates neither firmware nor media. Handle numbers are local to one boot.

## MSI GE62 6QC

All 133 displayed rows are available from the selection over 335 handles and 584 open records. E2400 H32 has B51=D51=I51, version A, declared FV file B1D4863C-71FC-4BB9-9D9A-A5DE27F8F6B7. All three callback addresses lie within the reported image. Its sole direct PCI child H6 offers NII 3.1 and Device Path. B51 also manages the H32 path. Re-resolve these candidates on each boot.

* Other opens remain relevant. The four PCI records on H32 total 15 opens, including A51 driver and child once each, A234 GET once and A335 BY_HANDLE twelve times. B234 maps to I227, FV file 634E8DB5-C432-43BE-A653-9CA2922CC458. I335 reports D6A2CB7F-6A18-4E2F-B43B-9920A733700A without a full path. A50 tests paths on H6 and H32. Matching the P25-1 count cannot establish continuity.
* Storage or boot overlap remains under review. H219, B72 and I73 cover 15 siblings and boot H23. Exclude bus-wide disconnect. All 13 selected storage markers (H7–17, H23, H24) have A51 TEST_PROTOCOL on PATH, including N3 on H23. Testing presence establishes no storage control. External uses by secondary agents may lie outside the projection.
* Study only NIC management and its subtree, including residual consumers and neighbor effects of Stop. No repeat of this survey is needed. Binary provenance, drainage, DMA/IRQ continuity, bidirectional ACS/P2P isolation and GM107 non-interference remain unproved. Keep the veto.

## Dynabook Tecra A50-J

Partial only. Among 578 handles and 1,282 open records, I219-V13 H82 has B117=D117=I117, version 2900, declared FV file 493618A1-35EE-47FC-BC7A-76F150BE202A. Direct child H61 offers NII 3.1, SNP and network services. There are 80 offers across 45 visible descendants. A137 has driver-exclusive SNP on H19 (30 hex), which establishes no BAR ownership. H16 is reached from both H17 and H30. Ordering requires the rest of the graph.

H406, A172 and I175 cover 20 siblings, seven storage markers and boot H72. The bus file identifier 3C1DE39F-D207-408A-AACC-731CFB7F1DD7 also appears on MSI. Sizes and versions differ. The binaries cannot be identified as equal.

The display limit dates to 262095124520e58550fc21078a3a8f815f236ac8. After collection and comparison, more than 160 lines trigger retention of 159 followed by STOP, then hashing. Neither inventory cap (4,096 and 16,384) triggered that message. The first 32 lines, 80 offers and two root summaries left 45 auxiliary rows through H34 A141. The number discarded is unknown.

Only Dynabook needs another selection to see remaining NIC opens, downstream links, agent images including A137 and storage/boot overlaps. Resolve identities again within one observation. Initial and continuous protection, fixed decoders and BAR ownership, persistent agents and actual drainage remain separate obligations.

[UEFI protocols](https://uefi.org/specs/UEFI/2.11/07_Services_Boot_Services.html) · [Driver Binding and Stop](https://uefi.org/specs/UEFI/2.11/11_Protocols_UEFI_Driver_Model.html) · [EDK II GUIDs](https://github.com/tianocore/edk2/blob/edk2-stable202502/MdePkg/MdePkg.dec). No disconnect authorized. A8 closed. v0.25.0 open.
