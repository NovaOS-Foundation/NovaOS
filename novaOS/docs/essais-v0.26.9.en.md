# Version 0.26.9 trials

[Français](essais-v0.26.9.md) · [Changelog](../../CHANGELOG.md) · [Stronger login, in French](connexion-v0.26.9.md) · [0.26.8 trials](essais-v0.26.8.en.md)

As of 28 December 2026.

## Tried on a PC

Trial image no. 4, the one of this version, on 28 December 2026. **Conclusive trial** for Théo, on the Dynabook and then on the MSI with the same USB key.

- Dynabook: stronger login, with the fixes below.
- MSI: login of both accounts created on the Dynabook, `theo` with the YubiKey and `lea` with 6-digit codes.
- Théo's remark: slight delays when the YubiKey and the codes are read. Durations not measured on a PC. NovaOS writes the account register to the USB key before opening the session, and reads it back in full.
- Two YubiKeys plugged in together: not tried, the ports are too close.

Trial image no. 1, Dynabook, the same day: **two methods out of three to be fixed**.

- YubiKey 5 NFC, FIDO2: adding the key and logging in worked, then the key was no longer recognised at a later login, after a second account had been created. Once the PC was restarted, the same key opened the account again. Cause not established.
- 6-digit codes: about ten attempts before it worked. NovaOS required two strictly consecutive codes, and refused the second one as soon as a code had gone by in between.
- PIV smart card of the YubiKey: passed.

Fixed before image no. 4: a single code is enough, and NovaOS looks for the key again at each login.

## Tried under QEMU

x86_64, full key image, screen read back sign by sign. The security keys are simulated, including their keyboard and smart card.

| Part | Result |
|---|---|
| FIDO2: adding, login, second key, removal | passed |
| Key pulled out during the session: screen locked, then unlocked with the password and the key | passed |
| Lost key: recovery code, then release by an administrator | passed |
| Rogue keys: false signature, counter going back, malformed frames, silent key | refused |
| Keyboard of a security key | never opened |
| TOTP: QR code read by a decoder; right, wrong and reused codes | passed |
| TOTP: PC clock changed, lost phone | passed |
| PIV: new key prepared, factory PIN and unblocking code replaced | passed |
| PIV: wrong PIN, blocked card, recovery code | passed |
| PIV: card managed elsewhere, null secret | refused |
| Boot USB key opened by itself; two keys at startup: none opened without consent | passed |
| Method required at creation and later, moving from one method to another | passed |
| Secrets and PINs absent from the serial port and the USB key | passed |
| Accounts, files, encryption, jobs and on-screen session | passed |

`novaOS/tests/fido_pc.py`, `totp_pc.py` and `piv_pc.py` replay the login rows.

## Not tried

- on a PC: two security keys plugged in together, and rogue keys;
- a security key from a brand other than Yubico;
- a smart card that takes longer than expected to create its key;
- the serial port benches, not replayed for this version;
- ARM, which has neither accounts nor security keys.
