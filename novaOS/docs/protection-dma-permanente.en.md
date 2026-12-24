# Permanent DMA protection (x86_64 PC)

Status: development branch, tested under QEMU. One trial on a PC, on 24 December
2026, failed: freeze during set-up.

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
   read access, write access or both. The USB driver maps everything before
   opening access; the disk maps and unmaps its pages with the domain open, one
   request at a time. Before trusting an answer, the driver checks that VT-d
   refused nothing to the card. Each refusal stays attributed to the right card.
4. **Closing**: the domain is removed even if the card keeps the bus, no longer
   answers or is gone. Pages return to the kernel only once the card is cut off
   and the end of accesses is confirmed. Otherwise they stay blocked, and the
   card closed, until reboot. One exception: if a disk request is late, the disk
   keeps access to its own reserved pages until recovery.

Concerned: the ordinary profile and the `--journal-usb` diagnostic stick. The
I219 test profiles keep their own protection.

The integrated display keeps only the range the firmware reserves for it.

## If VT-d is missing or unusable

NovaOS boots, but every PCI card found stays cut off: no disk, no USB stick.
Bridges are cut off as well.
The log says so (`GARDE DMA absente`). Leaving a card free would expose all
memory. In that case, a card that refuses to be cut off stops the boot; with
VT-d, it is simply blocked.

## Host bridge and LPC/eSPI bridge

NovaOS never writes the PCI command of the host bridge (class 0600) or of the
LPC/eSPI bridge (class 0601) on bus 0. The latter links the PC to its embedded
controller. Neither gets a grant: VT-d refuses their accesses, like those of any
card, because they fall under the unit that covers the other PCI functions. The
kernel does not exempt the same class announced on another bus.

On 24 December 2026, a trial on the Dynabook froze while the protection was
being set up. That write was due at that point, and no version tried
earlier on this PC made it. The link with the freeze is not proven.

The diagnostic stick displays each set-up step before running it. After a
freeze, the "--" line, if it holds text, gives the read in progress. Otherwise it
is the line with the highest number. After a halt, the cause follows that line.

## Limits

- A short window remains between leaving the firmware and the cut-off.
- A card can still talk directly to another one under the same bridge.
- A hostile card that floods the refusal log can cause the USB stick write to be
  refused. It gains no access from it.
- NVMe and SATA have no ordinary driver: those disks stay blocked.
- Only one card interrupt is routed at a time.
- A USB controller limited to 32 bits is refused.
- A VT-d unit that cannot confirm the end of accesses is refused, with the same
  effect as no VT-d.
- A display with no memory range reserved by the firmware stays closed
  (`ecrans=0`).
- A USB stick that refuses to flush its cache is accepted, but the screen says
  that durability is not proven.
- The stick is recognised by its port, size and partitions, not by the unique
  identifier of its partition.
- A DMAR table that designates a card through its bridge leaves it blocked.
- Without VT-d, nothing bounds the host bridge or the LPC/eSPI bridge, which are
  left as they are.
- Without VT-d, the integrated display is cut off too. The effect on the
  picture is unknown on a real PC.

ARM (QEMU `virt`) keeps its existing virtio-iommu protection.
