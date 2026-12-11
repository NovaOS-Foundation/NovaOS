# Détention OEM · Reproduction / Reproduction guide

11 décembre 2026 · [FR](README.md) · [EN](README.en.md)

## Contrôle hors ligne / Offline checks

Depuis la racine Foundation de NovaOS, avec NovaKernel voisin, Python non optimisé et les deux archives privées en lecture seule. Définir `PREUVES` vers `OS-archives/v025-detention-1211`, `ANTERIEUR` vers `OS-archives/v025-actif-1211` et `LAB` vers l’interpréteur Python qualifié. Les chemins doivent être absolus. Ces commandes ne lancent aucune VM.

Run at the Foundation NovaOS root with the adjacent NovaKernel repository and unoptimized Python. Use absolute paths for the read-only evidence directories and the qualified laboratory interpreter. The following commands do not start a VM.

```zsh
set -eu
set -o pipefail
export PYTHONDONTWRITEBYTECODE=1 GIT_NO_LAZY_FETCH=1 GIT_NO_REPLACE_OBJECTS=1
: ${PREUVES:?} ${ANTERIEUR:?} ${LAB:?}
V=novaOS/docs/validation
D=$V/v025-detention-oem
(cd "$D"; shasum -a 256 -c SHA256SUMS)
(cd "$PREUVES"; shasum -a 256 -c FIN.sha256; shasum -a 256 -c MANIFESTE)
python3 -B "$D/verifier.py" "$PREUVES" | cmp - "$D/resultats.json"
python3 -B "$D/mesurer.py" "$PREUVES" | cmp - "$D/invites.json"
python3 -B "$V/v025-reservation-oem/elf.py" "$PREUVES" | cmp - "$D/produits.json"
python3 -B "$V/v025-reception-elf/analyser.py" "$PREUVES/corrigeBuild" \
  "$PREUVES/candidatBuild" "$D/produits.json" | cmp - "$PREUVES/segments.json"
PYTHONPATH="$V/v025-reception-elf" python3 -B "$PREUVES/arm.py" "$PREUVES" ../NovaKernel | cmp - "$PREUVES/localisations.json"
PYTHONPATH="$V/v025-reception-elf" python3 -B "$PREUVES/arm-net4.py" "$PREUVES" ../NovaKernel "$ANTERIEUR" | cmp - "$PREUVES/lignes-net4.json"
"$LAB" -B "$PREUVES/lecture.py" "$PREUVES" | cmp - "$PREUVES/temoin82574/resultats.json"
"$LAB" -B "$V/v025-lot-actif/recus.py" "$PREUVES" "$PREUVES/reprise" | cmp - "$D/net4.json"
PYTHONPATH="$V/v025-reception-elf" "$LAB" -B "$PREUVES/comparer-actif.py" "$PREUVES" "$ANTERIEUR" | cmp - "$PREUVES/segments-net4-verifies.json"
```

## Essais hôtes / Host tests

À partir du dépôt NovaOS, fournir les outils locaux de [la recette antérieure](../v025-lot-actif/reproduire.md). Utiliser un identifiant neuf, un répertoire privé neuf et le volume OS-build. Conserver au moins 30 Gio disponibles pendant toute la campagne. Aucune commande ne doit réutiliser les sorties archivées pour écrire.

Use fresh paths for all output, the existing offline toolchain and the previous recipe’s inputs. Keep at least 30 GiB free. Never direct output to an existing evidence directory.

```zsh
set -eu
set -o pipefail
umask 077
cd -P .
: ${LOT:?} ${ARCHIVE:?} ${LAB:?} ${LIM:?}
export LOT ARCHIVE LAB LIM GIT_ALLOW_PROTOCOL=file
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
[[ ! -e "$b" && ! -L "$b" && ! -e "$a" && ! -L "$a" ]]
espace
mkdir "$a" "$b"
mkdir "$b/tmp" "$b/OS-build"
assemble bdbe260888219a49b7abcd0253e05e34c3985df9 "$S" >"$a/assemble"
(cd "$S"; "$py" -B components/novacoreutils.py check)
run "$py" -B "$V/reservation.py" "$b/OS-build/reservations" >"$a/reservations" 2>&1
grep 'test result:' "$a/reservations"
grep 'OEM detenu' "$a/reservations"
```

Les commandes exhaustives du banc d’origine sont conservées dans `qualifier.zsh` et `construire.zsh`. La recette hôte ci-dessus permet de rejouer le critère sans pièces matérielles privées. Les contrôles DMAR et des trajets exigent les archives privées originales. Les tests de chaîne utilisent `components/test_successor_chain.py` sur des clones locaux jetables. Le dossier `hotes-exacts` contient les deux exécutables Darwin. Leurs empreintes sont vérifiées dans le journal d’origine.

The exact original launchers are archived. The host recipe above exercises the criterion without private hardware records. DMAR and path checks require those records. The successor tests run in disposable local clones. The two Darwin executables in `hotes-exacts` are checked against the original log.

## Produits et invités / Products and guests

Le témoin puis le candidat occupent successivement `OS-build/NovaOS/detention-v025-1211/comparaison/system` pour `qualifier_froid.py`. Les deux arborescences conservées dans l’archive contiennent uniquement les six ELF et cinq dérivés de chaque version. Les acteurs et produits NET4 sont distincts et utilisent le même chemin que le témoin NET4 antérieur, `finprog-v025-1211-net4`. Une nouvelle construction reste une nouvelle mesure tant que ses empreintes ne concordent pas.

The reference and candidate use the same build path successively. Only six raw ELF files and five derived files per version are retained from these two builds. NET4 has separate actors and products and reuses the earlier NET4 path. Rebuilt products must be treated as new until their hashes match.

Pour une reproduction intégrale, consulter les scripts privés figés `construire-2.zsh`, `verification.zsh`, `suite.zsh`, `net4.zsh`, `rejeu.zsh` et `smp.zsh`. Ils supposent les répertoires de travail du banc d’origine, les mêmes outils et un stockage temporaire neuf. Ne les exécuter que dans les conditions de verrou exclusif et de contrôle des magasins inactifs prévues par le projet. Ne jamais modifier les scripts en cours d’exécution. Conserver une nouvelle série séparément. Les temporisations et les adresses ne sont pas des références binaires.

For a full replay inspect the frozen launchers listed above. They assume the original build paths, a fresh output location, the same tools, exclusive QEMU locking and inactive firmware checks. Keep each run separate and never edit active scripts. Timing and allocation addresses are observations of a run.

La première séquence s’est arrêtée après validation des deux séries NET4. Le lecteur `comparer-2.py` supposait le nom historique `net4-produits`. Le témoin retenu utilise `produits`. Le fichier `comparer-actif.py` ne change que ce chemin. Pour reproduire la réception, séparer la construction et l’archivage des ELF, les deux démarrages NET4 puis la comparaison corrigée suivie des profils 82574L et smp-test. Ne pas rejouer le chemin erroné. Les entrées initiales et la première sortie vide restent conservées.

The first sequence stopped after both NET4 logs passed. The previous comparison script expected `net4-produits` while the selected reference uses `produits`. Only this lookup changed. Reproduce the build and ELF archive, both NET4 boots, the corrected comparison and then the 82574L and smp-test profiles. Skip the obsolete lookup. Original inputs and the initial empty output are retained.
