# Dynabook TECRA A50-J · EFI launch and return · Stage 4

[Français](README.md) · [Replay](reproduire.md) · [Independent reader](relire.py) · [Stage 3 Boot state](../v025-etat-boot/README.en.md)

**The actual diagnostic rejected Q35 and returned. Keep the laboratory medium off physical machines.** Firmware may relaunch the application. The full report may also scroll off a short console. Neither the Dynabook nor the MSI underwent physical takeover testing. This campaign authorized no PC or USB test.

## Execution on 13 December 2026

The [x86_64 caller](../../../boot/dynabook-remise/appel.c) requires explicit laboratory selection at compile time. The [builder](../../../boot/dynabook-remise/construire_appel.py) verifies the exact stage 3 PE digest. It embeds the PE once at offset 2,064. The loaded image occupies 45,056 bytes. The caller checks memory corruption with CRC32, loads the buffer, checks the parent, system, size and vacant options, then calls `StartImage` once per invocation with the 38-byte terminated UTF-16 string `dynabook-remise-v1`. Neither the checksum nor the build digest establishes firmware trust.

| Product | SHA-256 |
|---|---|
| Unchanged diagnostic PE | `a09faa2978c1712d38d07c4525c9cd57ecdfcd8d7130efaf176704b03d111467` |
| BOOTX64.EFI caller | `dcae82488212b6c1a2b2ec24fcd13edb9cea18ea8832071aea8ce1ec970e1d87` |
| Temporary CD, removed | `85cac9b2de35205580009cdd27ae12b3b9bf3aa751f141dae23912c7ef1ae34d` |

The [runner](../../../boot/dynabook-remise/laboratoire_appel.py) performed one x86_64 Q35 TCG boot on QEMU 11.1.4 with 384 MiB and one CPU. Only the read-only El Torito CD was attached. No host disk, NIC or spoofed identity. Other memory sizes were omitted because this change did not alter memory geometry. No further NVMe observations.

| Stage | Verified fact | Scope |
|---|---|---|
| First entry | Exact selection, product and BIOS mismatch, PCI skipped, trust assumption unused | The diagnostic rejected the target before PCI inspection. This says nothing about autonomous firmware PCI operations |
| Caller resumes | `EFI_ABORTED`, one 15 s `Stall` request, then the end message | Readable 1,280 × 800 display. 26 identical frames from 1.893 to 15.900 s. Samples span 14.007 s with no continuous measurement |
| Firmware resumes | BdsDxe reports Boot0001 DVD-ROM aborted, then the caller banner reappears | Two invocations in one boot. Neither application loops or chainloads. The precise fallback policy depends on firmware |
| Second entry | Same refusal and return to the caller. Six more samples during the delay | QMP stopped the VM at 19.868 s during this second delay. No evidence of a second return to firmware |

Neither application calls EBS, disables the watchdog, writes persistent state, boots an OS or activates a driver. No new VT-d read. QMP records 251,904 bytes read from the CD and zero writes. Under the exclusive lock the runner created, verified and removed a single copy of the inactive 5M store. PK, KEK, db, dbx and Secure Boot settings matched before and after the boot. Normal firmware variable updates and the permitted initializations `certdb=04000000` and `VendorKeysNv=01` are separate from application behavior. The originals matched and the lock was released.

## Potential source of VT-d fields during Boot

The [PE](../../../boot/dynabook-remise/prequalification.c) calls `relever_plan` after target validation. In [construire](../../../boot/dynabook-remise/inventaire.h), lines 113–157, the session ties the rechecked map, units and scope to the image. A service would connect after `pages_boot` and before `nova_preparer`. The PE tested here still supplies a null source. The [inert reader](../../../boot/dynabook-remise/lecteur_boot.c) from stage 3 remains excluded. No usable supplier was identified in the available inputs and records. Whether the PC exposes a private service remains unknown.

