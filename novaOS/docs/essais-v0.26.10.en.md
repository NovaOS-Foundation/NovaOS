# Version 0.26.10 trials

[Français](essais-v0.26.10.md) · [Changelog](../../CHANGELOG.md) · [Login screen and USB ports, in French](securite-v0.26.10.md) · [0.26.9 trials](essais-v0.26.9.en.md)

As of 28 December 2026.

## Tried on a PC

Trial image 1, on 28 December 2026, on the Dynabook. Théo found the trial **conclusive**.

With the ports blocked, a USB key plugged in afterwards was refused.

Read from the log kept on the key, for one boot:

- boot key opened on its own and accounts read;
- one USB storage device refused, then another left waiting for approval, which matches the ports being blocked then unblocked;
- password checked in about 0.2 s, account register written in 20 ms, no USB error during the session.

The security key does not appear in this log.

### With a YubiKey: three defects

Same image, same day, same PC, ports blocked, with a YubiKey and a second USB key. The trial was **not conclusive**: logging in took several unplug and replug attempts.

| Observation | Cause | Fix |
|---|---|---|
| Two USB keys at boot: no login while the second one stays plugged in | **proved by the log**: NovaOS was waiting for a choice and did not open the boot key, so it had no accounts | every key present at boot is checked, and the others are set aside |
| "Boot key missing", although it was waiting for approval | read in the code | the screen now says the boot key needs confirming |
| YubiKey not recognised at boot, then "removed, or not touched in time" | **probable**: reproduced with a simulated key that answers badly, but absent from the only log kept, which shows three successful logins | a failed read no longer stops all USB work for 5 s; a key misread at first is no longer taken for a keyboard until replugged; a key whose exchange fails is started again on its own |

### After the fixes

Trial image 2, on 28 December 2026, on the Dynabook. Théo found the trial **conclusive**: login works with the boot key, another USB key and the YubiKey plugged in together; `usb --block lea` blocks the ports for lea, and not for theo.

Read from the log kept on the key, for one boot:

- both USB keys and the YubiKey present from the start; boot key recognised, the other set aside, then accounts read;
- YubiKey registered, then used for two logins and one unlock, with no failed exchange;
- YubiKey removed during the session: screen locked, then opened again with it.

The YubiKey did not answer badly during this trial, so recovery from a badly answering key is checked under QEMU only.

## Tried under QEMU

x86_64, full key image, screen read back sign by sign. The security keys are simulated.

| Part | Result |
|---|---|
| New key: only the administrator can be created | passed |
| Power off and restart from the login screen | passed |
| Boot key removed then plugged back in on the login screen | passed |
| Both copies of the register damaged: no login, no new administrator | refused |
| Ports blocked for one account, open again when it leaves | passed |
| Ports blocked for the server, login screen and restart included | passed |
| USB keyboard, disk and mouse plugged in while blocked | refused |
| Security key, boot key plugged back in and USB keyboard present at start while blocked | allowed |
| Second USB key at boot, plugged in before or after the boot key: accounts opened with no action, login with the security key | passed |
| Security key that answers badly at boot or during login: login without replugging it | passed |
| Copy of the boot key plugged in along with it: neither opens without approval | passed |
| Unblocking with a wrong password, or from an ordinary account | refused |
| Wrong passwords, then a power cut: the wait starts again at the next boot | passed |
| Screen locked after 15 minutes without a keystroke | passed |
| Password being typed, forgotten after 15 minutes | passed |
| Accounts, files, encryption, jobs, security keys, codes and PIV card | passed |

`novaOS/tests/securite_pc.py` replays the lines specific to this version.

## Not tried

- the MSI, unavailable on the day of the trials;
- on a PC, a keyboard plugged in while the ports are blocked;
- no precise record on a PC: power off, restart, lock after 15 minutes, wait after wrong passwords, codes or card;
- the serial port benches, not replayed for this version;
- ARM, which has neither accounts nor a login screen.
