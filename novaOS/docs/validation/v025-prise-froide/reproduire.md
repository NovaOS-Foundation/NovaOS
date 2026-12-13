# Recette et preuves · Recipe and evidence

[FR](README.md) · [EN](README.en.md) · 13 décembre 2026

| Rôle / Role | Révision / Revision |
|---|---|
| NovaOS entrée / input | `0951de1f5874e6ba98f447f013dba1f6b6c82062` |
| NovaKernel entrée / input | `04d070bd21d62717557bb223c70010a00effa83b` |
| Domaine / domain, NovaKernel | `6669b0e93918ca76f99c6d7f86c33f3c77b2e41f` |
| Remise / handoff, NovaKernel | `c83daae76377b94469f6e30378e0fdd73078eba1` |
| Contrôle indépendant / independent checks, NovaOS | `775ff807201102259f679f41cacdb6b0016d64c2` |
| NovaKernel intégré / integrated | `0a9ff719525d7c0184f755dd11eda5e21517cf39` |
| NovaOS mesuré / tested | `17f0202eda0316207c6a808acbd2a7b3cd77e5cc` |
| NovaDrivers | `7929b2b5ab7454f6ccdde8e34993b20811839247` |
| NovaNet | `bf3f5920e43b8e17a1a4924e844ef6739a362742` |

**FR.** Depuis la remise documentaire dans NovaOS Foundation, avec les neuf dépôts locaux, la chaîne stable installée, les entrées privées des lecteurs et une sortie neuve sous OS-build. [Rejeu](rejouer.zsh) assemble la révision mesurée. Les commandes ont été exécutées par étapes, le script réuni vérifié avec `zsh -n`. Le profil d’origine reste la sélection par défaut de [remise_fermee.py](../../../tests/vtd_natif/remise_fermee.py). La jonction demande explicitement `--prise-froide`. Le chemin du binaire EFI n’est jamais lancé.

**EN.** Start in the Foundation NovaOS delivery checkout with nine local suppliers, the installed stable toolchain, private reader inputs and a fresh output directory under OS-build. [Replay](rejouer.zsh) assembles the tested revision. Commands ran in stages. The consolidated script passed `zsh -n`. [remise_fermee.py](../../../tests/vtd_natif/remise_fermee.py) retains its original default. The new path requires `--prise-froide`. No EFI binary runs.

```zsh
zsh novaOS/docs/validation/v025-prise-froide/rejouer.zsh
```

| Exécution par ISA / Run per ISA | Darwin ARM64 | Darwin x86_64 Rosetta |
|---|---:|---:|
| Jonction / integration, dont 2 témoins antérieurs / includes 2 historical controls | 12/12 | 12/12 |
| Refus de compilation attendus / expected compile failures | 7/7 | 7/7 |
| Réservé par défaut / reserved default | 1/1 | 1/1 |
| Réservation / reservation | 62/62 | 62/62 |
| Coopération / cooperation | 70/70 | 70/70 |
| Entrées privées DMAR et décodeurs / separately run | 2/2 | 2/2 |
| Parcours natif projeté / projected admission | 33/33 | 33/33 |
| Lecteur plateforme / platform reader | 9/9 | 9/9 |
| Mutations des traces / trace mutations | 9/9 | 9/9 |

**FR.** Sur chaque ISA pour chaque famille, 23 parcours de liaison (1 accord, 22 refus) et 19 parcours de borne (1 accord, 18 refus) avec seconde consommation refusée pour chacun. Les deux accords sont deux répétitions du nominal. S’y ajoutent les 14 états isolés invalides, les changements d’identité, la vérification du reçu réservé et la perte d’unité. Le [lecteur](relire.py) rapproche 84 lignes de froid par ISA et les 76 lignes historiques par ISA avec leur rejeu séparé. Les assertions Rust contrôlent les motifs, les instantanés, le voisin et l’absence de lecture dans le BAR. Le lecteur ne valide pas une origine de plateforme.

