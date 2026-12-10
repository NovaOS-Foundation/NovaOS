#!/bin/zsh
# SPDX-License-Identifier: MIT
# Depuis NovaOS. Deux entrées privées déjà archivées. Aucune VM.
set -eu
set -o pipefail
umask 077
cd -P .
t=$(cd ../../.. && pwd -P)
Y=novaOS/docs/validation/v025-raccord-famille
F=novaOS/tests/ethernet_pci
: ${LOT:?} ${ARCHIVE:?} ${OEM:?} ${RAPPORTS:?}
[[ $LOT != *[^a-zA-Z0-9_-]* && $ARCHIVE == /* && $OEM == /* && $RAPPORTS == /* ]]
b="$t/OS-build/NovaOS/$LOT"
a=$ARCHIVE
espace(){ df -k "$t"; test "$(df -k "$t"|awk 'END{print $4}')" -ge 52428800; }
espace
mkdir "$b" "$a"
mkdir "$b/tmp" "$b/OS-build"
export GIT_ALLOW_PROTOCOL=file
P=$(cd .. && pwd -P)
export CARGO_NET_OFFLINE=true RUSTUP_AUTO_INSTALL=0 RUSTUP_TOOLCHAIN=stable GIT_TERMINAL_PROMPT=0 PYTHONDONTWRITEBYTECODE=1 GIT_NO_REPLACE_OBJECTS=1 GIT_NO_LAZY_FETCH=1
py=/opt/homebrew/bin/python3
assemble(){ "$py" -B components/novacoreutils.py assemble --revision "$1" "$P/NovaCoreUtils" "$2" --novafs-repo "$P/NovaFS" --novasdk-repo "$P/NovaSDK" --novakernel-repo "$P/NovaKernel" --novadrivers-repo "$P/NovaDrivers" --novashell-repo "$P/NovaShell" --novanet-repo "$P/NovaNet" --novaauth-repo "$P/NovaAuth" --novakeystore-repo "$P/NovaKeyStore"; }
export TMPDIR="$b/tmp" NOVAOS_TMPDIR="$b/tmp" CARGO_TARGET_DIR="$b/OS-build/cargo" RUSTC="$(rustup which --toolchain stable rustc)" RUSTDOC="$(rustup which --toolchain stable rustdoc)"
export PATH="$(dirname "$RUSTC"):/opt/homebrew/opt/llvm/bin:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin:$HOME/.cargo/bin"
run(){ (cd "$S" && "$py" -B components/novacoreutils.py run -- "$@"); }


O=$PWD
git clone --local --no-hardlinks --no-checkout . "$b/ancien"
test ! -e "$b/ancien/.git/objects/info/alternates"
for paire in base:fb8bad276c91077371eb95243d60472b31955efa temoin:6134e31c675f7dfc8c393331bbb31b950d114885 system:0c80b211615222116a5166f19c37e13131211db0;do
 n=${paire%:*}; r=${paire#*:}
 espace >>"$a/espace"
 (cd "$b/ancien";git checkout -q --detach "$r";assemble "$r" "$b/$n") >"$a/assemble-$n" 2>&1
done
O=$PWD
regression(){
 local S=$1 nom=$2
 shift 2
 run "$py" -B "$O/$Y/construire_invite.py" "$b/$nom.elf" "$@" >"$a/reg-$nom" 2>&1
}
for paire in avant:4e57431d890a75e91b6e2ca2d736c05ecbdc739e introduction:b2f30dcf5c37de29fca37745488861fda865c1ee;do
 n=${paire%:*}; r=${paire#*:}
 (cd "$b/ancien";git checkout -q --detach "$r";assemble "$r" "$b/$n") >"$a/assemble-$n" 2>&1
 if [[ "$n" = avant ]];then regression "$b/$n" "$n";else regression "$b/$n" "$n" --attendre-e0432;fi
done
comparer(){
 local provenance=$1 label=$2
 local racine=$b/comparaison
 mkdir -p "$racine"
 test ! -e "$racine/system"
 mv "$provenance" "$racine/system"
 local S=$racine/system
 local rc=0
 run "$py" -B novaOS/tests/vtd_natif/qualifier_froid.py >"$a/build-$label" 2>&1 || rc=$?
 mv "$racine/system" "$provenance"
 mv "$racine" "$b/$label"
 return "$rc"
}
comparer "$b/temoin" corrigeBuild
comparer "$b/system" candidatBuild
"$py" -B "$Y/produits.py" "$b" >"$a/produits.json"
S=$b/system
regression "$b/base" base --attendre-e0432
regression "$b/temoin" temoin
regression "$b/system" system
host=$b/OS-build/host
{ date; uname -sm; sw_vers; "$RUSTC" -Vv; "$py" -V; shasum -a 256 "$RUSTC" "$py"; } >"$a/outils"
cp "$S/components/.novacoreutils.json" "$a/tech.json"
cp "$b/base/components/.novacoreutils.json" "$a/base.json"
for d in "$b/base" "$b/temoin" "$S";do
 (cd "$d" && "$py" -B components/novacoreutils.py check) >>"$a/entrees" 2>&1
done
"$py" -B "$Y/identite_lot.py" "$b" >"$a/identite.json"
espace >>"$a/espace"
run "$py" -B "$F/hotes.py" "$host" >"$a/host.log" 2>&1
for cpu in aarch64 x86_64;do
 isa=$cpu;test "$cpu" != aarch64 || isa=arm64
 exe="$host/$cpu/validation"
 /usr/bin/arch "-$isa" "$exe" --test-threads=1 --nocapture --exact fin_bail::partage::programmation_sous_bail >"$a/anneaux-$cpu" 2>&1
 shasum -a 256 "$exe"|awk '{print $1}' >"$a/exe-$cpu"
 /usr/bin/arch "-$isa" "$exe" --test-threads=1 --nocapture --exact fin_bail::partage::restitution_courte >"$a/court-$cpu" 2>&1
 { cat "$a/exe-$cpu"; /usr/bin/arch "-$isa" "$exe" --test-threads=1 --nocapture --exact fin_bail::partage::bilan_par_famille_et_reemploi fin_bail::partage::deux_profils_six_hauteurs_et_quarantaines; } >"$a/files-$cpu" 2>&1
done
run "$py" -B "$F/relire_dmar_prive.py" "$OEM" "$host" >"$a/dmar" 2>&1
run "$py" -B "$F/trajets.py" "$RAPPORTS" "$host" >"$a/trajets.json" 2>"$a/trajets.err"
cmp "$S/novaOS/docs/validation/v025-trajets/trajets.json" "$a/trajets.json"
(cd "$S" && PATH="/usr/bin:$PATH" "$py" -B components/check_sdk_registry.py "$O") >"$a/abi" 2>&1
(cd "$S" && "$py" -B components/test_successor_chain.py "$P/NovaKernel" "$P/NovaDrivers" "$b/tmp") >"$a/chaine" 2>&1
# Le pair hôte NV25 importe aussi modele.rs.
mkdir "$b/OS-build/nv25"
for cpu in aarch64 x86_64;do
 espace >>"$a/espace"
 run /bin/bash "$F/nv25/qualifier.sh" "$b/OS-build/nv25/$cpu" "$cpu" >"$a/nv25-$cpu" 2>&1
done
run "$py" -B "$F/nv25/relire_lot.py" "$a/nv25.zip" --depuis "$b/OS-build/nv25" >"$a/nv25" 2>&1
export PYTHONPATH="$S/novaOS/tests/ethernet_v1"
"$py" -B "$Y/relire_lot.py" "$a" >"$a/resultats.json"
(cd "$S"; "$py" -B components/novacoreutils.py check) >"$a/check" 2>&1
espace >>"$a/espace"

(cd "$a";shasum -a 256 identite.json produits.json resultats.json nv25.zip)
