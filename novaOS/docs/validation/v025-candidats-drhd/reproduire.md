# Recette · Reproduction · Darwin ARM64 et Rosetta x86_64

[Rapport FR](README.md) · [Report EN](README.en.md) · [Lecteur / Reader](relire.py)

## Relecture hors ligne / Offline verification

FR — Depuis la racine Foundation de NovaOS à cette remise. Le manifeste privé de 29 pièces lie les deux reçus, les neuf verrous, le premier écart, les deux traces finales et les contrôles de retrait. Les lignes `DRHD` sont classées par scénario puis unité. Les lots écartés ne conservent aucun résultat individuel utilisable.

EN — Start at the delivered NovaOS Foundation root. The private 29-file manifest binds both receipts, nine locks, first discrepancy, both final traces and cleanup evidence. Each `DRHD` row identifies a case and a unit. Discarded batches retain no usable individual result.

```zsh
set -eu
set -o pipefail
export GIT_NO_LAZY_FETCH=1 GIT_NO_REPLACE_OBJECTS=1 GIT_ALLOW_PROTOCOL=file
a="$(cd ../../.. && pwd -P)/OS-archives/v025-candidats-drhd-1312"
D=novaOS/docs/validation/v025-candidats-drhd
(cd "$a"; echo 'c39731c4e91809775500c91671109516d930ff56d7c662eb514ec6575a2e0b27  MANIFESTE'|shasum -c -;shasum -a 256 -c MANIFESTE >/dev/null)
shasum -a 256 -c "$a/verrous-final"
shasum -a 256 -c "$a/lecteurs.sha256"
shasum -a 256 -c "$a/sources.sha256"
for mode in arm64 x86_64;do
  /usr/bin/arch "-$mode" /usr/bin/python3 -B "$D/relire.py" "$a"|cmp - "$a/bilan-$mode"
done
git merge-base --is-ancestor 77806df9c38e8da7123489f4c8df041191646c52 HEAD
git -C ../NovaKernel merge-base --is-ancestor 1125e002c50faa0c605ce2cf6ac429963b076989 HEAD
```

## Reconstruction hôte / Host rebuild

FR — Les deux blocs suivants se suivent dans le même zsh depuis la racine. Utiliser les dépôts Foundation locaux, les outils vérifiés par [env.zsh](../v025-anneaux-invites/env.zsh) et les archives privées originales. Le contrôle historique des outils compare leurs empreintes. Seuls les en-têtes sont extraits de Limine. Aucune construction de PE ou utilisation de QEMU. Le seuil local de 50 Gio de la recette ménage la réserve de 30 Gio. Le pic observé sur le lot initial était de 1 789 240 Kio avec les deux assemblages.

EN — Run the next two blocks in one zsh session from the root with local Foundation repositories, the tools checked by [env.zsh](../v025-anneaux-invites/env.zsh) and the original private archives. The historical tool check compares hashes. Only headers are extracted from Limine. No PE build or QEMU use. The recipe checks 50 GiB free to preserve the 30 GiB reserve. The sampled initial peak with both assemblies was 1,789,240 KiB.

```zsh
set -eu
set -o pipefail
umask 077
t="$(cd ../../.. && pwd -P)"
export LOT="candidats-drhd-reproduction-$$"
export ARCHIVE="$t/OS-build/NovaOS/$LOT/preuves"
export LAB="$t/OS-worktrees/tmp/ovmf-net-outils-20261125/venv12/bin/python"
export LIM="$t/OS-archives/historique-worktrees-20261207/preuves-lancement-generique-elf/selection-privee-v_5rasw6/limine-10.8.5.tar.xz"
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
D=novaOS/docs/validation/v025-candidats-drhd
ref54=$t/OS-archives/v025-amovible-dynabook-1312
ref=$t/OS-archives/v025-candidats-drhd-1312
(cd "$ref54"; echo '7c7e2f097b68a0c36510b0b50ea36179ba3e46de5a4b66827f873ac64e9510aa  MANIFESTE' | shasum -c -; shasum -a 256 -c MANIFESTE >/dev/null)
X=novaOS/tests/candidats_drhd
R=novaOS/boot/dynabook-remise
A=novaOS/boot/preparation-a8
espace
[[ ! -e "$b" && ! -L "$b" ]]
mkdir -m 700 "$b" "$a" "$b/tmp" "$b/OS-build"
shasum -a 256 components/*.lock.json >"$a/verrous"
cmp "$a/verrous" "$ref/verrous"
cp "$ref/natif.sha256" "$a/natif.sha256"
```