**EN.** Per ISA and per family, 23 binding cases (1 match, 22 refusals) and 19 boundary cases (1 match, 18 refusals). Every retry fails. Both matches repeat the same nominal case. Additional checks cover 14 isolated invalid states, changes of identity, the reserved receipt and unit loss. The [reader](relire.py) compares 84 cold-path rows per ISA and matches 76 historical rows per ISA against a separate replay. Rust assertions check reasons, snapshots, neighbour and absence of BAR reads. The reader cannot authenticate platform origin.

**FR.** Vérification des types du noyau x86_64 par défaut, fermé et amont, et AArch64 par défaut. Les deux profils privés refusent chacun 13 compositions. Séparation OEM vérifiée, registre ABI à 48 sélecteurs. ELF x86_64 `photo-decodeurs` et `live-admission-a8` compilés uniquement. Le contrôle R05 mesure 76 264 octets hors registres sauvegardés pour le cadre de compression examiné. Il ne borne pas la pile entière. Aucune modification du produit livré. Ni image, ni menu, ni VM, ni matrice de RAM invitée, ni exécution EFI ou PC dans le mandat hors ligne.

**EN.** Type checks cover the default, closed and upstream x86_64 kernels and the default AArch64 kernel. Each private profile rejects 13 incompatible compositions. OEM separation and 48 ABI selectors checked. The `photo-decodeurs` and `live-admission-a8` x86_64 ELF files were built only. R05 measures a 76,264-byte compression frame excluding saved registers. This gives no whole-stack bound. Existing product preserved. No image, menu, VM, guest memory matrix, EFI execution or PC trial in this offline mandate.

## Incidents

**FR.** E0463 avec le compilateur Homebrew sans bibliothèque cible x86_64. Rejeu avec Rust stable 1.99.1 installé. Huit avertissements historiques identiques dans l’autonome avant et après. Les essais de développement ont corrigé un homonyme de `verifier` (E0061/E0599), une copie incomplète du profil ALX et un match non exhaustif (E0004). La première condition DRHD isolée acceptait un échantillon sans TES. Restauration du masque `GSTS & 0xc7800000 == 0xc7000000`, tests des six bits et refus intégré. Le répartiteur d’essai exigeait encore `RemiseMac` (E0277/E0308). Il distingue désormais les deux types et la substitution est refusée par compilation. La première mutation de rendu visait le témoin historique que le lecteur ne contrôlait pas. Les deux séries sont maintenant contrôlées. Premiers états de développement non commités. Aucune attribution à une régression antérieure.

**EN.** Homebrew lacked the x86_64 target library (E0463). Both runs used installed stable Rust 1.99.1. Eight historical standalone warnings matched before and after. Development fixes covered a shadowed `verifier` (E0061/E0599), an incomplete ALX profile copy and a non-exhaustive match (E0004). The first isolated DRHD condition accepted an observation without TES. The existing GSTS mask is now enforced, with tests for all six bits and an integrated refusal. The host dispatcher still required `RemiseMac` (E0277/E0308). It now distinguishes both types and rejects substitution at compile time. The first release mutation hit an unchecked historical row. The reader now covers both series. These intermediate versions were uncommitted. No earlier regression was established.

**FR / EN.** `rust-objcopy` SIGABRT, `@rpath/libLLVM.dylib` introuvable / unavailable. Avertissement de retrait automatique des informations de débogage / automatic debug stripping warning. [Vérification](sections.py) de l’entrée et des cinq sections allouées identiques pour chaque couple ELF avant et après `llvm-objcopy` 23.1.7 / matching entry point and five allocated sections for each pair. `ps` interdit dans le bac de l’agent / agent sandbox denied `ps`. Contrôle ciblé approuvé / targeted process check approved.

## SHA-256

