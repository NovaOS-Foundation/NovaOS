#!/bin/zsh
# SPDX-License-Identifier: MIT
# Laboratoire macOS autorisé. Les deux inventaires privés sont des fichiers hors ligne.
set -eu
set -o pipefail
umask 077
: "${TOP:?}" "${ID:?}" "${LAB:?}" "${LIM:?}" "${OEM:?}" "${RAPPORTS:?}" "${PREUVES:?}"
[[ "$ID" = [a-zA-Z0-9]* && "$ID" != */* ]] || exit 1
export GIT_NO_REPLACE_OBJECTS=1 GIT_NO_LAZY_FETCH=1 PYTHONDONTWRITEBYTECODE=1
cd -P .
v=novaOS/docs/validation
R=$PWD/$v/v025-pcie-autonome
(cd "$R" && shasum -a 256 -c SHA256SUMS)
t=$(cd "$TOP" && pwd -P)
[[ -d "$t/OS-build/NovaOS" && ! -L "$t/OS-build/NovaOS" ]] || exit 1
b=$t/OS-build/NovaOS/$ID
a=$PREUVES
mkdir "$a"
mkdir "$b"
mkdir "$b/tmp" "$b/OS-build"
E=novaOS/tests/efi_cooperation
V=novaOS/tests/vtd_natif
m=$v/v025-passif-cible
n=$m/resultats
g=novaOS/boot/passif-cible
rev=c35e55964afb4134a7911ac7976cf64718d09d21
id=p4
b=$(cd "$b" && pwd -P);a=$(cd "$a" && pwd -P);P=$(cd .. && pwd -P);S=$b/system;export TMPDIR="$b/tmp" NOVAOS_TMPDIR="$b/tmp" CARGO_NET_OFFLINE=true RUSTUP_AUTO_INSTALL=0 GIT_TERMINAL_PROMPT=0;unset CARGO_TARGET_DIR;export RUSTC="$(rustup which --toolchain stable rustc)" RUSTDOC="$(rustup which --toolchain stable rustdoc)";export PATH="$(dirname "$RUSTC"):/opt/homebrew/opt/llvm/bin:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin:$HOME/.cargo/bin";py=$(command -v python3);F=novaOS/tests/ethernet_pci
assemble(){ "$py" -B components/novacoreutils.py assemble --revision "$1" "$P/NovaCoreUtils" "$S" --novafs-repo "$P/NovaFS" --novasdk-repo "$P/NovaSDK" --novakernel-repo "$P/NovaKernel" --novadrivers-repo "$P/NovaDrivers" --novashell-repo "$P/NovaShell" --novanet-repo "$P/NovaNet" --novaauth-repo "$P/NovaAuth" --novakeystore-repo "$P/NovaKeyStore"; }
run(){ (cd "$S" && "$py" -B components/novacoreutils.py run -- "$@"); }
test "$(df -k "$b"|awk 'END{print $4}')" -ge 52428800
export RUSTUP_TOOLCHAIN=stable CARGO_TARGET_DIR=$b/OS-build/cargo
while read -r sha name; do
    case "$name" in
        python) exe=$LAB ;;
        limine-10.8.5.tar.xz) exe=$LIM ;;
        *) exe=$(command -v "$name") ;;
    esac
    [[ $(shasum -a 256 "$exe" | awk '{print $1}') = "$sha" ]] || exit 3
done <"$R/outils.sha256"
git diff --exit-code "$rev" -- 'components/*.lock.json' "$E" "$V"
Q=$b/OS-build/vtd-remise-materielle
function controle2(){
  local lock=$t/OS-worktrees/.qualification-utilitaires-exclusive.lock
  [[ ! -e "$lock" && ! -L "$lock" ]] || return 81
  local pslist
  pslist=$(ps -axo comm) || return 82
  [[ -n "$pslist" ]] || return 82
  if print -r -- "$pslist"|grep -E 'qemu-system-|qemu-img';then return 83;fi
  df -k . >>"$a/espace";test "$(df -k .|awk 'END{print $4}')" -ge 52428800
}
function boot2(){
  local mode=$1 action=$2 d=$b/OS-build/suite_$1-$2 log=$a/run-$id-$1-$2 code=0
  controle2 || return $?
  run "$LAB" -B "$E/suite.py" "$mode" "$action" >"$log" 2>&1 || code=$?
  controle2 || return $?
  test ! -e "$d/inactif/admission.fd" || return 84
  "$py" -B -c 'import json,sys;d=json.load(open(sys.argv[1]));assert d["original"]==d["original_final"] and d["retrait_sous_verrou"] and d["verrou"]["liberation"];print(len(d["passages"]), "passage(s), copie retirée, original et verrou vérifiés")' "$d/controle.json" || return 85
  if ((code));then tail -8 "$log";return "$code";fi
}

assemble "$rev" >"$a/assemble" 2>&1
cp "$S/components/.novacoreutils.json" "$a/tech.json"
for cpu in aarch64 x86_64;do
 isa=$cpu;test "$cpu" != aarch64 || isa=arm64
 for module in driver_resources physical_dma/tables;do
  nom=${module:t}-$cpu
  run "$RUSTC" --edition=2024 --target "$cpu-apple-darwin" -Coverflow-checks=yes --test "novaOS/kernel/src/hardware/$module.rs" -o "$b/$nom" >"$a/build-$nom" 2>&1
  /usr/bin/arch "-$isa" "$b/$nom" --test-threads=1 >"$a/$nom"
 done
done

mkdir "$Q"
run sh "$V/chargeur.sh" "$LIM" "$Q/limine" >"$a/limine" 2>&1
for mode in nvme ahci;do
    run "$py" -B "$E/suite.py" "$mode" construire >"$a/build-$mode" 2>&1
    for action in campagne matrice;do
        boot2 "$mode" "$action"
        "$py" -B "$R/conserver.py" "$b/OS-build" "$a" "suite_$mode-$action"
    done
done
"$py" -B "$R/relire.py" "$a" >"$a/mesures.json"
"$py" -B "$R/identites.py" "$a" >"$a/identites.json"
cmp "$R/mesures.json" "$a/mesures.json"
"$py" -B "$R/regression.py" "$a"
for mode in nvme ahci;do
 run "$py" -B "$E/voisins.py" "$mode" construire >"$a/ancien-$mode-build" 2>&1
 controle2
 run "$LAB" -B "$E/voisins.py" "$mode" executer >"$a/ancien-$mode-run" 2>&1
 controle2
 d=$b/OS-build/$mode-executer
 test ! -e "$d/inactif/admission.fd"
 mkdir "$a/$mode-executer"
 cp "$d/controle.json" "$a/$mode-executer/"
 cp "$b/OS-build/$mode.json" "$a/"
 for i in 0 1 2;do mkdir "$a/$mode-executer/$i";cp "$d/$i"/{trace,serie.log,qemu.log,unite.log,*.gz,*.json,*.voisin} "$a/$mode-executer/$i/";done
done
run "$py" -B "$F/construire_isolation.py" --net4 >"$a/build" 2>&1
profil=net4
controle2
export CARGO_TARGET_DIR="$Q/cargo" NOVA_PROFIL_RETRAIT_Q35=isolation
test ! -e "$t/OS-worktrees/.qualification-utilitaires-exclusive.lock"
df -k .
mkdir "$a/q35"
rc=0
run "$LAB" -B "$V/isolation_q35.py" campagne >"$a/q35/run" 2>&1 || rc=$?
test ! -e "$Q/inactif/admission.fd"
cp "$Q"/retrait.json "$Q"/isolation/{controle.json,entrees.json,serie.log,qemu.log} "$a/q35/"
test ! -e "$t/OS-worktrees/.qualification-utilitaires-exclusive.lock"
test "$rc" = 0

controle2
export CARGO_TARGET_DIR="$Q/cargo" NOVA_PROFIL_RETRAIT_Q35=isolation
test ! -e "$t/OS-worktrees/.qualification-utilitaires-exclusive.lock"
df -k .
mkdir "$a/arm"
rc=0
run "$LAB" -B "$V/isolation_arm.py" campagne "$LIM" >"$a/arm/run" 2>&1 || rc=$?
test ! -e "$b/OS-build/iso-arm/admission.fd"
cp "$b/OS-build/iso-arm"/{controle.json,serie.log,qemu.log} "$a/arm/"
test ! -e "$t/OS-worktrees/.qualification-utilitaires-exclusive.lock"
test "$rc" = 0

controle2
for k in q35 arm;do
 isa=Ring3;test "$k" != arm || isa=EL0
 "$LAB" -B "$S/$V/tester_$profil.py" "$a/$k/serie.log" "$isa" >"$a/$k/contre"
 "$LAB" -B "$S/$V/tester_isolation.py" "$a/$k/serie.log" "$isa" >"$a/$k/negatifs"
done

"$LAB" -B "$R/temoins.py" "$a" >"$a/temoins.json"
cmp "$R/temoins.json" "$a/temoins.json"
export CARGO_TARGET_DIR=$b/OS-build/cargo
(
for arch in aarch64 x86_64;do
 isa=$arch;test "$arch" != aarch64 || isa=arm64
 for nom in net2 auto_tests config_tests tcp_tests udp_tests socle;do
 src=novaOS/tests/ethernet_v1/$nom.rs;test $nom != net2 || src=$F/net2/mod.rs
 opts=();test "$nom" != auto_tests || opts=(--cfg ethernet_config --cfg ethernet_auto)
 run "$RUSTC" "$opts[@]" --edition=2024 --target "$arch-apple-darwin" -Coverflow-checks=yes --test "$src" -o "$b/$nom-$arch"
 /usr/bin/arch "-$isa" "$b/$nom-$arch" --test-threads=1 >"$a/$nom-$arch"
 done
done
) >"$a/extra.log" 2>&1
(
run "$py" -B "$F/hotes.py" "$b/OS-build/host"
for arch in aarch64 x86_64;do
 lib="$b/OS-build/host/$arch"
 run "$RUSTC" --edition=2024 --target "$arch-apple-darwin" --crate-type rlib --crate-name sonde "$g/sonde.rs" -o "$lib/libsonde.rlib"
 run "$RUSTC" --edition=2024 --target "$arch-apple-darwin" -Coverflow-checks=yes -L "$lib" --extern "sonde=$lib/libsonde.rlib" --extern "ethernet_v1=$lib/libethernet_v1.rlib" --extern "ethernet_pci=$lib/libethernet_pci.rlib" --test "$n/relecture.rs" -o "$lib/p25"
 isa=$arch;test "$arch" != aarch64 || isa=arm64
 /usr/bin/arch "-$isa" "$lib/p25" --test-threads=1
done
) >"$a/host.log" 2>&1
(
for arch in aarch64 x86_64;do
    lib="$b/OS-build/host/$arch"
    isa=$arch
    test "$arch" != aarch64 || isa=arm64
    run "$RUSTC" --edition=2024 --target "$arch-apple-darwin" -Coverflow-checks=yes -L "$lib" --extern "ethernet_v1=$lib/libethernet_v1.rlib" --extern "ethernet_pci=$lib/libethernet_pci.rlib" --test novaOS/docs/validation/v025-transfert-uefi/remise.rs -o "$lib/remise"
    /usr/bin/arch "-$isa" "$lib/remise" --test-threads=1 >"$a/remise-$arch"
    run "$RUSTC" --edition=2024 --target "$arch-apple-darwin" -Coverflow-checks=yes --test novaOS/boot/diagnostic-5u/lib.rs -o "$lib/unite"
    /usr/bin/arch "-$isa" "$lib/unite" --test-threads=1 >"$a/unite-$arch"
done
) >"$a/autres.log" 2>&1
(
O=$PWD
run "$py" -B "$F/relire_dmar_prive.py" "$OEM" "$b/OS-build/host" >"$a/dmar" 2>&1 || exit 11
run "$py" -B "$F/trajets.py" "$RAPPORTS" "$b/OS-build/host" >"$a/trajets.json" 2>"$a/trajets.err" || exit 12
cmp "$a/trajets.json" "${m%/*}/v025-trajets/trajets.json" || exit 13
(cd "$S" && PATH="/usr/bin:$PATH" "$py" -B components/check_sdk_registry.py "$O") >"$a/abi" 2>&1 || exit 14
mkdir "$b/gates"
"$py" -B components/test_successor_chain.py "$P/NovaKernel" "$P/NovaDrivers" "$b/gates" >"$a/chaine" 2>&1 || exit 15
"$py" -B components/test_novacoreutils.py "$P/NovaCoreUtils" "$b/gates" --novafs "$P/NovaFS" --novasdk "$P/NovaSDK" --novakernel "$P/NovaKernel" --novadrivers "$P/NovaDrivers" --novashell "$P/NovaShell" --novanet "$P/NovaNet" --novaauth "$P/NovaAuth" --novakeystore "$P/NovaKeyStore" >"$a/communs" 2>&1 || exit 16

) >"$a/gates.log" 2>&1

controle2
echo "$a"
