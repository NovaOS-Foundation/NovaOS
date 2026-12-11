#!/bin/zsh
set -eu;set -o pipefail;umask 077
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
id=$1;sortie=$2;shift 2
cas=("$@");(( ${#cas} > 0 )) || exit 2
dest=$a/$sortie
controle;espace;date
mkdir "$dest"
[[ ! -e "$Q" && ! -L "$Q" && ! -e "$b/auxiliaires" && ! -L "$b/auxiliaires" ]]
if [[ ! -e "$S" ]];then mv "$b/composition-$id" "$S";fi
cmp "$a/provenance-$id.json" "$S/components/.novacoreutils.json"
(cd "$S";"$py" -B components/novacoreutils.py check;shasum -a 256 -c "$a/locks-$id") >"$dest/composition"
(cd "$b/iso-x86_64-unknown-none" && shasum -a 256 -c "$a/elf-$id/empreintes")
mkdir "$Q"
run sh "$V/chargeur.sh" "$LIM" "$Q/limine" >"$dest/limine" 2>&1
export CARGO_TARGET_DIR="$Q/cargo" NOVA_PROFIL_RETRAIT_Q35=isolation
cp "$V/oem_avis_q35.py" "$dest/oem_avis_q35.py"
cp "$0" "$dest/campagne.zsh"
shasum -a 256 "$dest"/{oem_avis_q35.py,campagne.zsh} "$I/env.zsh" "$S/$V"/{oem_q35,isolation_q35,foundation_q35,mesure_foundation,confinement_local}.py "$S/components/.novacoreutils.json" "$Q/limine/bin/BOOTX64.EFI" "$b/iso-x86_64-unknown-none"/{novaos,acteur.elf} >"$dest/fige"
"$LAB" -B -c "import ast,sys;ast.parse(open(sys.argv[1]).read())" "$dest/oem_avis_q35.py"
shasum -a 256 -c "$dest/fige" >"$dest/avant"
controle;rc=0
run "$LAB" -B "$dest/oem_avis_q35.py" campagne "${cas[@]}" >"$dest/run" 2>&1 || rc=$?
controle;test ! -e "$Q/inactif/admission.fd"
shasum -a 256 -c "$dest/fige" >"$dest/apres"
if [[ -f "$Q/retrait.json" ]];then cp "$Q/retrait.json" "$dest/";fi
for k in "${cas[@]}";do
 if [[ -d "$Q/$k" ]];then
 mkdir "$dest/$k"
 for f in entrees.json controle.json qemu.log serie.log stage/limine.conf;do
 if [[ -f "$Q/$k/$f" ]];then cp "$Q/$k/$f" "$dest/$k/";fi
 done
 fi
done
du -sk "$a" "$b";date;controle
tail -10 "$dest/run"|cut -c1-204
exit $rc
