# Mesures Q35 · Q35 measurements

[FR](README.md) · [EN](README.en.md) · [JSON](resultats.json)

Médianes par démarrage en ticks. Δ apparié avec la révision précédente. MAD = médiane des écarts absolus à la médiane. Débit calculé au temps médian.

Per-boot medians in ticks. Paired Δ from previous revision. MAD = median absolute deviation from the median. Rate evaluated at median time.

| TCG | Profil | octets / bytes | version | ticks | méd. | MAD | Δ méd. | µs/RTT | B/s/sens |
|---|---|---:|---|---|---:|---:|---:|---:|---:|
| tcg | TGP | 16 | direct | 6, 6, 5, 6, 6, 6 | 6 | 0 | — | 375 | 42667 |
| tcg | TGP | 16 | net2 | 6, 6, 6, 6, 5, 6 | 6 | 0 | 0 | 375 | 42667 |
| tcg | TGP | 16 | net3 | 5, 6, 5, 5, 5, 5 | 5 | 0 | -1 | 312.5 | 51200 |
| tcg | TGP | 256 | direct | 11, 11, 11, 11, 11, 12 | 11 | 0 | — | 687.5 | 372364 |
| tcg | TGP | 256 | net2 | 11, 11, 12, 12, 11, 11 | 11 | 0 | 0 | 687.5 | 372364 |
| tcg | TGP | 256 | net3 | 9, 10, 9, 8, 9, 9 | 9 | 0 | -2 | 562.5 | 455111 |
| tcg | ALX | 16 | direct | 6, 6, 6, 6, 6, 6 | 6 | 0 | — | 375 | 42667 |
| tcg | ALX | 16 | net2 | 6, 6, 6, 6, 6, 6 | 6 | 0 | 0 | 375 | 42667 |
| tcg | ALX | 16 | net3 | 5, 5, 5, 5, 5, 5 | 5 | 0 | -1 | 312.5 | 51200 |
| tcg | ALX | 256 | direct | 12, 11, 11, 12, 12, 11 | 11.5 | 0.5 | — | 718.75 | 356174 |
| tcg | ALX | 256 | net2 | 11, 11, 12, 12, 10, 12 | 11.5 | 0.5 | 0 | 718.75 | 356174 |
| tcg | ALX | 256 | net3 | 9, 9, 8, 8, 9, 8 | 8.5 | 0.5 | -3 | 531.25 | 481882 |
| icount | TGP | 16 | direct | 5, 5, 5 | 5 | 0 | — | 312.5 | 51200 |
| icount | TGP | 16 | net2 | 5, 5, 5 | 5 | 0 | 0 | 312.5 | 51200 |
| icount | TGP | 16 | net3 | 5, 5, 5 | 5 | 0 | 0 | 312.5 | 51200 |
| icount | TGP | 256 | direct | 10, 10, 10 | 10 | 0 | — | 625 | 409600 |
| icount | TGP | 256 | net2 | 10, 10, 10 | 10 | 0 | 0 | 625 | 409600 |
| icount | TGP | 256 | net3 | 10, 10, 10 | 10 | 0 | 0 | 625 | 409600 |
| icount | ALX | 16 | direct | 5, 5, 5 | 5 | 0 | — | 312.5 | 51200 |
| icount | ALX | 16 | net2 | 5, 5, 5 | 5 | 0 | 0 | 312.5 | 51200 |
| icount | ALX | 16 | net3 | 5, 5, 5 | 5 | 0 | 0 | 312.5 | 51200 |
| icount | ALX | 256 | direct | 10, 10, 10 | 10 | 0 | — | 625 | 409600 |
| icount | ALX | 256 | net2 | 10, 10, 10 | 10 | 0 | 0 | 625 | 409600 |
| icount | ALX | 256 | net3 | 10, 10, 10 | 10 | 0 | 0 | 625 | 409600 |
