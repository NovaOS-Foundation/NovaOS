# Permanent DMA protection (x86_64 PC)

Status: version 0.25.3, tested under QEMU and on two PCs. On 24 December 2026,
two trials of the diagnostic stick froze during set-up. The third, after a fix,
succeeded: four VT-d units active, log written to the USB stick and read back.
The same day, the ordinary kernel booted to its prompt on that PC, and the
diagnostic stick succeeded on a second PC (two VT-d units). On 25 December, the
0.25.3 kernel booted again on the first PC with no refused access. The ordinary
kernel has not been tried on the second one. Accesses by a hostile or hot-plugged
card were only exercised under QEMU.

A card (network, USB, disk, hot-plugged card) can read and write memory without
going through the processor. NovaOS forbids this by default at every boot and
opens to a card only the pages its driver needs.

## Sequence

1. **Loader**, right after leaving the firmware: bridges, then cards, lose
   direct memory access, and the VT-d units forbid all RAM.
   [DMA guard](../boot/garde-dma/README.md)
2. **Kernel**, before the scheduler and the other processors: the DMAR table is
   read, cards are cut off, then an empty NovaOS root is set on every unit.
   Interrupts sent by cards are refused too. Just before that, the kernel masks
   every IOAPIC entry (see below).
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
memory. In that case, a card or bridge that refuses to be cut off stops the boot;
with VT-d, they are simply blocked.

## Bridges and Thunderbolt ports

During set-up, the kernel reads bus 0 only. It cuts off every bridge there, which
stops everything behind it, even a card plugged in later. A card behind a bridge
is read and cut off itself only if a driver asks for it, once VT-d is in place:
only the bridges on its path are then reopened. Without VT-d, only buses that no
bridge announces are read as well.

Bridges reopened for a card stay open afterwards. Their other cards are still
refused by VT-d. The diagnostic stick's survey also stops at bus 0: cards behind
a bridge are listed from firmware data only.

With VT-d, each unit receives an empty root for all 256 buses. A card hot-plugged
behind a Thunderbolt port is therefore refused, even if its bridge ignores the
cut-off. If the DMAR table has no "all other functions" unit, it must name every
card and bridge on bus 0. In that case only, buses that no bridge announces are
read as well. A card with no unit makes the table refused. The log names the
ports each unit covers.

## Host bridge and LPC/eSPI bridge

NovaOS never writes the PCI command of the host bridge (class 0600) or of the
LPC/eSPI bridge (class 0601) on bus 0. The latter links the PC to its embedded
controller. Neither gets a grant: VT-d refuses their accesses, like those of any
card, because they fall under the unit that covers the other PCI functions. The
loader also exempts these classes on another bus.

On 24 December 2026, a trial on the Dynabook froze while the protection was
being set up. A second trial the same day located the freeze elsewhere: the first
read of bus 01, behind a Thunderbolt port, almost immediately after leaving the
firmware. The hardware cause is not proven. Without that read, the third trial
did not freeze.

The diagnostic stick displays each set-up step before running it. After a
freeze, the "--" line, if it holds text, gives the read in progress. Otherwise it
is the line with the highest number. After a halt, the cause follows that line.

## Clock and keyboard of the ordinary kernel

On the Dynabook, the legacy PC clock (PIT, wired to the PIC) delivers no
interrupt. The ordinary kernel waited for it and could not have booted there. It
now uses each processor's own clock (LAPIC), measured at boot with at most five
attempts. The keyboard is also polled at every tick. On 24 December 2026 this
kernel booted on the Dynabook and its keyboard answered.

The `etapes-ecran` option shows the ordinary boot steps and a summary. It is for
trials on a PC: it can reveal kernel addresses and must not be shipped.

## IOAPIC entries

The IOAPIC turns the PC's interrupt lines into messages. NovaOS does not use it.
Firmware can still leave an entry open: on an MSI GE62, VT-d refused more than a
hundred messages from this chip during boot. Their likely origin is the legacy
clock, through the PIC, on entry 0.

Before set-up, the kernel reads the MADT table, records every entry of every
IOAPIC, masks it and reads it back. It changes the mask bit only. VT-d still
refuses the legacy format, so an entry that stayed open would reach no processor
that way. A failure is therefore reported (`GARDE DMA IOAPIC`) without stopping
the PC. Only addresses `fec00000` to `fecfffff` are accepted, up to 32 chips.
Without VT-d, this masking does not take place.

For each IOAPIC, the diagnostic stick shows how many entries were open before,
after and at display time, then the details of the first twelve. On 24
December 2026 this masking closed the only open entry on the MSI GE62, and VT-d
refused nothing there afterwards. Masking failures were only seen under QEMU.

## Limits

- A short window remains between leaving the firmware and the cut-off.
- A card can still talk directly to another one under the same bridge.
- A hostile card that floods the refusal log can cause the USB stick write to be
  refused. It gains no access from it.
- NVMe and SATA have no ordinary driver: those disks stay blocked.
- Two cards never share an interrupt route. Beyond 255 routes on one VT-d unit,
  one more card is refused.
- A USB controller limited to 32 bits is refused.
- A VT-d unit that cannot confirm the end of accesses is refused, with the same
  effect as no VT-d.
- A display with no memory range reserved by the firmware stays closed
  (`ecrans=0`).
- A USB stick that refuses to flush its cache is accepted, but the screen says
  that durability is not proven.
- The stick is recognised by its port, size and partitions, not by the unique
  identifier of its partition.
- The loader still reads and cuts off, one by one, the cards already present
  behind bridges, right after leaving the firmware. Booting with a Thunderbolt
  device plugged in has not been tried on a real PC.
- A card under a root bus other than bus 0 is refused.
- Without VT-d, or without an "all other functions" unit, a bridge that announces too many buses can hide another root bus
  from the kernel. Its cards are then cut off by the loader only.
- A DMAR table that designates a card through its bridge leaves it blocked.
- Without VT-d, nothing bounds the host bridge or the LPC/eSPI bridge, which are
  left as they are.
- Without VT-d, the integrated display is cut off too. The effect on the
  picture is unknown on a real PC.

ARM (QEMU `virt`) keeps its existing virtio-iommu protection.
