# SPDX-License-Identifier: MIT
# Comparaison optionnelle hors VM depuis le checkout documentaire. Aucun changement de branche.
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
racine=$b
base=b0077a6557794f903c1c1323864e31c6615c4744
test ! -e "$racine"
test ! -e "$racine-s-origine"
mkdir "$racine" "$racine/tmp"
espace
git clone --local --no-hardlinks --no-checkout . "$racine/ancien"
(cd "$racine/ancien";git checkout -q --detach "$base";assemble "$base" "$racine/base")
assemble "$rev" "$racine/candidat"
for nom in base candidat;do
 label=candidatBuild;test "$nom" != base || label=corrigeBuild
 espace
 mkdir "$racine/comparaison"
 S=$racine/comparaison/system
 mv "$racine/$nom" "$S"
 run "$py" -B "$V/qualifier_froid.py" >"$z/build-$label" 2>&1
 mv "$S" "$racine/$nom"
 mv "$racine/comparaison" "$racine/$label"
done
test ! -e "$racine-s"
mkdir "$racine-s" "$racine-s/tmp" "$racine-s/OS-build" "$z/origine"
mv "$racine/base" "$racine-s/system"
cp "$racine-s/system/components/.novacoreutils.json" "$z/origine/tech.json"
LOT="$LOT-s" ARCHIVE="$z/origine" zsh "$I/temoins.zsh"
mv "$racine-s/system" "$racine/base"
mv "$racine-s" "$racine-s-origine"
"$py" -B "$I/comparer.py" "$racine" "$z"
