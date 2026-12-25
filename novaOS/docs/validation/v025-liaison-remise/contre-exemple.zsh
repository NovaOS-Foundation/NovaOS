# SPDX-License-Identifier: MIT
# Rejouer chaque contre-exemple dans un LOT neuf / Use a fresh LOT per case.
set -eu
set -o pipefail
umask 077
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
D=novaOS/docs/validation/v025-liaison-remise
case ${1:?} in
  drainage) ref=8e3e68077de3fdf9148062ab2b97613cd33781e0; motif='AVANT I219Tgp DrainageIrq controles=4 swflag=32'; detail='drainage IRQ en cours' ;;
  retrait) ref=7d78a9107718cfdfea18eb4331b6975024f6a605; motif='RETRAIT I219Tgp vues=11 journal='; detail='destination discordante au retrait' ;;
  *) exit 2 ;;
esac
[[ ! -e "$b" && ! -L "$b" && ! -e "$a" && ! -L "$a" ]]
mkdir "$b" "$a"
mkdir "$b/tmp" "$b/OS-build"
espace
git clone --local --no-hardlinks --no-checkout --no-tags --template= "$O" "$b/source"
git -C "$b/source" checkout --detach "$ref"
(cd "$b/source" && assemble "$ref" "$S") > "$a/assemblage"
cp "$S/components/.novacoreutils.json" "$a/recu.json"
run "$py" -B "$F/hotes.py" "$b/OS-build/host" >"$a/hotes" 2>&1
d="$b/sonde"
mkdir "$d"
cp -R "$S/novaOS" "$d/novaOS"
"$py" -B "$D/$1.py" "$d/$F/partage.rs"
diff -U0 "$S/$F/partage.rs" "$d/$F/partage.rs" >"$a/sonde.diff" || test $? = 1
for cpu in aarch64 x86_64;do
  mode=$cpu;test "$cpu" != aarch64 || mode=arm64
  dest=$b/OS-build/host/$cpu
  "$RUSTC" --edition=2024 --target "$cpu-apple-darwin" -Coverflow-checks=yes -O -L "$dest" --extern "vtd=$dest/libvtd.rlib" --extern "ethernet_v1=$dest/libethernet_v1.rlib" --extern "ethernet_pci=$dest/libethernet_pci.rlib" --cfg partage --test "$d/$F/validation.rs" -o "$d/avant-$cpu" >"$a/compiler-$cpu" 2>&1
  rc=0
  /usr/bin/arch "-$mode" "$d/avant-$cpu" --test-threads=1 --nocapture --exact fin_bail::partage::prise_sous_remise > "$a/avant-$cpu" 2>&1 || rc=$?
  grep -F "$motif" "$a/avant-$cpu"
  grep -F "$detail" "$a/avant-$cpu"
  test "$rc" = 101
done
espace
