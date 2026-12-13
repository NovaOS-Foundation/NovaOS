#!/bin/zsh
# SPDX-License-Identifier: MIT
# Lancer par components/novacoreutils.py run dans l'assemblage contrôlé.
set -eu
set -o pipefail
umask 077
[[ $# == 2 && -f components/.novacoreutils.json && -f "$1" && "$1" == /* && "$2" == /* ]]
pages=$1
parent=$(cd -P -- "${2:h}" && pwd -P)
sortie=$parent/${2:t}
[[ "$parent/" == */OS-build/* && ! -e "$sortie" && ! -L "$sortie" ]]
espace_p25() {
    df -k "$parent"
    [[ $(df -k "$parent" | awk 'END { print $4 }') -ge 33554432 ]]
}
espace_p25
mkdir "$sortie"
ref=novaOS/docs/validation/v025-rapprochement-p25
zsh "$ref/hotes.zsh" "$pages" "$sortie/reference"
export TMPDIR="$sortie/reference/tmp" RUSTUP_TOOLCHAIN=stable RUSTUP_AUTO_INSTALL=0 CARGO_NET_OFFLINE=true
compilateur=$(rustup which --toolchain stable rustc)
v=novaOS/tests/vtd_natif
lib=novaOS/boot/diagnostic-5u/lib.rs
for isa in arm64 x86_64; do
    espace_p25
    cpu=$isa
    [[ "$isa" != arm64 ]] || cpu=aarch64
    dest=$sortie/$isa
    old=$sortie/reference/$isa
    cmp "$ref/resultats.json" "$old/resultats.json"
    mkdir "$dest"
    lance=(/usr/bin/arch "-$isa" /usr/bin/python3 -B)
    "$compilateur" --edition=2024 --target "$cpu-apple-darwin" -D warnings \
        -Coverflow-checks=yes --extern "novaos_vtd_multi=$old/libnovaos_vtd_multi.rlib" \
        "$v/p25_usages.rs" -o "$dest/sonde"
    lipo -verify_arch "$isa" "$dest/sonde"
    opts=(--pages "$pages" --sonde "$dest/sonde" --relations "$old/relations")
    "${lance[@]}" "$v/p25_dependances.py" "${opts[@]}" --prive > "$dest/prive.json"
    "${lance[@]}" "$v/p25_dependances.py" "${opts[@]}" > "$dest/resultats.json"
    "${lance[@]}" "$v/test_p25_dependances.py" "${opts[@]}" -v
    "${lance[@]}" "$v/test_p25_veto.py" --pages "$pages" --rapport "$dest/prive.json"
    "${lance[@]}" -O "$v/p25_dependances.py" "${opts[@]}" | cmp - "$dest/resultats.json"
    for mode in ordinaire observation; do
        espace_p25
        flags=()
        [[ "$mode" = ordinaire ]] || flags+=(--cfg 'feature="observation-efi"')
        "$compilateur" --crate-name novaos_vtd_multi --test --edition=2024 \
            --target "$cpu-apple-darwin" "${flags[@]}" -Coverflow-checks=yes \
            -D warnings "$lib" -o "$dest/$mode"
        lipo -verify_arch "$isa" "$dest/$mode"
        /usr/bin/arch "-$isa" "$dest/$mode" --test-threads=1
    done
    (cd "$dest" && shasum -a 256 sonde ordinaire observation prive.json resultats.json)
done
for rapport in prive.json resultats.json; do
    cmp "$sortie/arm64/$rapport" "$sortie/x86_64/$rapport"
done
espace_p25
print 'Dépendances P25 ARM64 et Rosetta concordantes'
