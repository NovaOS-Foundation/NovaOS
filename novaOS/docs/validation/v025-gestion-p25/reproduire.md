# Recette et preuves · Recipe and evidence

[Français](README.md) · [English](README.en.md) · 13 décembre 2026

| Rôle / Role | Git |
|---|---|
| Base NovaOS | `8ec4ac8e6e1c6d4454ce4c42a866d693af963013` |
| Démarrage, lecture NovaKernel / Boot review, unchanged | `04d070bd21d62717557bb223c70010a00effa83b` |
| Gestion / Collector | `1b2403439ce8c9fced5322e7a760fbcc92240f49` |
| Plateformes / Independent tests | `85ea742ddbd5fb1bfb9e2159e4cb44e335feff36` |
| Candidat intégré / Integrated candidate | `6dc54054dcaf7fce0466a87de3b671a0a6642f72` |
| NovaDrivers | `7929b2b5ab7454f6ccdde8e34993b20811839247` |
| NovaNet | `bf3f5920e43b8e17a1a4924e844ef6739a362742` |

**FR.** Depuis la remise documentaire sur `codex/ethernet-pcie-v025`, Darwin ARM64 avec Rosetta, rustup stable 1.99.1 et cibles déjà disponibles. Utiliser les neuf dépôts locaux épinglés, les entrées privées des [rôles](../v025-roles-p25/reproduire.md) et les outils locaux vérifiés par [env.zsh](../v025-anneaux-invites/env.zsh). Aucun téléchargement. Garder 30 Gio libres en plus du pic, contrôle de 50 Gio dans la recette générale. Les deux commits agents NovaOS ont pour parent direct la base. Le coordinateur reprend leurs six fichiers à l’identique, lie `novaos-vtd-multi` dans les deux fichiers Cargo de `passif-gestion` et ajoute la sonde de comparaison. Les neuf verrous fournisseurs sont inchangés.

**EN.** From the documentation checkout on `codex/ethernet-pcie-v025`, use Darwin ARM64 with Rosetta, stable rustup 1.99.1 and installed targets. Use the nine pinned local providers, private [role inputs](../v025-roles-p25/reproduire.md) and tools checked by [env.zsh](../v025-anneaux-invites/env.zsh). No downloads. Maintain 30 GiB free beyond peak use. The outer recipe checks 50 GiB. Both NovaOS agent commits have the base as their direct parent. Integration preserved all six files, linked `novaos-vtd-multi` in the two collector Cargo files and added the comparison probe. All nine provider locks are unchanged.

```zsh
zsh novaOS/docs/validation/v025-gestion-p25/rejouer.zsh
```

[Rejouer](rejouer.zsh) assemble successivement les deux révisions dans OS-build et appelle [les essais hôtes](hotes.zsh). La sonde [p25_ecran.rs](../../../tests/vtd_natif/p25_ecran.rs) provient de la remise et utilise les données fictives de chaque assemblage. Les marqueurs SEG et FIN remplacent le seul habillage dans cette comparaison de texte. Les 8 cas standard (D et M) et 4 complémentaires (D) sont comparés octet par octet avant et après intégration, sur chaque ISA et entre ISA. Même texte dans chaque édition sur ce jeu. Le rapport complémentaire reste limité à Dynabook.

[Replay](rejouer.zsh) assembles both revisions in OS-build and calls [the host suite](hotes.zsh). The delivery’s [p25_ecran.rs](../../../tests/vtd_natif/p25_ecran.rs) probe uses synthetic data from each assembly. SEG and FIN stand in for the surrounding display lines. Eight standard cases (D and M) and four complement cases (D) match byte for byte before and after integration on both ISAs and between ISAs. The complement remains Dynabook-only.

