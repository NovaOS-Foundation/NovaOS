# Reproduction hors matériel / Offline reproduction

Depuis la racine physique de NovaOS au commit documentaire, sur Darwin ARM64 avec Rosetta, les neuf fournisseurs locaux et la chaîne déjà qualifiée. Les recettes figent la révision mesurée et contrôlent les outils par [empreintes](../v025-pcie-autonome/outils.sha256). Utiliser des dossiers neufs, hors dépôt. Aucun téléchargement, aucune image de PC ni aucune opération sur un support physique. Une réservation OEM n'est exercée que dans le processus hôte de test.

From the physical path of the NovaOS checkout at the documentation commit, on Darwin ARM64 with Rosetta and the nine local stores. Use fresh directories outside the checkout. The recipes pin the measured commit and check the existing toolchain against the hashes above. No downloads, PC images or physical media. OEM reservation runs only in the host test process.

| Entrée / Input | Valeur / Value |
|---|---|
| NovaOS témoin / baseline | `017c5e21fd26ed4a7d451a260e7900ec71805bc0` |
| NovaKernel témoin / baseline | `10ddef3f222e9a4aa59dbff2a86c4ca17123eb09` |
| NovaOS mesuré / measured | `a9cbdce8908c38ea248e7874cb162c9166383725` |
| NovaKernel mesuré / measured | `4899b67aaf4d8aebdb90a8504d49dcb56fc392b1` |
| NovaDrivers | `e166f119f2294446e3767ccb8ce14d7d8847be97` |
| NovaNet | `2ec802c3eac30bafda509eaa32a383b2714567de` |

Préparer les variables d'environnement absolues existantes. `TOP` est le parent commun des répertoires de travail, `LOT` un préfixe neuf sans chemin, `ARCHIVE` le répertoire neuf de preuves, `LAB` le Python avec virt.firmware, `LIM` l'archive Limine, `OEM` et `RAPPORTS` les dossiers privés DMAR et trajets déjà collectés. Protéger les preuves. Maintenir 30 Gio disponibles, la recette demande 50 Gio avant les phases lourdes. Vérifier la disponibilité du banc avant chaque groupe et ne jamais modifier une recette pendant son exécution.

Set absolute environment paths in advance. `TOP` is the common parent, `LOT` a new simple prefix, `ARCHIVE` the new evidence directory, `LAB` the Python interpreter with virt.firmware, `LIM` the Limine archive, `OEM` and `RAPPORTS` the existing private DMAR and route reports. Preserve 30 GiB free, with 50 GiB checked before large phases. Check bench availability before each group and freeze launchers until completion.

```zsh
set -eu
set -o pipefail
umask 077
cd -P .
: ${TOP:?} ${ARCHIVE:?} ${LOT:?} ${LAB:?} ${LIM:?} ${OEM:?} ${RAPPORTS:?}
export TOP ARCHIVE LOT LAB LIM OEM RAPPORTS
export GIT_NO_REPLACE_OBJECTS=1 GIT_NO_LAZY_FETCH=1 GIT_ALLOW_PROTOCOL=file
export PYTHONDONTWRITEBYTECODE=1
D=novaOS/docs/validation/v025-reservation-oem
J=novaOS/docs/validation/v025-liaison-remise
(cd "$D"; shasum -a 256 -c SHA256SUMS)
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
espace
mkdir "$b" "$a"
mkdir "$b/tmp" "$b/OS-build"
controle
assemble 017c5e21fd26ed4a7d451a260e7900ec71805bc0 "$b/temoin" >"$a/assemblage-avant"
cp "$b/temoin/components/.novacoreutils.json" "$a/recu-avant.json"
zsh "$D/qualifier.zsh" >"$a/qualification" 2>&1
zsh "$D/chaine.zsh"
zsh "$J/construire.zsh" apres
zsh "$J/passif.zsh"
zsh "$J/construire.zsh" avant
"$py" -B "$D/elf.py" "$b" >"$a/produits.json"
controle
zsh "$D/q35.zsh" >"$a/campagne-q35" 2>&1
controle
"$py" -B "$D/bilan.py" "$a" >"$a/resultats.json"
(cd "$D"; shasum -a 256 -c SHA256SUMS)
```

La commande ci-dessus sérialise aussi les compilations indépendantes. Lors de la mesure, le test des verrous et les reconstructions indépendantes ont pu se recouvrir avec le reste du travail hôte, sans VM concurrente. Le témoin et le candidat utilisent successivement la même racine de comparaison. Les fichiers `produits.json` et `resultats.json` donnent les empreintes du passage d'origine. Les temps, défis, sorties de compilateur, positions et journaux peuvent différer. Exiger les contrôles métier à chaque reprise. Ne pas remplacer un résultat négatif par une comparaison d'empreintes.

The commands also serialize independent builds. Lock checks and independent builds overlapped other host work during measurement. VMs ran sequentially. Both builds used the same comparison root in succession. The JSON files describe this run. Timing, challenges, compiler outputs, addresses and logs can vary. Always require the semantic checks on a new run.

Le rejeu Q35 reprend [la recette 82574L](../v025-irq82574/reproduire.md). Les seules substitutions dans son lanceur concernent les deux commits et le chemin de rappel pour conserver et relire le reçu courant. Les contrôles des adresses du pilote et des origines restent obligatoires. Respecter le verrou partagé, les originaux inactifs en lecture seule et la copie unique par groupe, PK/KEK/db/dbx avant et après chaque boot, y compris sur erreur. Interrompre en cas d'écart. Vérifier retrait sous verrou, continuité des empreintes et libération. Ne jamais retirer le verrou d'un autre chantier. Conserver les journaux nécessaires, vérifier la reprise et les dépendances avant de retirer les intermédiaires.

The Q35 replay uses the 82574L recipe above. Only the two revisions and the callback path for preservation and review change. Driver site and origin checks remain mandatory. Use the shared lock, read-only inactive originals and one temporary copy per group, checking PK/KEK/db/dbx around every boot including failures. Stop on discrepancies. Verify removal under lock, hash continuity and release. Never remove another project's lock. Retain the necessary logs, verify recovery and dependencies before removing intermediates.
