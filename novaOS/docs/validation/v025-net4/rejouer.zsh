#!/bin/zsh
# SPDX-License-Identifier: MIT
# Laboratoire macOS autorisé exclusivement. Aucun chemin de support physique.
set -eu
set -o pipefail
umask 077
: "${TOP:?}" "${ID:?}" "${LAB:?}" "${LIM:?}" "${OEM:?}" "${RAPPORTS:?}"
[[ "$ID" =~ '^[a-zA-Z0-9][a-zA-Z0-9_-]*$' ]] || exit 1
export RUSTUP_TOOLCHAIN=stable GIT_NO_REPLACE_OBJECTS=1 GIT_NO_LAZY_FETCH=1 PYTHONDONTWRITEBYTECODE=1
cd -P .
R=$PWD/novaOS/docs/validation/v025-net4
(cd "$R" && shasum -a 256 -c SHA256SUMS)
t=$(cd "$TOP" && pwd -P)
[[ -d "$t/OS-build/NovaOS" && ! -L "$t/OS-build/NovaOS" ]] || exit 1
base=$t/OS-build/NovaOS/$ID
z=$base/evidence
for d in "$base" "$base-f" "$base-fg" "$base-f3" "$base-f2";do
    [[ ! -e "$d" && ! -L "$d" ]] || exit 2
done
mkdir "$base" "$z"
for group in f fg f3 f2;do
(
b=$base-$group
a=$z/$group
mkdir "$b" "$a";mkdir "$b/tmp" "$b/OS-build"
m=novaOS/docs/validation/v025-passif-cible
n=$m/resultats
g=novaOS/boot/passif-cible
E=novaOS/tests/efi_cooperation
V=novaOS/tests/vtd_natif
rev=94e14e64bf0b62ec223fc1f756bf7f4612f4725a
b=$(cd "$b" && pwd -P);a=$(cd "$a" && pwd -P);P=$(cd .. && pwd -P);S=$b/system;export TMPDIR="$b/tmp" NOVAOS_TMPDIR="$b/tmp" CARGO_NET_OFFLINE=true RUSTUP_AUTO_INSTALL=0 GIT_TERMINAL_PROMPT=0;unset CARGO_TARGET_DIR;export RUSTC="$(rustup which --toolchain stable rustc)" RUSTDOC="$(rustup which --toolchain stable rustdoc)";export PATH="$(dirname "$RUSTC"):/opt/homebrew/opt/llvm/bin:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin:$HOME/.cargo/bin";py=$(command -v python3);F=novaOS/tests/ethernet_pci
assemble(){ "$py" -B components/novacoreutils.py assemble --revision "$1" "$P/NovaCoreUtils" "$S" --novafs-repo "$P/NovaFS" --novasdk-repo "$P/NovaSDK" --novakernel-repo "$P/NovaKernel" --novadrivers-repo "$P/NovaDrivers" --novashell-repo "$P/NovaShell" --novanet-repo "$P/NovaNet" --novaauth-repo "$P/NovaAuth" --novakeystore-repo "$P/NovaKeyStore"; }
run(){ (cd "$S" && "$py" -B components/novacoreutils.py run -- "$@"); }
test "$(df -k "$b"|awk 'END{print $4}')" -ge 52428800
while read -r sha name; do
    case "$name" in
        python) exe=$LAB ;;
        limine-10.8.5.tar.xz) exe=$LIM ;;
        *) exe=$(command -v "$name") ;;
    esac
    [[ $(shasum -a 256 "$exe" | awk '{print $1}') = "$sha" ]] || exit 3
done <"$R/outils.sha256"

git diff --exit-code "$rev" -- 'components/*.lock.json'
Q=$b/OS-build/vtd-remise-materielle
mkdir "$Q"
assemble "$rev" >"$a/assemble" 2>&1
cp "$S/components/.novacoreutils.json" "$a/tech.json"
export CARGO_TARGET_DIR="$b/OS-build/cargo"
run sh "$V/chargeur.sh" "$LIM" "$Q/limine" >"$a/limine" 2>&1
profil=net4
if [[ $group == fg ]];then
src=$base-f;srca=$z/f
cmp "$a/tech.json" "$srca/tech.json"
for cible in x86_64-unknown-none aarch64-unknown-none-softfloat;do
 mkdir "$b/iso-$cible"
 for f in acteur.elf novaos;do cp "$src/iso-$cible/$f" "$b/iso-$cible/";cmp "$src/iso-$cible/$f" "$b/iso-$cible/$f";done
done
c=aarch64-unknown-none-softfloat/release
mkdir -p "$b/iso-cargo/$c"
cp "$src/iso-cargo/$c"/novaos{,.d} "$b/iso-cargo/$c/"
cp "$srca/build" "$a/build"
else
if [[ $group == f3 ]];then profil=net3;fi
if [[ $group == f2 ]];then profil=net2;fi
run "$py" -B "$F/construire_isolation.py" "--$profil" >"$a/build" 2>&1
fi
if [[ $group == f ]];then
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

fi
mode=campagne
if [[ $group == fg ]];then mode=campagne4g;fi
export CARGO_TARGET_DIR="$Q/cargo" NOVA_PROFIL_RETRAIT_Q35=isolation
test ! -e "$t/OS-worktrees/.qualification-utilitaires-exclusive.lock"
df -k .;test "$(df -k "$b"|awk 'END{print $4}')" -ge 41943040
mkdir "$a/q35"
rc=0
run "$LAB" -B "$V/isolation_q35.py" "$mode" >"$a/q35/run" 2>&1 || rc=$?
test ! -e "$Q/inactif/admission.fd"
cp "$Q"/retrait.json "$Q"/isolation/{controle.json,entrees.json,serie.log,qemu.log} "$a/q35/"
test ! -e "$t/OS-worktrees/.qualification-utilitaires-exclusive.lock"
test "$rc" = 0

export CARGO_TARGET_DIR="$Q/cargo" NOVA_PROFIL_RETRAIT_Q35=isolation
test ! -e "$t/OS-worktrees/.qualification-utilitaires-exclusive.lock"
df -k .;test "$(df -k "$b"|awk 'END{print $4}')" -ge 41943040
mkdir "$a/arm"
rc=0
run "$LAB" -B "$V/isolation_arm.py" "$mode" "$LIM" >"$a/arm/run" 2>&1 || rc=$?
test ! -e "$b/OS-build/iso-arm/admission.fd"
cp "$b/OS-build/iso-arm"/{controle.json,serie.log,qemu.log} "$a/arm/"
test ! -e "$t/OS-worktrees/.qualification-utilitaires-exclusive.lock"
test "$rc" = 0

for k in q35 arm;do
 isa=Ring3;test "$k" != arm || isa=EL0
 "$LAB" -B "$S/$V/tester_$profil.py" "$a/$k/serie.log" "$isa" >"$a/$k/contre"
 "$LAB" -B "$S/$V/tester_isolation.py" "$a/$k/serie.log" "$isa" >"$a/$k/negatifs"
done

)
done
"$LAB" -B "$R/preuves.py" "$z" >"$z/resultats.json"
echo "$z/resultats.json"
