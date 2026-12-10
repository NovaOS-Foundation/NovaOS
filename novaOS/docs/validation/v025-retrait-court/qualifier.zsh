#!/bin/zsh
# SPDX-License-Identifier: MIT
# Depuis NovaOS. Deux entrées privées déjà archivées. Aucune VM.
set -eu
set -o pipefail
umask 077
cd -P .
t=$(cd ../../.. && pwd -P)
J=novaOS/docs/validation/v025-retrait-court
F=novaOS/tests/ethernet_pci
: ${LOT:?} ${ARCHIVE:?} ${OEM:?} ${RAPPORTS:?}
[[ $LOT != *[^a-zA-Z0-9_-]* && $ARCHIVE == /* && $OEM == /* && $RAPPORTS == /* ]]
b="$t/OS-build/NovaOS/$LOT"
a=$ARCHIVE
espace(){ df -k "$t"; test "$(df -k "$t"|awk 'END{print $4}')" -ge 41943040; }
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

base=4b307a6948dae42571501a4c2dffb51823e51c05
rev=090d901398551bf3b6d3c37ad272154c11c22d5b
S=$b/system
host=$b/OS-build/host
{ date; uname -sm; sw_vers; "$RUSTC" -Vv; "$py" -V; shasum -a 256 "$RUSTC" "$py"; } >"$a/outils"
# L’assembleur vérifie aussi le verrou sur disque. Isoler la révision témoin.
git clone --local --no-hardlinks --no-checkout . "$b/ancien"
test ! -e "$b/ancien/.git/objects/info/alternates"
(cd "$b/ancien" && git checkout --detach "$base" && assemble "$base" "$b/base") >"$a/base.log" 2>&1
assemble "$rev" "$S" >"$a/assemble" 2>&1
cp "$S/components/.novacoreutils.json" "$a/tech.json"
cp "$b/base/components/.novacoreutils.json" "$a/base.json"
for d in "$b/base" "$S";do
 (cd "$d" && "$py" -B components/novacoreutils.py check) >>"$a/entrees" 2>&1
done
"$py" -B "$J/identite.py" "$b/base" "$S" >"$a/identite.json"
espace >>"$a/espace"
run "$py" -B "$F/hotes.py" "$host" >"$a/host.log" 2>&1
for cpu in aarch64 x86_64;do
 isa=$cpu;test "$cpu" != aarch64 || isa=arm64
 exe="$host/$cpu/validation"
 shasum -a 256 "$exe"|awk '{print $1}' >"$a/exe-$cpu"
 /usr/bin/arch "-$isa" "$exe" --test-threads=1 --nocapture --exact fin_bail::partage::restitution_courte >"$a/court-$cpu" 2>&1
 { cat "$a/exe-$cpu"; /usr/bin/arch "-$isa" "$exe" --test-threads=1 --nocapture --exact fin_bail::partage::bilan_par_famille_et_reemploi fin_bail::partage::deux_profils_six_hauteurs_et_quarantaines; } >"$a/files-$cpu" 2>&1
done
run "$py" -B "$F/relire_dmar_prive.py" "$OEM" "$host" >"$a/dmar" 2>&1
run "$py" -B "$F/trajets.py" "$RAPPORTS" "$host" >"$a/trajets.json" 2>"$a/trajets.err"
cmp "$S/novaOS/docs/validation/v025-trajets/trajets.json" "$a/trajets.json"
(cd "$S" && "$py" -B components/test_successor_chain.py "$P/NovaKernel" "$P/NovaDrivers" "$b/tmp") >"$a/chaine" 2>&1
# Le pair hôte NV25 importe aussi modele.rs.
mkdir "$b/OS-build/nv25"
for cpu in aarch64 x86_64;do
 espace >>"$a/espace"
 run /bin/bash "$F/nv25/qualifier.sh" "$b/OS-build/nv25/$cpu" "$cpu" >"$a/nv25-$cpu" 2>&1
done
run "$py" -B "$F/nv25/relire_lot.py" "$a/nv25.zip" --depuis "$b/OS-build/nv25" >"$a/nv25" 2>&1
export PYTHONPATH="$S/novaOS/tests/ethernet_v1"
"$py" -B "$J/relire.py" "$a" >"$a/resultats.json"
(cd "$S"; "$py" -B components/novacoreutils.py check) >"$a/check" 2>&1
espace >>"$a/espace"
