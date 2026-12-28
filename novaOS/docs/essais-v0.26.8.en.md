# Version 0.26.8 trials

[Français](essais-v0.26.8.md) · [Changelog](../../CHANGELOG.md) · [Scheduled jobs, in French](taches-v0.26.8.md) · [0.26.7 trials](essais-v0.26.7.en.md)

As of 27 December 2026.

## Tried on a PC

On 27 December 2026, Théo tried this version's image on the MSI, then on the Dynabook with the same key. **Conclusive on both PCs.** The photos show:

- a job typed with `crontab -e` runs every minute on the MSI, and its output is in `/var/log/cron/theo`;
- it still runs after a restart;
- on the Dynabook, the log written on the MSI is found again;
- `crontab -l` shows no table once it has been removed. A new table typed on the Dynabook runs in turn, then another one.

In these logs, a job usually starts at second 0 or 1. Twice, it started 5 and 11 seconds after the minute.

Windows starts normally after the trial.

The layout of the manual pages had been approved earlier, from QEMU images.

## Tried under QEMU

x86_64, full key image, screen read back sign by sign.

| Part | Result |
|---|---|
| Options and messages of `crontab` and `crond` | passed |
| Table typed, checked, installed, shown, removed after confirmation, copy of the old one | passed |
| `crontab -e`: no change, mistake corrected, given up, missing editor | passed |
| `%`, variables, `HOME`, exit status, missing directory, silent line | passed |
| Two accounts: create two jobs, change one, remove the other (CRON-01 to CRON-03) | passed |
| The other account's table and log | refused, both ways |
| After a restart, with nobody logged in: each kept job runs as its account, no removed job runs | passed |
| `@reboot` when the key is opened, `CRON_TZ=UTC` | passed |
| The other account's private file, group right taken away, suspended account | refused and logged |
| Encrypted home: open during the session, closed without it | passed |
| Overprotected data, accounts and `crontab` from a job | refused |
| Endless command with nobody logged in: the prompt comes back | passed |
| Session and job writing at the same time | passed |
| Removed account: its jobs no longer run | passed |
| Windows+L, Ctrl+Alt+L and Ctrl+L | passed |
| Manual pages in French at first, then in English | passed |
| Accounts, files, encryption and on-screen session, USB keyboard included | passed |

`novaOS/tests/taches_pc.py` replays the lines about jobs.

On the build computer, the engine was compared with the original cronie 1.7.1: 90,000 random tables and 7,500 random clock runs, with no difference.

## Not tried

- on a PC, with no detailed feedback: two accounts, refused rights, encrypted home and overprotected data against a job, `@reboot`, `CRON_TZ`, keyboard shortcuts;
- under QEMU: `RANDOM_DELAY` and `6~15`, only checked in the comparison with cronie;
- a job stopped after ten minutes in favour of another account;
- the key pulled out during a job;
- the serial port benches, not replayed for this version;
- ARM, which has no accounts or jobs.
