#!/bin/zsh
# SPDX-License-Identifier: MIT
# Laboratoire macOS autorisé exclusivement. Aucun chemin de support physique.
set -eu
set -o pipefail
umask 077
: "${TOP:?}" "${ID:?}" "${LAB:?}" "${LIM:?}" "${OEM:?}" "${RAPPORTS:?}"
[[ "$ID" =~ '^[a-zA-Z0-9][a-zA-Z0-9_-]*$' ]] || exit 1
export GIT_NO_REPLACE_OBJECTS=1 GIT_NO_LAZY_FETCH=1 PYTHONDONTWRITEBYTECODE=1
cd -P .
R=$PWD/novaOS/docs/validation/v025-net3
(cd "$R" && shasum -a 256 -c SHA256SUMS)
t=$(cd "$TOP" && pwd -P)
[[ -d "$t/OS-build/NovaOS" && ! -L "$t/OS-build/NovaOS" ]] || exit 1
b=$t/OS-build/NovaOS/$ID
a=$b/evidence
for d in "$b" "$b-direct" "$b-net2" "$b-temoin"; do
    [[ ! -e "$d" && ! -L "$d" ]] || exit 2
done
mkdir "$b"
mkdir "$a" "$b/tmp" "$b/OS-build"
m=novaOS/docs/validation/v025-passif-cible
n=$m/resultats
g=novaOS/boot/passif-cible
E=novaOS/tests/efi_cooperation
V=novaOS/tests/vtd_natif
rev=285aa1729c54c296e147a5766cd868cd0b22c299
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
git rev-parse HEAD >"$a/revue"
git diff --exit-code "$rev" -- 'components/*.lock.json'
assemble "$rev" >"$a/assemble"
cp "$S/components/.novacoreutils.json" "$a/tech.json"
Q=$b/OS-build/vtd-remise-materielle
export CARGO_TARGET_DIR=$b/OS-build/cargo
mkdir "$Q"
run sh novaOS/tests/vtd_natif/chargeur.sh "$LIM" "$Q/limine" >"$a/limine" 2>&1
run "$py" -B "$F/construire_isolation.py" --net3 >"$a/build" 2>&1
(
export CARGO_TARGET_DIR="$Q/cargo" NOVA_PROFIL_RETRAIT_Q35=isolation
test ! -e "$t/OS-worktrees/.qualification-utilitaires-exclusive.lock"
mkdir "$a/arm"
run "$LAB" -B "$V/isolation_arm.py" campagne "$LIM" >"$a/arm/run" 2>&1
test ! -e "$t/OS-worktrees/.qualification-utilitaires-exclusive.lock"
test ! -e "$b/OS-build/iso-arm/admission.fd"
cp "$b/OS-build/iso-arm"/{controle.json,serie.log,qemu.log} "$a/arm/"
"$LAB" -B "$S/$V/tester_net3.py" "$a/arm/serie.log" EL0 >"$a/arm/contre"
"$LAB" -B "$S/$V/tester_isolation.py" "$a/arm/serie.log" EL0 >"$a/arm/negatifs"
)
for mode in direct net2;do
(
 if [[ $mode == direct ]];then rev=f14662eb306bf7264faa971d9e1e5fb2e6d0b7ad;else rev=52ee1d16665d118038d2b009beda8d1a4f6589cf;fi
 b=$b-$mode;a=$a/$mode;S=$b/system
 mkdir "$b" "$a";mkdir "$b/tmp" "$b/OS-build";export TMPDIR="$b/tmp" NOVAOS_TMPDIR="$b/tmp"
 Q=$b/OS-build/vtd-remise-materielle;mkdir "$Q"
 git clone --local --no-checkout --no-tags . "$b/controleur"
 git -C "$b/controleur" remote remove origin
 git -C "$b/controleur" checkout --detach "$rev"
 "$py" -B "$b/controleur/components/novacoreutils.py" assemble --revision "$rev" "$P/NovaCoreUtils" "$S" --novafs-repo "$P/NovaFS" --novasdk-repo "$P/NovaSDK" --novakernel-repo "$P/NovaKernel" --novadrivers-repo "$P/NovaDrivers" --novashell-repo "$P/NovaShell" --novanet-repo "$P/NovaNet" --novaauth-repo "$P/NovaAuth" --novakeystore-repo "$P/NovaKeyStore" >"$a/assemble" 2>&1
 cp "$S/components/.novacoreutils.json" "$a/recu.json"
 run "$py" -B "$F/construire_isolation.py" --net2 >"$a/build" 2>&1
 run sh "$V/chargeur.sh" "$LIM" "$Q/limine" >"$a/limine" 2>&1
 export CARGO_TARGET_DIR="$Q/cargo" NOVA_PROFIL_RETRAIT_Q35=isolation
 run "$LAB" -B -c 'import sys;sys.path.insert(0,"novaOS/tests/vtd_natif");import isolation_q35 as q;p=q.f.R/"isolation";p.mkdir();q.image(q.f.charger(True),p)' >"$a/image" 2>&1
 cp "$Q/isolation/entrees.json" "$a/"
)
done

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
export CARGO_TARGET_DIR="$Q/cargo" NOVA_PROFIL_RETRAIT_Q35=isolation
test ! -e "$t/OS-worktrees/.qualification-utilitaires-exclusive.lock"
run "$LAB" -B "$PWD/$V/series_net3.py" campagne >"$a/series" 2>&1
test ! -e "$t/OS-worktrees/.qualification-utilitaires-exclusive.lock"
test ! -e "$Q/inactif/admission.fd"
cp "$Q"/retrait.json "$Q"/isolation/entrees.json "$a/"
for e in "$Q"/[0-9][0-9]-*;do mkdir "$a/${e:t}";cp "$e"/{controle.json,serie.log,qemu.log} "$a/${e:t}/";done
"$LAB" -B "$S/$V/tester_net3.py" "$a/00-net3/serie.log" Ring3 >"$a/00-net3/contre"
"$LAB" -B "$S/$V/tester_isolation.py" "$a/00-net3/serie.log" >"$a/00-net3/negatifs"
"$LAB" -B "$PWD/$V/preuves_net3.py" "$a" "$b-direct/system" "$b-net2/system" "$S" >"$a/resultats.json"
(
b=$b-temoin
a=$a/temoin
mkdir "$b" "$a";mkdir "$b/tmp" "$b/OS-build"
export TMPDIR="$b/tmp" NOVAOS_TMPDIR="$b/tmp"
unset CARGO_TARGET_DIR
S=$b/system
Q=$b/OS-build/vtd-remise-materielle
assemble 285aa1729c54c296e147a5766cd868cd0b22c299 >"$a/assemble"
mkdir "$Q"
export CARGO_TARGET_DIR="$b/OS-build/cargo"
run sh "$V/chargeur.sh" "$LIM" "$Q/limine" >"$a/limine" 2>&1
run "$py" -B "$F/construire_isolation.py" --net2 >"$a/build" 2>&1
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

"$LAB" -B "$S/$D/tester_net2.py" "$a/q35/serie.log" Ring3 >"$a/q35/contre"
"$LAB" -B "$S/$D/tester_net2.py" "$a/arm/serie.log" EL0 >"$a/arm/contre"
)
"$LAB" -B "$R/temoin.py" "$a/temoin" "$b-temoin/system" >"$a/temoin.json"
"$py" -B "$R/table.py" "$a/resultats.json" >"$a/mesures.md"
df -k "$b"
du -sk "$b" "$b-direct" "$b-net2" "$b-temoin"
print -r -- "$a"
