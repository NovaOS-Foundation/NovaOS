# Version 0.26.4 trials

[Français](essais-v0.26.4.md) · [Changelog](../../CHANGELOG.md) · [`nsh` prompt, in French](nsh-invite-v0.26.4.md) · [0.26.3 trials](essais-v0.26.3.en.md)

As of 27 December 2026. **This version has not been tried on a PC.** Théo agreed to publish it after trials under QEMU only. The prompt will be checked on the Dynabook and the MSI with the 0.24.1 and 0.24.2 keys.

## Tried under QEMU

x86_64. The serial port benches run with 512-byte and 4,096-byte sectors.

| Part | Result |
|---|---|
| Starting prompt on the PC screen: clock moving, directory followed, colors and bold read back dot by dot | passed |
| `PROMPT` typed on two lines, prompt longer than one line, `unset PROMPT` | passed |
| Editing a command and history below a two-line prompt | passed |
| Full session on the PC screen, internal keyboard then USB keyboard | passed |
| Memory stable after four sessions in a row | passed |
| Prompt codes and dates, including unknown codes, hostile names and an unreadable clock | passed |
| Serial port without `PROMPT`: `nsh> ` unchanged; with `PROMPT`: colors and directory | passed |
| A program started by `nsh` asks for a color | refused |
| Open quote: continued on the next line, dropped with Ctrl+C then Enter | passed |
| Existing trials of `nsh`, its scripts, `vi` and the commands | passed |

`novaOS/tests/session_pc.py` and `novaOS/tests/invite.rs` run the prompt trials again.

One check fails: the memory reading of the first kernel calls, in `novaOS/tests/demarrage.py`. It fails the same way with 0.26.3. The other boots of that bench pass.

## Not tried

- this version on a real PC;
- a PC clock set to local time;
- ARM.