| Suite | Darwin ARM64 et Rosetta x86_64, par ISA / per ISA |
|---|---|
| P25-2, 2B | 9/9 + 12/12 avant et après / before and after |
| [Diagnostic indépendant / Independent checks](../../../tests/vtd_natif/test_p25_gestion.rs) | 8/8 standard, 8/8 complément / complement |
| [Arène / Arena](../../../boot/passif-gestion/tests/arene/mono.rs) | 2/2, sept retours exacts par profil / seven exact rewinds per profile |
| Rôles directs / Direct roles | 13 + 18 Rust, 20 Python, cinq refus de compilation attendus / five expected compilation refusals |
| P25 et diagnostic commun / P25 and common diagnostic | 8 + 7 + 12 + 11 historiques / historical, 13 + 11 dépendances / dependency checks, 63 + 64 diagnostic-5u |
| Coopération / Cooperation | 70/70, DMAR et trajets privés à part / private DMAR and route checks run separately |
| [Réservation](../../../tests/vtd_natif/reservation.py) et [continuité](../../../tests/vtd_natif/remise_fermee.py) | 62/62, dont les cycles de port fermé / including closed port cycles. 1 test ciblé sur 76 cas / one targeted test with 76 cases, E0382 + E0451 |
| [Dossiers PC / PC records](../../../tests/vtd_natif/plateformes_remise_test.py) | 9/9, refus alias 40 + 30, veto GM107 / 40 + 30 alias refusals and GM107 veto |

**FR.** La découverte générique omet sept groupes sans arguments privés. Les réceptions dédiées les exécutent avec leurs entrées. Registre SDK vérifié sur l’assemblage, 48 sélecteurs. Contrôle de types x86_64 UEFI par `cargo check` pour `observation` et `fixture` dans les deux éditions et pour les binaires de `passif-cible`. La fixture reçoit le source de main comme octets pour le typage. Aucun PE produit ou exécuté. Les fonctions de projection, de rapport et de cycle sur modèles sont exécutées sur hôte. Les services EFI, les entrées Live et les matériels restent hors essai. Aucun QEMU, point mémoire, lancement du menu ou nouvelle image dans le mandat hors ligne. Les dossiers P25 sont rejoués par leurs lecteurs antérieurs. Aucun nouvel accès aux PC, aucun appel de détachement sur ces pièces.

**EN.** Generic discovery skips seven groups without private arguments. Dedicated runs provide their inputs. SDK registry checked in the assembly, 48 selectors. UEFI x86_64 type checks via `cargo check` for `observation` and `fixture` in both editions and for the `passif-cible` binaries. The fixture uses main source bytes for type checking. No PE built or executed. Projection, reporting and model port cycles ran on the host. No firmware services, Live entry, hardware, QEMU, memory matrix, menu boot or image creation in this offline mandate. Historical readers replay P25 records without PC access or detach.

## Limites et incidents · Limits and incidents

**FR.** Le test distingue deux bases de mêmes totaux et de même rapport dont une seule relie le réseau au volume Boot et stockage. Retirer l’arc de la source laisse l’analyse incomplète. Autre cas, 215 lignes N220 puis N221, différentes avant cadrage, identiques ensuite. La première projection ARM64 a donné 6/8. Deux tests ont exposé l’oubli des agents sans liaison. Le delta et les traces initiales sont dans les manifestes des agents. Une première commande de préparation a buté sur le nom réservé zsh `options` avant compilation. La recette utilise des tableaux renommés et la chaîne stable épinglée.

L’arène de 16 Mio et le budget de travail du calcul commun de 1 Mio restent des limites d’implémentation. Les vecteurs de la projection sont réservés selon les lignes découvertes, avec arithmétique contrôlée. Pas de tableau de taille maximale sur la pile. L’action temporaire exclusive sur le BSP ne fait aucun appel EFI et ne laisse sortir que des scalaires. La garde de réentrée ne suffit pas en cas de concurrence. Revoir cet invariant avant tout appel concurrent ou rappel. Sur 1 304 lignes, le test monofil contrôle succès, épuisement dans le calcul commun à 256 Kio disponibles puis dans la projection à 96 Kio, retour du curseur, canari et rapport court ultérieur. Ce sont des points d’essai, sans mesure de profondeur de pile ou de délai EFI. Aucune augmentation de plafond. Une limite laisse le diagnostic indisponible ou incomplet.

**EN.** Two inputs with equal totals and reports differ in whether the network is linked to boot and storage. Removing the edge at the source leaves the diagnosis incomplete. A separate pair of 215 records totals N220 then N221, different before framing and identical afterwards. The initial ARM64 result was 6/8. Two tests exposed missing agent checks when no binding existed. The delta and first traces are in the agent manifests. A first setup command encountered the reserved zsh name `options` before compilation. The recipe uses renamed arrays and the pinned stable toolchain.