| Pièce / Item | SHA-256 |
|---|---|
| Verrou NovaKernel / pin | `1b9145c6efe5a9d7e74d367d0f2e0340f895a64758b1456de06d0f716a35a083` |
| Reçu candidat / build receipt | `df550da01ca41d874ed51ee687a3cbe08151036dd5f08b3233165ac2f88990c7` |
| Hôte ARM64 / host | `9f4ebe8bea1341671e324e5768e045ed0c891f00bb0c3e7e31f6876cc4b4f055` |
| Hôte x86_64 / host | `584187e94dec5a15976028d673e99c8455633f5029e696b0821f7fee5782a8aa` |
| 84 lignes triées / sorted rows | `5f0383dcbd02c70a935665cb0894840ee42ebe30b97b4be513f75f4ea131598f` |
| Rejeu / script | `2d8abacf58b562a98c4ccaa1c753c96b7be147195340cbf8f944d5f8f5bfabb7` |
| MANIFESTE | `745f05bfa0f959e0c1c675e55da0dd0848c92ce6f3c3a0a36e1b58f628a90a11` |

**FR.** Archive locale `OS-archives/v025-prise-froide-1312`, 78 pièces revérifiées. Voir `froid.log`, `continuite.log`, `pre1.log`, `remise/condition.log`, `mutations-initiales`, `relecture-finale`, `produits`, `sections`, `filiation`, `espace` et `retrait`. L’archive inclut les trois manifestes de développement. Le contrôle a rapproché 9 290 fichiers de la base et 9 292 du candidat. Un seul verrou modifié sur neuf. Les trois espaces réutilisés sont conservés pour la filiation. Aucun transfert distant.

**EN.** Private evidence under `OS-archives/v025-prise-froide-1312`, 78 files verified, including the three development manifests. Refer to the logs above. Verification matched 9,290 input files and 9,292 candidate files. One pin changed out of nine. Three reused worktrees retained for lineage. No remote transfer.

```zsh
( cd ../../../OS-archives/v025-prise-froide-1312 && shasum -a 256 -c MANIFESTE )
```

## Clôture / Close-out

**FR.** Environ 30 minutes communes sur 180, trois volets simultanés. Zéro VM et verrou partagé absent aux contrôles. Départ 229,78 Gio libres, minimum relevé avant nettoyage 203,84 Gio, environ 206 Gio au scellement. Le temporaire du lot occupait 3 963 864 Kio. Les deux vérifications de dépendances ont couvert les objets des assemblages, les liens, les scripts suivis et les fichiers ouverts. Retrait de ce seul temporaire. Le delta global d’espace libre inclut les autres activités du volume. Archive du lot 2 564 Kio, total local des archives 135,80 Gio au scellement. Dépassement du repère de 100 Gio à revoir avec les propriétaires des preuves avant toute suppression.

**EN.** About 30 elapsed active minutes of 180, three concurrent assignments. Zero VMs and no shared lock observed. Free space started at 229.78 GiB, reached a measured minimum of 203.84 GiB before cleanup and stood near 206 GiB at sealing. The temporary tree occupied 3,963,864 KiB. Both dependency checks covered assembly objects, links, tracked scripts and open files. Only this tree was removed. Overall free space also reflects other work on the volume. This archive occupied 2,564 KiB, with 135.80 GiB of local archives at sealing. Review the 100 GiB guideline with evidence owners before removing anything.

| Dépôt / Repository | Branches locales / local | Références distantes en cache / cached remote | Espaces / worktrees |
|---|---:|---:|---:|
| NovaOS | 49 | 1 | 17 |
| NovaKernel | 19 | 1 | 6 |
| NovaDrivers | 8 | 1 | 7 |
| NovaNet | 5 | 0 | 4 |

Un chantier coordonné. Les espaces et branches antérieurs conservent travaux suspendus et filiations locales sans décision de retrait. Comptage GitHub courant inconnu hors ligne. One coordinated workstream. Existing worktrees and branches retain paused work and local history pending a separate decision. Current GitHub counts unavailable offline.
