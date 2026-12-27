# Version 0.26.6 trials

[Français](essais-v0.26.6.md) · [Changelog](../../CHANGELOG.md) · [Each user's files, in French](fichiers-v0.26.6.md) · [0.26.5 trials](essais-v0.26.5.en.md)

As of 27 December 2026.

## Tried on a PC

On 27 December 2026, the image of this version was tried on the Dynabook, over two boots. **The trial was conclusive.**

- Without an account, `/home` is not found.
- `lea` sees the names in `/home`, and is refused `theo`'s folder.
- `theo`, an administrator, is also refused `lea`'s folder.
- The file written by `theo` is found again at the second boot.
- The 211 × 57 screen and the coloured `PROMPT` show up.

On the same day, the same key was booted once on the MSI. **The trial was conclusive**: the accounts created on the Dynabook are there.

## Tried under QEMU

x86_64, full key image, screen read back sign by sign. Every boot uses the same copy of the key and ends like a pulled plug.

| Part | Result |
|---|---|
| Private folder created at the first session, file written with `vi` and found again after a power cut | passed |
| Another account: reading, listing, entering, copying, moving, creating, removing or changing rights in the first one's folder | refused |
| Group folder: shared reading and writing, owner kept when another member saves | passed |
| Private file moved into `/commun`: still private, even for an administrator | passed |
| Session without an account: no file and no name from the key | passed |
| Screen cleared at logout | passed |
| Key slowed down to 25 accesses per second | passed |
| Key removed during a session: error reported, then files found again once the key is plugged back | passed |
| Damaged volume: files closed, session in memory, volume left as it was | passed |
| Accounts, lock, log and passwords of 0.26.5 (`comptes_pc.py`) | passed |
| Full session on the 211 × 57 screen, `vi`, `PROMPT` and memory over five sessions (`session_pc.py`) | passed |
| Ordinary boot and reference screen (`demarrage.py --banniere`) | passed |
| `nsh` and its commands on the serial port (`cli.py --sector 512`, `nsh_scripts.py`) | passed |

`novaOS/tests/fichiers_pc.py` replays the first nine lines.

On the build computer: nine trials of the rights (`novaOS/boot/novalogs/volume`), including a power cut at each write and every byte of the catalogue damaged, and 17 trials of the USB key.

On an overloaded QEMU, the emulated keyboard sometimes loses a key typed ahead while `vi` closes. 0.26.5 does it too. The bench therefore waits for the prompt.

## Not tried

- on a real PC: group folder, `chmod`, `chgrp`, `chown`, a changed `PROMPT`, a removed or damaged key;
- a key removed during a write, other than on the build computer;
- a nearly full volume;
- serial port benches other than the ones above, not replayed for this version;
- ARM, without accounts or files on the key.
