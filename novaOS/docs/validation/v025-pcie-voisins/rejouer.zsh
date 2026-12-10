#!/bin/zsh
# SPDX-License-Identifier: MIT
# Laboratoire macOS autorisé exclusivement. Aucun chemin de support physique.
set -eu
set -o pipefail
umask 077
: "${TOP:?}" "${ID:?}" "${LAB:?}" "${LIM:?}" "${OEM:?}" "${RAPPORTS:?}" "${OLD:?}"
[[ "$ID" = [a-zA-Z0-9]* && "$ID" != */* ]] || exit 1
export GIT_NO_REPLACE_OBJECTS=1 GIT_NO_LAZY_FETCH=1 PYTHONDONTWRITEBYTECODE=1
cd -P .
R=$PWD/novaOS/docs/validation/v025-pcie-voisins
(cd "$R" && shasum -a 256 -c SHA256SUMS)
t=$(cd "$TOP" && pwd -P)
[[ -d "$t/OS-build/NovaOS" && ! -L "$t/OS-build/NovaOS" ]] || exit 1
b=$t/OS-build/NovaOS/$ID
a=$b/evidence
mkdir "$b"
mkdir "$a" "$b/tmp" "$b/OS-build"
m=novaOS/docs/validation/v025-passif-cible
n=$m/resultats
g=novaOS/boot/passif-cible
E=novaOS/tests/efi_cooperation
rev=5d59edbb383734e0dbf0fb5b153016843ba784a6
b=$(cd "$b" && pwd -P);a=$(cd "$a" && pwd -P);P=$(cd .. && pwd -P);S=$b/system;export TMPDIR="$b/tmp" NOVAOS_TMPDIR="$b/tmp" CARGO_NET_OFFLINE=true RUSTUP_AUTO_INSTALL=0 GIT_TERMINAL_PROMPT=0;unset CARGO_TARGET_DIR;export RUSTC="$(rustup which --toolchain stable rustc)" RUSTDOC="$(rustup which --toolchain stable rustdoc)";export PATH="$(dirname "$RUSTC"):/opt/homebrew/opt/llvm/bin:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin:$HOME/.cargo/bin";py=$(command -v python3);F=novaOS/tests/ethernet_pci
assemble(){ "$py" -B components/novacoreutils.py assemble --revision "$1" "$P/NovaCoreUtils" "$S" --novafs-repo "$P/NovaFS" --novasdk-repo "$P/NovaSDK" --novakernel-repo "$P/NovaKernel" --novadrivers-repo "$P/NovaDrivers" --novashell-repo "$P/NovaShell" --novanet-repo "$P/NovaNet" --novaauth-repo "$P/NovaAuth" --novakeystore-repo "$P/NovaKeyStore"; }
run(){ (cd "$S" && "$py" -B components/novacoreutils.py run -- "$@"); }
test "$(df -k "$b"|awk 'END{print $4}')" -ge 52428800
assemble "$rev" >"$a/assemble"
cp "$S/components/.novacoreutils.json" "$a/tech.json"
Q=$b/OS-build/vtd-remise-materielle
export CARGO_TARGET_DIR=$b/OS-build/cargo
mkdir "$Q"
run sh novaOS/tests/vtd_natif/chargeur.sh "$LIM" "$Q/limine" >"$a/limine" 2>&1
collecter(){
    local dossier=$1 nombre=$2 i
    test ! -e "$t/OS-worktrees/.qualification-utilitaires-exclusive.lock"
    test ! -e "$b/OS-build/$dossier/inactif/admission.fd"
    mkdir "$a/$dossier"
    cp "$b/OS-build/$dossier/controle.json" "$a/$dossier/"
    for ((i=0;i<nombre;i++)); do
        mkdir "$a/$dossier/$i"
        cp "$b/OS-build/$dossier/$i"/{trace,serie.log,qemu.log,unite.log,*.gz} "$a/$dossier/$i/"
        if [[ "$dossier" != garde ]]; then
            cp "$b/OS-build/$dossier/$i"/{*.json,*.voisin} "$a/$dossier/$i/"
        fi
    done
}

for mode in nvme ahci; do
    run "$py" -B "$E/voisins.py" "$mode" construire >"$a/build-$mode" 2>&1
    cp "$b/OS-build/$mode.json" "$a/"
    run "$LAB" -B "$E/voisins.py" "$mode" executer >"$a/$mode-executer.log" 2>&1
    collecter "$mode-executer" 3
    run "$LAB" -B "$E/voisins.py" "$mode" matrice >"$a/$mode-matrice.log" 2>&1
    collecter "$mode-matrice" 5
done
run "$py" -B "$E/garde.py" construire >"$a/build" 2>&1
cp "$b/OS-build/garde.json" "$a/"
run "$LAB" -B "$E/garde.py" executer >"$a/garde-run" 2>&1
collecter garde 7
run "$py" -B "$E/retrait.py" construire >"$a/ancien-build" 2>&1
run "$LAB" -B "$E/retrait.py" executer >"$a/efi-run" 2>&1
cp "$b/OS-build/double.json" "$a/"
test ! -e "$t/OS-worktrees/.qualification-utilitaires-exclusive.lock"
test ! -e "$b/OS-build/double/inactif/admission.fd"
mkdir "$a/double"
cp "$b/OS-build/double/controle.json" "$a/double/"
for ((i=0;i<15;i++)); do
    mkdir "$a/double/$i"
    cp "$b/OS-build/double/$i"/{trace,serie.log,qemu.log} "$a/double/$i/"
done
(for cpu in aarch64 x86_64;do run "$RUSTC" --edition=2024 --target "$cpu-apple-darwin" -Coverflow-checks=yes --test novaOS/kernel/src/hardware/physical_dma/tables.rs -o "$b/test-$cpu";"$b/test-$cpu";done) >"$a/tables" 2>&1
run "$py" -B "$F/hotes.py" "$b/OS-build/host" >"$a/host" 2>&1
for arch in aarch64 x86_64;do
 lib="$b/OS-build/host/$arch"
 run "$RUSTC" --edition=2024 --target "$arch-apple-darwin" --crate-type rlib --crate-name sonde "$g/sonde.rs" -o "$lib/libsonde.rlib"
 run "$RUSTC" --edition=2024 --target "$arch-apple-darwin" -Coverflow-checks=yes -L "$lib" --extern "sonde=$lib/libsonde.rlib" --extern "ethernet_v1=$lib/libethernet_v1.rlib" --extern "ethernet_pci=$lib/libethernet_pci.rlib" --test "$n/relecture.rs" -o "$lib/p25"
 isa=$arch;test "$arch" != aarch64 || isa=arm64
 /usr/bin/arch "-$isa" "$lib/p25" --test-threads=1
done
for arch in aarch64 x86_64;do
    lib="$b/OS-build/host/$arch"
    isa=$arch
    test "$arch" != aarch64 || isa=arm64
    run "$RUSTC" --edition=2024 --target "$arch-apple-darwin" -Coverflow-checks=yes -L "$lib" --extern "ethernet_v1=$lib/libethernet_v1.rlib" --extern "ethernet_pci=$lib/libethernet_pci.rlib" --test novaOS/docs/validation/v025-transfert-uefi/remise.rs -o "$lib/remise"
    /usr/bin/arch "-$isa" "$lib/remise" --test-threads=1 >"$a/remise-$arch"
    run "$RUSTC" --edition=2024 --target "$arch-apple-darwin" -Coverflow-checks=yes --test novaOS/boot/diagnostic-5u/lib.rs -o "$lib/unite"
    /usr/bin/arch "-$isa" "$lib/unite" --test-threads=1 >"$a/unite-$arch"
done
O=$PWD
run "$py" -B "$F/relire_dmar_prive.py" "$OEM" "$b/OS-build/host" >"$a/dmar" 2>&1 || exit 11
run "$py" -B "$F/trajets.py" "$RAPPORTS" "$b/OS-build/host" >"$a/trajets.json" 2>"$a/trajets.err" || exit 12
cmp "$a/trajets.json" "${m%/*}/v025-trajets/trajets.json" || exit 13
(cd "$S" && PATH="/usr/bin:$PATH" "$py" -B components/check_sdk_registry.py "$O") >"$a/abi" 2>&1 || exit 14
mkdir "$b/gates"
"$py" -B components/test_successor_chain.py "$P/NovaKernel" "$P/NovaDrivers" "$b/gates" >"$a/chaine" 2>&1 || exit 15
"$py" -B components/test_novacoreutils.py "$P/NovaCoreUtils" "$b/gates" --novafs "$P/NovaFS" --novasdk "$P/NovaSDK" --novakernel "$P/NovaKernel" --novadrivers "$P/NovaDrivers" --novashell "$P/NovaShell" --novanet "$P/NovaNet" --novaauth "$P/NovaAuth" --novakeystore "$P/NovaKeyStore" >"$a/communs" 2>&1 || exit 16
run "$py" -B "$F/construire_isolation.py" >"$a/tech-build" 2>&1
D=novaOS/tests/vtd_natif
Q="$b/OS-build/vtd-remise-materielle"
export CARGO_TARGET_DIR="$Q/cargo" NOVA_PROFIL_RETRAIT_Q35=isolation
test ! -e "$t/OS-worktrees/.qualification-utilitaires-exclusive.lock"
mkdir "$a/q35" "$a/arm"
run "$LAB" -B "$D/isolation_q35.py" campagne >"$a/q35/run" 2>&1 || exit 21
test ! -e "$t/OS-worktrees/.qualification-utilitaires-exclusive.lock"
test ! -e "$Q/inactif/admission.fd"
cp "$Q"/retrait.json "$Q"/isolation/{controle.json,entrees.json,serie.log,qemu.log} "$a/q35/"
"$LAB" -B "$S/$D/tester_isolation.py" "$a/q35/serie.log" >"$a/q35/negatifs" 2>&1 || exit 22
run "$LAB" -B "$D/isolation_arm.py" campagne "$LIM" >"$a/arm/run" 2>&1 || exit 23
test ! -e "$t/OS-worktrees/.qualification-utilitaires-exclusive.lock"
test ! -e "$b/OS-build/iso-arm/admission.fd"
cp "$b/OS-build/iso-arm"/{controle.json,serie.log,qemu.log} "$a/arm/"
"$LAB" -B "$S/$D/tester_isolation.py" "$a/arm/serie.log" EL0 >"$a/arm/negatifs" 2>&1 || exit 24
df -k .;du -sk "$b"
cat "$a"/{q35,arm}/negatifs
"$py" -B "$R/valider.py" "$a" >"$a/mesures.json"
"$py" -B "$R/invites.py" "$OLD" "$a" >"$a/isolation.json"
df -k .
du -sk "$b"
