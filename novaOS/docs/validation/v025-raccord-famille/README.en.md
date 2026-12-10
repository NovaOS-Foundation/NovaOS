# Ethernet v0.25.0 · Programming rings under a lease

10 December 2026 · [Français](README.md) · [Recipe](reproduire.md) · [Results](resultats.json)

**Closure progress.** Both families now submit their ring setup from the actual driver port to the broker as a single batch before arming in the RAM path. This tests that code and its refusals. No Live access was added. A8 remains closed and v0.25.0 remains open.

| Dépôt / Repository | Révision / Revision |
|---|---|
| NovaOS base | `fb8bad276c91077371eb95243d60472b31955efa` |
| NovaOS import PHY | `6134e31c675f7dfc8c393331bbb31b950d114885` |
| NovaOS mesure / measured | `0c80b211615222116a5166f19c37e13131211db0` |
| NovaKernel | `22104022e1666f8262b17a5d2ddda0817c0caaf4` → `c05bd53625aeaa4c105df13bcbb33488677d3a75` |
| NovaDrivers | `1f06b218a384a04feb01ea3ddfb92acab393b17d` → `e4f86417a1c883184ce6ae2ea537f3563861a077` |
| NovaNet | `2ec802c3eac30bafda509eaa32a383b2714567de` |

The commit containing this directory adds the recipe and evidence after measurement. Two successor locks changed explicitly, one file replacement each. Seven locks are unchanged. Read source paths in the verified assembly.

## From proposal to decision

Previously, `tests/ethernet_pci/partage.rs` applied ten proposals directly to the model one at a time and checked final bases. The driver already supplied `Port::soumettre_anneaux`. The retirement path did not use this batch operation or its refusal to fall back after failure.

* In NovaOS, `Gestion::preparer_modele` and `Actif::proposer` connect the port to the lease used for exchange and retirement. The fixture checks identities, geometry, translation directions and initial pages. The call runs synchronously in the host process. No new interprocess IPC exchange is claimed.
* In NovaKernel, `kernel/src/hardware/physical_dma/port_oem.rs`, `Retenue::activite` requires exactly one successful proposal for the expected target. `prescription` derives words from translations observed on the privileged side. Distinct nonzero aligned 4 KiB pages, checked addition and a common upper part for this ALX RAM profile are required. Tests include addresses above 4 GiB. The broker checks the entire plan, width, order, values and aperture before the first store. `programmer` checks guard, domain, progress and bases at operation boundaries. A final check precedes the existing opening path. The fixture models the authority and observations. Separate calculations provide no evidence of hardware independence.
* In NovaDrivers, `tests/ethernet_pci/modele.rs` exposes readbacks and captures nine ALX parameters on the pulse. TGP requires ten stores, ten immediate reads and ten final reads. ALX checks nine parameters twice before the 0x1534 command and compares the latched image. An applicable silicon observation is still required. Echoing a command cannot establish physical acknowledgement.
* One queue per direction, 256 entries and ten words are laboratory profile limits. Other layouts need their own prescription and qualification. No new global cap. Existing guard, MAC/PHY conditions, TGP SWFLAG, ALX MSI and masked INTx, four retirement observations and refusal on outstanding debt remain required.

## Measurements and counterexamples

On **each** Darwin host architecture (native ARM64 and x86_64 under Rosetta), 54 tests pass including the two new tests. The two private inventory tests run separately. The counts below include subcases and rereads and are not additive.

| Path per ISA | Observation |
|---|---|
| 17 TGP and 19 ALX at represented 384 MiB | One nominal exchange per family returns pages. The other 16 TGP and 18 ALX cases deny return and dependent readmission, retaining 258 or 259 pages. The neighbour witness is checked. |
| Before store | Guard lost before processing the proposal, unavailable bases, stale incarnation, width, order, neighbour address or wrong final word. Zero ring stores even when only the last word is wrong. |
| During setup | Guard lost after three stores, uncertain fourth store, missing second read, drift after readback and lost reply after programming. No arming. ALX also denies missing or foreign latched state. Stores count attempts, including the injected ineffective pulse. |
| After arming | Residual cause, foreign loan, late event at local return and **injected** driver loss at position 257. One TX and one RX remain outstanding in the latter case. |
| Independent reader | Compares order and values against fixture constants and checks rights and balances against decisions. Rejects 14 offline changes plus 21 and 13 in both historical readers. |
| [Short retirement](../v025-retrait-court/README.en.md) and [lot 7](../v025-net7/README.en.md) | 76 short observations and 103 historical balances match their readers, including reuse. Sparse memory represents 384 MiB and 4, 16, 32, 64 and 128 GiB. No allocator policy change or actual memory pressure measurement. |

The initial check incorrectly expected ten reads for ALX drift. Word 0x1580 is second in the final pass. Refusal on read eleven is correct. The reader checks its position. Initial reader development also corrected the expected order, nominal first. Original traces were preserved.

## Build and scope

The standalone `courtier_invite.rs` root lacked the `phy` module used by `registres::implantation`. E0432 was reproduced at NovaOS lock introduction `b2f30dcf5c37de29fca37745488861fda865c1ee` (NovaDrivers `627789da558e092657d367536920fa60aaa39afc`) and at baseline. Its NovaOS parent `4e57431d890a75e91b6e2ca2d736c05ecbdc739e` builds. A separate fix declares the existing module. The [build regression](construire_invite.py) requires a linked standalone binary and both negative cases.

[Assemblies](identite.json) and [products](produits.json) separate the fix from the integration. Loadable segments and stripped products match the corrected control for x86, Arm, Q35, both passive profiles and the standalone broker. Full x86 kernel ELFs differ. The standalone broker and Arm kernel also match in full. Automatic rust-objcopy stripping warned about missing libLLVM on its search path. Explicit llvm-objcopy and comparisons succeeded. These products were built without booting them.

Only the host fixture implements `ActiviteModele`. Arm excludes this kernel module. Declaring PHY repairs the old standalone build without changing its processing. No guest consumes the new integration. No boots, menu, firmware or VM replay at any size. NET4 Ring 3/EL0, 82574L and NVMe/AHCI observations remain historical at `25ef9789b68511590ff9863b8725bb6800ef87e9`. Their functional paths are unchanged. No new physical network, performance or storage measurements. Death between TX consumption and DD and hardware completion after sealing remain unexercised. MSI 3/4 remains unexplained.

8,743 common entries match across all three assemblies. All nine locks and both chain suites pass. Git missing-object messages come from two negative tests on isolated copies. Registry checks cover 900 paths, 9 ABI and 5 registry tests, 257 functions, 17 domains, 48 selectors and 12 FR/EN sheet pairs. Route replay matches 40 TGP and 30 ALX refusals exactly. The separate NV25 fixture imports the changed model and reproduces 18 exchanges and 4 refusals with 22 distinct challenges in total. Both bare-target libraries are compile-only there. This witness does not use the new broker path.

## Closure boundary

[Platform prerequisites](../v025-retrait-court/plateformes.en.md) remain open. Dynabook requires protection from the first pages, PI/GCD authority and BAR exclusivity, persistent agent control, NVMe continuity and MAC/PHY idle and SWFLAG evidence. MSI requires origin and handoff, bidirectional DMI/PEG paths, GM107 separation, SATA preservation and MSI delivery and draining with INTx masked. All 70 refusals and the veto remain. Both need an admissible source of guard and observations, privileged integration with admitted resources and separately authorised qualification of takeover, exchange, protocols and retirement. Rights, menus and official roadmap are unchanged.
