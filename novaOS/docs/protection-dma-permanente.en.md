# Permanent DMA protection (x86_64 PC)

Status: development branch, tested under QEMU only. No test on a PC.

A card (network, USB, disk, hot-plugged card) can read and write memory without
going through the processor. NovaOS forbids this by default at every boot and
opens to a card only the pages its driver needs.

## Sequence

1. **Loader**, right after leaving the firmware: bridges, then cards, lose
   direct memory access, and the VT-d units forbid all RAM.
   [DMA guard](../boot/garde-dma/README.md)
2. **Kernel**, before the scheduler and the other processors: the DMAR table is
   read, cards are cut off, then an empty NovaOS root is set on every unit.
   Interrupts sent by cards are refused too.
3. **Driver**: it takes the domain of its own card only, maps its pages with
   read access, write access or both, then opens access. Before trusting an
   answer, it checks that VT-d refused nothing to the card.
4. **Closing**: card cut off, domain removed, end of accesses confirmed. Only
   then do the pages return to the kernel. Without confirmation, they stay
   blocked until reboot.

The integrated display keeps only the range the firmware reserves for it.

## If VT-d is missing or unusable

NovaOS boots, but every PCI card found stays cut off: no disk, no USB stick.
The log says so (`GARDE DMA absente`). Leaving a card free would expose all
memory. In that case, a card that refuses to be cut off stops the boot; with
VT-d, it is simply blocked. The host and ISA bridges of Intel chips keep their
hard-wired bit and are ignored.

## Limits

- A short window remains between leaving the firmware and the cut-off.
- A card can still talk directly to another one under the same bridge.
- NVMe and SATA have no ordinary driver: those disks stay blocked.
- Only one card interrupt is routed at a time.
- A USB controller limited to 32 bits is refused.
- A DMAR table that designates a card through its bridge leaves it blocked.
- Without VT-d, the integrated display is cut off too. The effect on the
  picture is unknown on a real PC.

ARM (QEMU `virt`) keeps its existing virtio-iommu protection.
