# Version 0.26.7 trials

[Français](essais-v0.26.7.md) · [Changelog](../../CHANGELOG.md) · [Encrypted files, in French](chiffrement-v0.26.7.md) · [0.26.6 trials](essais-v0.26.6.en.md)

As of 27 December 2026.

## Tried on a PC

On 27 December 2026, Théo tried this version's image on the Dynabook. **Successful.**

- `protect` overprotects `lea`'s `journal` file.
- Its copy in `/commun` stays overprotected.
- After `unprotect` and `chmod 666` on the copy, `theo` can read it.
- `theo` cannot overprotect that copy, which is `lea`'s. The copy `theo` makes of it belongs to `theo`, who can overprotect it.
- The files are found again at the second boot.

The same day, the image was also tried on the MSI. **Successful**: the files written on the Dynabook are found there.

After these trials, Windows starts and works as before.

## Tried under QEMU

x86_64, full key image, screen read back sign by sign. Every boot uses the same copy of the key and ends like a pulled plug. The whole key is then searched.

| Part | Result |
|---|---|
| Encrypted home folder: file, folder, move, copy into `/commun`, found again after a power cut | passed |
| No text, name, password or recovery code on the key or in the log | passed |
| Administrator: reading, listing, removing, changing the rights or owner of someone else's overprotected data | refused |
| Kernel question for each program: once, 15 minutes, no, wrong password | passed |
| Approval given to `cat`: not usable by `head`, for other data or through a `\|` | passed |
| Overprotected data inside an encrypted folder | passed |
| Copy, and saving under another name: still overprotected, then copy released by `unprotect` | passed |
| Overprotected copy in `/commun`, mode 666: another account can neither read nor copy it. After `unprotect` and `chmod`, it can read it | passed |
| Approvals cancelled by the screen lock | passed |
| Duration set, run out after one minute, refused above 60, back to 15 minutes | passed |
| Forgotten password: files recovered with the recovery code, new code, old one refused | passed |
| `passwd --secours` | passed |
| Abandoned vault: the old content stays closed | passed |
| `man protect`, `man unprotect` and `man passwd`, in French and English | passed |
| Accounts and lock (`comptes_pc.py`), files and rights (`fichiers_pc.py`) | passed |
| Session on screen (`session_pc.py`) | passed |
| Ordinary boot and reference screen (`demarrage.py --banniere`) | passed |

`novaOS/tests/chiffrement_pc.py` replays the first fourteen lines.

On the build computer: 29 tests of accounts, including the vault and the recovery code, and 18 tests of rights and encryption, with a power cut at every write of a conversion.

## Not tried

- on these two PCs, with no specific feedback: recovery code, chosen duration, screen lock;
- an almost full volume during `protect`;
- the key pulled out during `protect`, except on the build computer;
- the serial port benches, not replayed for this version;
- ARM, which has no accounts or files on the key.