FR — La base `ef69423e5c12129a6bea27b36faa87b80f893e30` a servi au premier écart. Reconstituer uniquement le candidat figé ci-dessous. L'assemblage restitue NovaKernel `1125e002c50faa0c605ce2cf6ac429963b076989`, NovaDrivers `af5747080584ada2f88130b2bdcec0f74b793dea` et NovaNet `bf3f5920e43b8e17a1a4924e844ef6739a362742`. La comparaison porte sur les lignes de résultat, sans dépendre des chemins temporaires intégrés aux binaires.

EN — The first discrepancy was measured from the baseline above. Only the pinned candidate needs rebuilding. Assembly restores the listed provider revisions. Compare result rows independently of temporary paths embedded in executables.

```zsh
set -eu
set -o pipefail
umask 077
espace
S="$b/candidat"
[[ ! -e "$S" && ! -L "$S" ]]
shasum -a 256 components/*.lock.json >"$a/verrous-final"
cmp "$a/verrous" "$a/verrous-final"
assemble 77806df9c38e8da7123489f4c8df041191646c52 "$S"
cp "$S/components/.novacoreutils.json" "$a/recu-final.json"
cmp "$a/recu-final.json" "$ref/recu-final.json"
(cd "$S";"$py" -B components/novacoreutils.py check;shasum -c "$a/verrous-final";shasum -c "$a/natif.sha256"; shasum -c "$ref54/sources.sha256" >/dev/null)
diff -ur "$S/$X" "$X"
shasum -a 256 "$X"/* "$R"/{inventaire.h,pages_boot.h,essai.c,essai_plan.h,diagnostiquer.inc,descriptions.h,prequalification.c,chemins.h,tables.h} "$A"/{parcours_natif_tests,decodeurs,ressources_natives,apertures}.rs >"$a/sources.sha256"
(cd "$S";shasum -c "$a/sources.sha256" >/dev/null)
d="$b/OS-build/recette"
espace
run "$py" -B "$X/qualifier_drhd.py" "$d" "$LIM" >"$b/tmp/recette.log"
for cpu in arm64 x86_64;do
  grep '^DRHD ' "$d/$cpu" >"$a/lignes-$cpu"
  cmp "$ref/lignes-$cpu" "$a/lignes-$cpu"
  grep '1 passed; 0 failed' "$d/$cpu"
done
cmp "$a/lignes-arm64" "$a/lignes-x86_64"
sed -n '1,11p' "$b/tmp/recette.log"
du -sk "$a" "$b"
df -k .
```

FR — Attendu par ISA, un test réussi, 33 filtrés, 35 passes dans le test. Comparer les lignes avec `lignes-arm64` et `lignes-x86_64`. Les programmes hôtes et journaux de construction sont temporaires. Après contrôle des preuves, des entrées, des dépendances et des fichiers ouverts, retirer uniquement le nouveau dossier de reproduction `$b`. Mesurer de nouveau le volume libre. Ne pas utiliser le script d'examen archivé pour un autre dossier.

EN — Expect one passing test, 33 filtered tests and 35 passes inside the selected test per ISA. Compare both sets of rows against the archived results. Host binaries and build logs are temporary. After checking evidence, inputs, dependencies and open files, remove only the fresh reproduction directory `$b`. Measure free space again. The archived cleanup check is specific to its original directory.
