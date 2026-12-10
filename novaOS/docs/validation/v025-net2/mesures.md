# Mesures invitées / Guest measurements

[FR](README.md) · [EN](README.en.md) · [direct](direct.json) · [net2](net2.json)

Mac16,5 ARM64 128 Gio, macOS 27.2.1, Darwin 27.2.0. Rust/Cargo 1.99.1, LLVM rustc 23.1.1. QEMU 11.1.4 TCG, 1 vCPU, 384 Mio, `-nic none`. Q35 OVMF x86_64 max,-x2apic Ring 3, ArmVirt Cortex-A72 GICv2 EL0. Un démarrage par révision et ISA pour ces mesures / One measured boot per revision and ISA.

Trois séries de 64 allers-retours UDP4 séquentiels par taille après amorçage. Charge utile constante 0x5a. Horloge invitée 250 Hz, pas de 4 ms. Pour t ticks et n octets utiles, moyenne du lot en µs = 62,5 × t, débit utile par sens en octets/s = 16 000 × n / t. Inclut IPC, copies, validation, ordonnancement et synchronisation des bornes. Comparer les médianes de séries, avec faible résolution et ordre fixe. Aucune distribution des latences individuelles, mesure de saturation ou projection sur câble.

Three batches of 64 sequential UDP4 round trips per size after warm-up, constant 0x5a payload. Guest clock 250 Hz, 4 ms resolution. For t ticks and n payload bytes the batch mean in µs is 62.5 × t and useful bytes/s per direction are 16,000 × n / t. Includes IPC, copies, validation, scheduling and boundary synchronisation. Compare batch medians subject to coarse timing and fixed order. No individual latency distribution, saturation measurement or wire estimate.

| Mode | ISA | Port | Octets / bytes | Ticks × 3 | Médiane / median µs | Médiane / median B/s | Pages chargées / loaded |
|---|---|---|---:|---|---:|---:|---:|
| direct | q35 | TGP | 16 | 6, 6, 6 | 375 | 42667 | 210 |
| direct | q35 | TGP | 256 | 11, 11, 11 | 687.5 | 372364 | 210 |
| direct | q35 | ALX | 16 | 6, 6, 6 | 375 | 42667 | 210 |
| direct | q35 | ALX | 256 | 11, 11, 11 | 687.5 | 372364 | 210 |
| direct | arm | TGP | 16 | 6, 6, 6 | 375 | 42667 | 219 |
| direct | arm | TGP | 256 | 11, 12, 12 | 750 | 341333 | 219 |
| direct | arm | ALX | 16 | 6, 6, 6 | 375 | 42667 | 219 |
| direct | arm | ALX | 256 | 12, 12, 12 | 750 | 341333 | 219 |
| net2 | q35 | TGP | 16 | 5, 5, 5 | 312.5 | 51200 | 225 |
| net2 | q35 | TGP | 256 | 10, 10, 10 | 625 | 409600 | 225 |
| net2 | q35 | ALX | 16 | 5, 6, 6 | 375 | 42667 | 225 |
| net2 | q35 | ALX | 256 | 26, 28, 13 | 1625 | 157538 | 225 |
| net2 | arm | TGP | 16 | 6, 6, 6 | 375 | 42667 | 237 |
| net2 | arm | TGP | 256 | 11, 11, 12 | 687.5 | 372364 | 237 |
| net2 | arm | ALX | 16 | 5, 5, 6 | 312.5 | 51200 | 237 |
| net2 | arm | ALX | 256 | 11, 11, 10 | 687.5 | 372364 | 237 |

**Mémoire.** Différence de cadres libres de 4 Kio avant lancement et après chargement des trois rôles. Échantillons par série et solde après jonction dans les JSON. Direct 840/876 Kio (Q35/Arm), candidat 900/948 Kio. Les écarts bruts +60/+72 Kio incluent des bornes de journalisation différentes. Ni RSS ni pic. Une page de moins après TGP Arm direct, cause inconnue. Solde exact sur le candidat dans les quatre cas, sans garantie générale d'absence de fuite.

**Memory.** Difference in free 4 KiB frames before launch and after loading all three roles. JSON records batch samples and post-join counts. Direct 840/876 KiB (Q35/Arm), candidate 900/948 KiB. Raw +60/+72 KiB includes different log allocation boundaries. Neither RSS nor peak. One fewer page after direct Arm TGP, cause unknown. All four candidate balances match, with no general leak guarantee.

**ALX/Q35.** À 256 octets, médiane de 11 à 26 ticks, échantillons candidats 26, 28, 13. Signal défavorable non expliqué. Alterner les deux révisions sur plusieurs démarrages, stabiliser les bornes mémoire et allonger les séries avant de conclure. / At 256 bytes the median rose from 11 to 26 ticks, candidate samples 26, 28, 13. Unexplained adverse signal. Alternate revisions across boots with consistent memory boundaries and longer batches before concluding.
