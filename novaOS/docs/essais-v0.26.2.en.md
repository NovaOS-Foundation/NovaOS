# Version 0.26.2 trials

[Français](essais-v0.26.2.md) · [Changelog](../../CHANGELOG.md) · [0.26.1 trials](essais-v0.26.1.en.md)

As of 27 December 2026. QEMU does not replace a trial on a real machine.

## Tried on a PC

Two trial images, on the Dynabook and on the MSI. The second one fixes `vi`.

| Part | Dynabook | MSI GE62 |
|---|---|---|
| Ordinary kernel, DMA protection, no access refused | passed | passed |
| `nsh` session on screen, commands typed on the internal keyboard | passed | passed |
| Commands started and finished without error, image 1 then image 2 | 15 then 4 | 12 then 6 |
| Full-screen `vi` and `:wq!`, image 2 | passed | passed |
| Another USB key plugged in during the session: blocked | passed | passed |
| Log written with `Ctrl+O` from the session, correct digests | passed | passed |
| Windows starts again afterwards | passed | passed |

The log counts the commands without naming them. The display was checked by eye.

The trial images still carried the number 0.26.1 and the `etapes-ecran` option, absent from the ordinary kernel.

## Not tried on a PC

- the released kernel, numbered 0.26.2 and without the trial option;
- `nsh` with a USB keyboard;
- the commands one by one, and `exit` followed by a new session.

## Tried under QEMU

`novaOS/tests/session_pc.py` reads the screen and types on the keyboard, from the ISO and from the key image, with the internal keyboard then a USB keyboard.

| Part | Result |
|---|---|
| Reading, counting, copying, moving, creating and deleting files, pipes | passed |
| `more` page by page, line editing and history | passed |
| `vi`: full screen, arrows, every form of `:w`, `:x` and `:wq`, refusal to replace | passed |
| USB notices during `vi`, with and without a question | passed |
| Four sessions in a row after `exit`, files kept, stable memory | passed |

## Limits of the trials

The simulated screen is 800 × 600. ARM keeps its previous start-up: its kernel was only compiled, with the size check of one storage program disabled for that trial.
