#!/bin/zsh
# SPDX-License-Identifier: MIT
# Assemblage en lecture seule. La sonde de comparaison vient de la remise.
set -eu
set -o pipefail
umask 077
[[ $# == 3 && -f components/.novacoreutils.json && "$1" == /* && "$2" == /* ]]
racine=$(cd -P -- "${1:h}" && pwd -P)
out=$racine/${1:t}
[[ "$racine/" == */OS-build/* && ! -e "$out" && ! -L "$out" ]]
espace_gestion() {
    df -k "$racine"
    [[ $(df -k "$racine" | awk 'END {print $4}') -ge 33554432 ]]
}
espace_gestion
mkdir "$out"
mkdir "$out/tmp"
export TMPDIR="$out/tmp" RUSTUP_TOOLCHAIN=stable RUSTUP_AUTO_INSTALL=0 CARGO_NET_OFFLINE=true
export CARGO_PROFILE_TEST_STRIP=none CARGO_PROFILE_DEV_STRIP=none
rust=$(rustup which --toolchain stable rustc)
"$rust" -vV
v=novaOS/tests/vtd_natif
g=novaOS/boot/passif-gestion
export P25_CAS="$PWD/$g/src/tests.rs"
cfg=()
case "$3" in
    avant) ;;
    integre) cfg=(--cfg integre); cmp "$2" "$v/p25_ecran.rs" ;;
    *) exit 2 ;;
esac
for isa in arm64 x86_64;do
    cpu=$isa
    [[ "$isa" != arm64 ]] || cpu=aarch64
    cible=$cpu-apple-darwin
    for edition in standard complement;do
        espace_gestion
        dest=$out/$isa/$edition
        mkdir -p "$dest"
        opts=(--offline --locked --target "$cible" --manifest-path "$g/Cargo.toml" --target-dir "$dest/cargo")
        flags=(--edition=2021 -D warnings --target "$cible" -Coverflow-checks=yes)
        if [[ "$edition" == complement ]];then
            opts+=(--features complement)
            flags+=(--cfg 'feature="complement"')
        fi
        cargo test "${opts[@]}" --lib -- --test-threads=1
        cargo build "${opts[@]}" --lib
        libs=$dest/cargo/$cible/debug
        flags+=(-L "dependency=$libs/deps" --extern "p252=$libs/libp252.rlib")
        "$rust" "${flags[@]}" "${cfg[@]}" --test "$2" -o "$dest/ecran"
        lipo -verify_arch "$isa" "$dest/ecran"
        P25_TEXTE="$dest/texte" /usr/bin/arch "-$isa" "$dest/ecran" --exact rendu::ecrans --test-threads=1
        test -s "$dest/texte"
        (cd "$dest";shasum -a 256 ecran texte)
        if [[ "$3" == integre ]];then
            "$rust" "${flags[@]}" --test "$v/test_p25_gestion.rs" -o "$dest/plateformes"
            "$rust" "${flags[@]}" "$g/tests/arene/mono.rs" -o "$dest/arene"
            lipo -verify_arch "$isa" "$dest/plateformes"
            lipo -verify_arch "$isa" "$dest/arene"
            /usr/bin/arch "-$isa" "$dest/plateformes" --test-threads=1
            /usr/bin/arch "-$isa" "$dest/arene"
            (cd "$dest";shasum -a 256 plateformes arene)
        fi
    done
done
for edition in standard complement;do
    cmp "$out/arm64/$edition/texte" "$out/x86_64/$edition/texte"
done
espace_gestion
print "P25 gestion $3 terminé"
