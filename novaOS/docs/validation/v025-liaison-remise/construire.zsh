set -eu
set -o pipefail
umask 077
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
case ${1:?} in
  avant) src=$b/temoin; label=corrigeBuild ;;
  apres) src=$b/system; label=candidatBuild ;;
  *) exit 2 ;;
esac
racine=$b/comparaison
espace >>"$a/espace-$1"
[[ -d "$src" && ! -e "$racine" && ! -e "$b/$label" ]]
mkdir "$racine"
S=$racine/system
mv "$src" "$S"
rc=0
run "$py" -B novaOS/tests/vtd_natif/qualifier_froid.py >"$a/build-$1" 2>&1 || rc=$?
mv "$S" "$src"
mv "$racine" "$b/$label"
espace >>"$a/espace-$1"
exit "$rc"