| Evidence | Limit |
|---|---|
| picoEFI 10.8.5 headers, `efi/efipciio.h` lines 58–84 and [A8 inventory](../../../boot/preparation-a8/inventaire.h) lines 35–47 | PCI I/O identifies configuration space or an indexed BAR. I219 provides no VT-d BAR. Root Bridge I/O offers address transport without permission or a validity period for these reads |
| `efi/efiprot.h` lines 1431–1458, [GCD](../../../boot/preparation-a8/ressources_mmio.h) lines 639–660 and 692–706, [PI assignment](../v025-attribution-pi/materiel.md) | Memory attributes and resource descriptors cannot bind the decoder to its owner. The earlier 128 KiB MCHBAR window and allocation image did not identify a child owner |
| [Protocol usage](../v025-transfert-uefi/sources.md), [platform](../v025-plateforme-ethernet/README.md) | An open reports usage. EDK II DMA Map, Unmap and SetAttribute do not return these register values. Neither a service visible to this PE nor a handoff contract has been established on BIOS 2.90 |
| [R05](../v025-r05-msi/README.md), [historical neighbors](../v025-relais-dynabook/README.md), [review](../v025-faisabilite-reprise/relecture.txt) | Four units were observed after handoff. Historical RTPS alone establishes neither translation nor interrupt remapping in force. No reuse of addresses, BME or state across sessions |

**Next decision.** Identify the DXE remapping owner and the service contract actually published on this BIOS. Request a bounded report for each validated unit during the same session through the [inert contract](../../../boot/dynabook-remise/service_boot.h). Require independent decoder assignment, owner identity and generation, aligned non-destructive uncached access, remembered revocation and only VER, CAP, ECAP, GSTS, PMEN and advertised PMR bounds. The owner performs the read. The diagnostic receives no table pointers and cannot choose arbitrary addresses. A documented contract is needed before integration. Adding a live call and testing it would require separate approvals. A snapshot would still leave DMA and IRQ continuity, NVMe preservation, exclusive resource rights and D2 through D5 open.

## Decision for a possible first passive test

An authorized run could identify the first actual refusal on the TECRA. If earlier checks succeed, it could establish target identity, path and unit resolution, observable BME bits, neighboring storage class and EFI page compatibility. Reporting stops at the first failure. The firmware period is assumed. The diagnostic cannot establish uninterrupted protection from the first effective takeover or first EBS attempt, whichever comes first. No takeover can be authorized from these findings.

Before proposing separate media, arrange explicit invocation by a parent in control of return, outside automatic boot search. Check loading policy, visible space and exit without relaunch. The archived matching host fixture occupies 23 lines plus five caller lines before the delay ends. On 80 × 25, condense or split the output within a bounded display time. The real PC console size is unknown. Leave the watchdog unchanged. Physical media preparation and any test, even passive, remain subject to separate approval.

## Verification and retention

- Candidate `9aa52bc9d3018c53724081ffd735de915e238d82` over `7a98e1c528482b85aedc69110759c7822f8b6ce5`. Both assemblies checked, all nine locks unchanged. Live, A8, e61efb0e and suppliers untouched.
- Darwin ARM64 and Rosetta x86_64 ran [21 cases](../../../boot/dynabook-remise/essai_appel.c) per ISA with optimization and UBSan builds. Selection checks and last-byte corruption rejection passed. The independent reader rejected eight altered records on each ISA.
- The first intermediate COFF mismatch was retained. The timestamp alone explains the different hash. Only bytes 4–7 were reconstructed in memory for comparison. No file was changed and the exact PE hash remains mandatory. A first dependency check stopped due to the working directory and was repeated at the project root before removal.
- Private archive `OS-archives/v025-appel-dynabook-1312`, 34 records, 900 KiB including the manifest. Manifest SHA-256 `bb64fa49fdff06a3f7a1d02bd925beba7c708068b6f05cea76656a3abcf319f7`. See `serie.log`, `controle.json`, `vue-3.png`, `vue-4.png`, `comparaison-coff`, `retrait`. Hashes and replay verified. Measured temporary directory peak 1,733,388 KiB. Removed after dependency checks including images and assemblies. No external transmission.
