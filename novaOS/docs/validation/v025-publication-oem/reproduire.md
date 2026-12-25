# Reproduction hors matériel / Offline reproduction

Depuis la racine physique de NovaOS au commit documentaire, sur Darwin ARM64 avec Rosetta, les neuf fournisseurs locaux et la chaîne déjà qualifiée. Les recettes figent la révision mesurée et contrôlent les outils par [empreintes](../v025-pcie-autonome/outils.sha256). Utiliser des dossiers neufs, hors dépôt. Aucun téléchargement, aucune image de PC ni aucune opération sur un support physique. La publication conditionnelle OEM n'est exercée que dans le processus hôte de test.

From the physical path of the NovaOS checkout at the documentation commit, on Darwin ARM64 with Rosetta and the nine local stores. Use fresh directories outside the checkout. The recipes pin the measured commit and check the existing toolchain against the hashes above. No downloads, PC images or physical media. Conditional OEM publication runs only in the host test process.

| Entrée / Input | Valeur / Value |
|---|---|
| NovaOS témoin / baseline | `1ebf865143f28fcb5220ac5c9b9c66aec8b54f9d` |
| NovaKernel témoin / baseline | `dd632951787999f6e22e8fa43697f442184bf9d7` |
| NovaOS mesuré / measured | `59a6b165937af3fbe66654ea8c1fc71240ab8a7d` |
| NovaKernel mesuré / measured | `0ba3c14ae30ef643833912215eaeffddab92cc09` |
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
D=novaOS/docs/validation/v025-publication-oem
J=novaOS/docs/validation/v025-liaison-remise
(cd "$D"; shasum -a 256 -c SHA256SUMS)
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
espace
mkdir "$b" "$a"
mkdir "$b/tmp" "$b/OS-build"
controle
assemble 1ebf865143f28fcb5220ac5c9b9c66aec8b54f9d "$b/temoin" >"$a/assemblage-avant"
cp "$b/temoin/components/.novacoreutils.json" "$a/recu-avant.json"
zsh "$J/construire.zsh" avant
shasum -a 256 "$D/"*.zsh "$D/"*.py >"$a/fige"
zsh "$D/qualifier.zsh" >"$a/qualification" 2>&1
zsh "$J/passif.zsh"
zsh "$D/chaine.zsh"
controle
zsh "$D/invite.zsh" >"$a/campagne-net4" 2>&1
controle
shasum -a 256 -c "$a/fige"
zsh "$D/temoin.zsh" >"$a/campagne-temoin" 2>&1
controle
zsh "$J/construire.zsh" apres
shasum -a 256 -c "$a/fige"
"$py" -B novaOS/docs/validation/v025-reservation-oem/elf.py "$b" >"$a/produits.json"
"$LAB" -B "$D/relire.py" "$a" | cmp - "$a/temoin82574/resultats.json"
"$py" -B "$D/bilan.py" "$a" >"$a/resultats.json"
(cd "$D"; shasum -a 256 -c SHA256SUMS)
controle
```


## Interprétation et conservation

Recette séquentielle. Les validations hôtes et les relectures hors ligne indépendantes ont pu se chevaucher lors de la mesure. Aucune VM simultanée. Le contrôle `bilan.py` rapproche les deux reçus, les huit fournisseurs inchangés, les empreintes des journaux, les refus de compilation et les 24 observations de publication par ISA. Confronter les décisions et les soldes. Les horodatages, chemins, PID et empreintes des reconstructions peuvent varier. Les deux tests de chaînes de verrous retirent volontairement un objet dans chaque copie isolée. Les messages Git correspondants sont attendus uniquement avec le verdict final OK.

Conserver les reçus, les séries, les preuves des magasins inactifs et les contre-exemples hors du dépôt. Vérifier leurs SHA-256 et leur relecture avant de retirer les deux temporaires. Vérifier les lecteurs, les montages, les dépendances des images et les travaux suspendus. Préserver toute sortie incertaine. Ne jamais effacer le verrou d'un autre chantier.

## Interpretation and retention

The replay above is sequential. Independent host checks and offline readings could overlap during measurement. VMs never ran in parallel. The reader checks both assembly receipts, eight unchanged suppliers, log hashes, compiler rejections and 24 publication observations per ISA. Compare decisions and balances. Timestamps, paths, PIDs and rebuild hashes may vary. Each successor chain test removes one object in its isolated copy. The resulting Git diagnostics are expected only with a final OK.

Keep receipts, serial logs, inactive store evidence and counterexamples outside the repository. Verify hashes and readability before removing the two temporary directories. Check readers, mounts, image dependencies and suspended work. Keep uncertain outputs and never remove another job's lock.

## Comparaison des constructions et incidents / Build comparison and incidents

Les six produits sont construits sur les deux révisions. Seul `modele.elf` garde les mêmes segments chargés et octets contrôlés. Les produits Arm, x86, Q35, `live-admission-a8` et `photo-decodeurs` diffèrent. Aucune identité binaire déduite des sources communes. Les deux derniers profils ont été compilés sans démarrage. Sur les deux bases, `rust-objcopy` signale l'absence de `libLLVM.dylib`. La passe explicite `llvm-objcopy` et les vérifications de produits réussissent. Aucune installation. Deux essais de préparation antérieurs à la qualification ont omis successivement `topologie5i.rs` et `lecture_bornee.rs` dans une copie partielle. Les sources complètes ont été rétablies dans la copie de test. Seuls les résultats de l'assemblage contrôlé sont comptés.

Six products were built at both revisions. Only `modele.elf` has identical loaded segments and checked bytes. Arm, x86, Q35, `live-admission-a8` and `photo-decodeurs` differ. No binary equivalence is inferred from common sources. The last two profiles were built without booting them. On both revisions, `rust-objcopy` reported a missing `libLLVM.dylib`. Explicit `llvm-objcopy` processing and product verification succeeded. Nothing was installed. Two early partial-copy checks lacked `topologie5i.rs` and then `lecture_bornee.rs`. The test copy was completed. Only the controlled assembly counts for qualification.
