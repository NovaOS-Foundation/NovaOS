# NovaOS v0.25 — Closure record

[Français](cloture-v0.25.0.md) · [Changelog](../../CHANGELOG.md) · [Trials of 0.25.3](essais-v0.25.3.en.md) · [DMA protection](protection-dma-permanente.en.md)

**Théo's decision, 25 December 2026.** v0.25 closes on networking exercised under QEMU, with no new trial on a PC. For the closure only, this replaces the decision of 4 December 2026, which made it depend on native PCIe Ethernet. Ethernet on a real PC is still required before the pre-stable.

The banner and manifests keep number 0.25.3: the x86_64 kernel and programs are those of 0.25.3, byte for byte. Publication and the tag each need Théo's approval.

## References

| Repository | Commit | Change since 0.25.3 |
|---|---|---|
| NovaKernel | `459faffb439b6102a27668637a337c023e1f6eb0` | ARM program protections, build checks |
| NovaDrivers | `cc635bc378eafa766ddf6071678c545af26a0baf` | demonstration driver |
| NovaSDK | `ca8613f0bf78a061f9947aa7c456cb26cc867c2b` | service start-up code and a test program |
| NovaNet | `bf3f5920e43b8e17a1a4924e844ef6739a362742` | none |
| NovaOS | `0c5d3f911ead32b1945357ddc4947b7b9005b577` | locks, assembly, ARM loader, test benches |

The NovaOS commit listed is the one holding the tested sources. This record comes after it and changes documentation only. The other components are unchanged; `components/*.lock.json` gives their commits.

## Trials of 25 December 2026, under QEMU

| Trial | Processor | Result |
|---|---|---|
| ARM networking: frame, IPv4/ICMP, IPv6/ICMPv6, UDP, TCP over IPv4 and IPv6, `netctl` and routes, DHCP/DHCPv6/DNS | `max` or cortex-a76 depending on the recipe | 10 recipes out of 10 |
| x86_64 Q35 networking, same recipes | `max` | 10 recipes out of 10 |
| Emulated 82574L Ethernet card, failures and withdrawals included | `max` | 12 expected verdicts out of 12 |
| Boots of the ARM image | `max` | 14 out of 14 |
| Boots of the ARM image | cortex-a76 | 6 out of 6 |
| Complete ARM boot suite, storage, shell, instances, IPC | `max` | passed |
| Complete ARM boot suite, shell, IPC, storage | cortex-a76 | passed |
| x86_64 boot, storage, shell, instances, IPC | `max` | passed |
| `make net-host` | ARM host | 82 tests passed |
| `make net-profile` | profiles `arm`, `q35`, `pci` | 3 builds out of 3 |

The Q35 and 82574L network benches ran just before the ARM loader change. That change touches no x86_64 file.

## Defects found and fixed

- **ARM programs stopped on a recent processor.** The kernel requires BTI landing pads, which no shipped program had. `nsh` and NovaFS were stopped at their first indirect jump. Every ARM program now has them. The build refuses a program without them, and `proc-test` checks that a jump to an unmarked target is still stopped.
- **Incomplete memory at ARM boot.** The Limine loader could miss the end of RAM. On `-cpu max`, about one boot in two was refused. The shipped ARM loader is [rebuilt with a fix](../boot/limine-arm/README.md) (French).
- **Laboratory C and C++ applications.** They no longer built on x86_64 since 0.25.2, for lack of `-fPIE`. The build now checks it.
- **`net-host` and `net-profile` recipes.** They use the kernel's dated compiler.
- **Boot bench.** The expected hardware randomness depends on the emulated processor. A processor outside its table must be declared.

## Already validated on a PC

These trials took place from 23 to 25 December 2026 and were validated by Théo:

- permanent DMA protection and log on a USB stick, on the Dynabook and the MSI GE62;
- ordinary 0.25.3 kernel, eight processors and keyboard, on the Dynabook;
- laboratory kernels for the Dynabook's I219 network card, one or two frames per trial: one frame sent, one frame received, one forbidden read and one forbidden write blocked by VT-d.

## Limits

- **Network off on a PC.** The ordinary kernel has no network driver for a real PC. The card stays blocked there.
- **DMA protection and networking.** The laboratory network kernels have their own protection. They do not exercise the ordinary kernel's permanent DMA protection.
- **ARM** has never been tried on a physical machine.
- **`net-host` for x86_64** was not run: it needs an x86_64 host or Rosetta.
- **SDK 0.2.1 on ARM.** An ARM application made with this SDK has no BTI landing pads. The image build refuses it. An SDK 0.2.2 is ready, outside this closure. x86_64 is not affected.
- **x86_64 Limine loader.** It holds the same code as the fixed ARM loader. No hang was seen with it. It is left unchanged here to keep the tested image; to be handled with the next trial on a PC.
- **Shared PAC key.** On ARM, the kernel and programs sign their return addresses with the same key.
- **Thread test profile.** It refuses `-cpu max`, because of a register (FPMR) outside its profile.
- **Flat image.** For an ARM program without the ELF format, only the entry landing pad is checked.
- The limits of the [DMA protection](protection-dma-permanente.en.md#limits) still apply.

## Deferred to v0.27

- Trial no. 11 of the I219 card: repeated exchanges with interrupts. There has never been continuous traffic on a PC.
- Direct access between cards, without going through VT-d: no evidence from Intel or Linux for this card.
- Leaving the firmware: at most 73 ms without proven protection.
- SSD integrity: NovaOS does not write to it, but no before-and-after comparison was made.

The release order is in the [pre-stable milestone](reconciliation-v0300/jalon-prestable.en.md#release-order). v0.24.0 was still open at that date: see its [closure file](cloture-v0.24.0.en.md).
