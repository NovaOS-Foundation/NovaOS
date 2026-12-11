set -eu;set -o pipefail;umask 077
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
id=$1;rev=$(cat "$a/mesure-$id")
espace;controle;date
S="$b/composition-$id"
assemble "$rev" "$S" >"$a/assemble-$id" 2>&1 || { tail "$a/assemble-$id";exit 1; }
cp "$S/components/.novacoreutils.json" "$a/provenance-$id.json"
(cd "$S";"$py" -B components/novacoreutils.py check;shasum -a 256 -c "$a/locks-$id") >"$a/check-$id" 2>&1
controle
if [[ -d "$b/iso-x86_64-unknown-none" ]];then mv "$b/iso-x86_64-unknown-none" "$b/construction-avant-$id";fi
run "$py" -B "$F/construire_isolation.py" --oem >"$a/build-$id" 2>&1 || { controle;grep -A6 '^error' "$a/build-$id"|head -88;tail -9 "$a/build-$id"|cut -c1-189;exit 1; }
controle;du -sk "$b";date
mkdir "$a/elf-$id"
cp "$b/iso-x86_64-unknown-none"/{acteur.elf,novaos} "$a/elf-$id/"
(cd "$a/elf-$id" && shasum -a 256 acteur.elf novaos|tee empreintes)
