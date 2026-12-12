# Ethernet speeds on one port

[Français](vitesses.md) · Working note dated 12 December 2026. Release scope, drivers and test permissions remain unchanged.

## Why a detected 100 Mbit/s link can stay inactive

The driver interprets the modes advertised by both ends and the controller’s resolved mode. The lab profile then decides whether the driver may transmit and receive. These checks answer different questions.

| Check | Finding at the reviewed revision |
|---|---|
| Recognise speed | In NovaDrivers, `silicium::lien` decodes 10, 100 and 1,000 Mbit/s for the current profiles. `phy::negocie` checks the result against the advertised modes. |
| Check the 100 Mbit/s mode | In NovaOS, `accord_avant_mac_et_perte_pendant_la_lecture` expects a 100 Mbit/s full-duplex link on TGP and ALX models. |
| Allow traffic | In the OEM RAM profile, `applicable` requires 1,000 Mbit/s full duplex. The 100 Mbit/s case checks refusal before activation. It provides no evidence of traffic at 100 Mbit/s. |

Sources reviewed in NovaDrivers `4feabb25744863fe227baf87d0b1dba310f74f05` under `novaOS/user/ethernet-pci/` (`silicium.rs`, `phy.rs`) and NovaOS `fdbb502f359e5e53e7add5e965b858e5c97d2c9d` under `novaOS/` (`tests/ethernet_pci/partage.rs`, `tests/vtd_natif/lien_oem.rs`, `docs/validation/v025-lien-oem/README.md`). No new tests were run for this note.

## Proposed development and tests

Keep one driver per family and the shared IP stack. Select a mode compatible with the controller, medium and peer on the same port. Verify speed and duplex before activation and after renegotiation. Accept an authorised lower speed. Reject unknown or contradictory values. Retain the fixed profile as a regression test.

- On compatible models, cover 10 and 100 Mbit/s, 1, 2.5, 5 and 10 Gbit/s and higher modes according to port capabilities. Only use modes supported by the hardware on Gigabit profiles.
- Check units and conversions end to end. The current `mbits: u16` field represents 10,000 Mbit/s. A test value of 100,000 Mbit/s exceeds its maximum of 65,535. Check that future formats preserve the full value and narrower formats explicitly reject overflow.
- Change the peer’s advertised modes on the same port. Test a lower speed, a return to a higher speed and no common mode. Record detection, activation, bidirectional traffic and measured throughput separately. Distinguish model and hardware results.
