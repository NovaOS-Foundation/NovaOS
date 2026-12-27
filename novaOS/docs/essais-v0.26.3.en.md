# Version 0.26.3 trials

[Français](essais-v0.26.3.md) · [Changelog](../../CHANGELOG.md) · [0.26.2 trials](essais-v0.26.2.en.md)

As of 27 December 2026. QEMU does not replace a trial on a real machine.

## Tried on a PC

One image with the exact kernel of this version, without any trial option, started once on each PC.

| Part | Dynabook | MSI GE62 |
|---|---|---|
| Saving over an existing file with `vi` | passed | passed |
| Windows starts again afterwards | passed | passed |
| Log written to the key | written, not read back | not written |

Results given by Théo, by eye. The exact commands typed were not recorded. On a PC the NovaFS disk is in memory: power cuts were not tried there.

## Tried under QEMU

x86_64, disks with 512-byte and 4,096-byte sectors.

| Part | Result |
|---|---|
| Power cut at every disk write while `vi` saves: 565 writes with 512-byte sectors, 558 with 4,096 | every file whole, never older than the version reported as saved |
| Resuming after a cut: open, change and save again | passed |
| Full disk | old file intact, text kept in `vi` |
| A 4 MiB file saved 44 times, space returned each time | passed |
| File changed or right withdrawn during editing | refused, nothing written |
| `:w!` on another file: `NON`, then `OUI` | passed |
| `cp` onto an existing name | still refused |
| `nsh` session on the PC screen, every form of `:w`, `:x` and `:wq` | passed |
| Existing trials of `vi`, `nsh` and the commands | passed |

Each cut gives up to three disks: everything before it is written, only the last write arrived, or that write is cut between two sectors. `novaOS/tests/vi_remplacement.py` runs these trials again.

## Not tried

- `nsh` with a USB keyboard on a PC;
- a real power cut on a physical disk;
- a write cut in the middle of a sector: NovaFS then refuses to mount the volume, a [known limit](vi-v0.26.3.md#limites);
- ARM.