The existing 16 MiB arena and 1 MiB common analysis budget are implementation limits. Projection vectors use discovered counts and checked arithmetic. No maximum-sized stack array. The exclusive temporary action on the BSP issues no EFI calls and returns only scalars. The re-entry guard alone cannot exclude concurrency. Review this invariant before any concurrent use or callback. On 1,304 entries the single-thread test covers success, common analysis exhaustion with 256 KiB free, projection exhaustion with 96 KiB free, cursor recovery, canary and subsequent short report. These are test points. EFI stack depth and timing remain unmeasured. No increased ceiling. Exhaustion leaves the diagnostic unavailable or incomplete.

## SHA-256

Archive privée / Private archive · `OS-archives/v025-gestion-p25-1312`

| Pièce / Item | SHA-256 |
|---|---|
| `MANIFESTE` | `be303bc25a55def11b7b36f33ae93860873b802b96eaa0efceeb20e1d35b9f47` |
| `hotes.zsh` | `c6ba239298c98c356837b500747bd1e0dec44e5477bbd0a1b6fa47ef818450ca` |
| `rejouer.zsh` | `0eb134e350f6b5b0cecbaa4c843b2017992de95c3b65b1ff85de0660c80ac448` |
| `p25_ecran.rs` | `ceb0b602ff7c98bbe70064fc666d42d4b1ffcf03a69149f8de576e3c0563e37b` |
| `test_p25_gestion.rs` | `fbbe42694f2c4612a220c3011ccedd53bbe26098b58c74f9566d786fa8d550ae` |
| `main.rs` | `37d816f65c0070f1e5a603a326ac6781722df49922b61ceafae2d162cd6f7cf7` |
| `raccord.rs` | `82355c274f680be3fb52aea8797ba62a715f703f62d16220155a59dc27bd56f2` |
| `dependances.rs` | `df4359b6c8b8e88552928a5fdcfe32a7d949ae3a982b8fe0b66fee4d7e086a3f` |
| `remise_plateforme.rs` | `192a654d0efdb63c151d8dc7be21de134eb7d9d373339bfd8495f2112580c892` |
| `novakernel.lock.json` | `4dfea2e41f4803d0bf3354f33aad936426dc8274689ecb658658dbdeb1ae2501` |
| `recu.json` | `57bc8f4e61d9db549f8ffe22905acc8584747cefe2352d70c2343f02f6a45860` |
| `arm64/complement/plateformes` | `0d8ded25104ecbcb7612e963f21baa8723bb5bb439274832aab5f2d1d7d5b61e` |
| `arm64/complement/texte` | `763244b70c4cd9c6d2c6dbefbf14d3c43318ac8ea5d6084cc1361200aadb1f12` |
| `arm64/standard/plateformes` | `32cf97829480497a0b9df05465935dc8237b0cdf4b346f71c972088c9abb86bc` |
| `arm64/standard/texte` | `dcd22fd818a6451f592e50fd691066b59a88d292cecb603b8ed6c967b92d531c` |
| `x86_64/complement/plateformes` | `97444decb50f7afd809efffbfc2820ca2e892f3d4165716a28a1b3e58c6f2fe5` |
| `x86_64/standard/plateformes` | `e61caa2719980b9a9f1be949a75b50a835ee723935aa3d30097a0043be88ef57` |

**FR.** 46 pièces relues. L’archive du lot ajoute 1 292 Kio. Les deux assemblages ont été vérifiés contre 9 280 et 9 285 fichiers. Après contrôle des dépendances sur 34 espaces et vérification des fichiers ouverts, retrait des seuls 2 884 492 Kio temporaires. Disponibilité mesurée de 229,96 Gio à l’entrée, 227,09 au minimum et 230,49 à la clôture du manifeste. Aucun verrou ni processus QEMU observé à cette borne. Les 135,80 Gio d’archives dépassent la cible de 100 Gio. Conserver les références et les assemblages protégés jusqu’à revue MOE des dépendances.

**EN.** 46 verified files. Archive growth for this run was 1,292 KiB. Both assemblies checked against 9,280 and 9,285 files. After dependency checks across 34 worktrees and open-file checks, only this run’s 2,884,492 KiB of temporary files were removed. Free space measured 229.96 GiB initially, 227.09 minimum and 230.49 at manifest close. No QEMU lock or process observed at that point. The 135.80 GiB archive exceeds the 100 GiB target. Retain protected builds and evidence pending dependency review by MOE.
