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
mkdir "$sortie/tmp"
export TMPDIR="$sortie/tmp" RUSTUP_TOOLCHAIN=stable RUSTUP_AUTO_INSTALL=0 CARGO_NET_OFFLINE=true
compilateur=$(rustup which --toolchain stable rustc)
"$compilateur" -Vv
v=novaOS/tests/vtd_natif
lib=novaOS/boot/diagnostic-5u/lib.rs
shasum -a 256 "$lib" "${lib:h}/remise_plateforme.rs" "$v"/{p25_*,test_p25_*}.{py,rs}(N)
for isa in arm64 x86_64; do
    espace_p25
    cpu=$isa
    [[ "$isa" != arm64 ]] || cpu=aarch64
    dest=$sortie/$isa
    mkdir "$dest"
    lance=(/usr/bin/arch "-$isa" /usr/bin/python3 -B)
    "${lance[@]}" -c 'import platform,sys; print(platform.machine(),sys.version); sys.exit(platform.machine()!=sys.argv[1])' "$isa"
    "$compilateur" --crate-name novaos_vtd_multi --crate-type=rlib --edition=2024 \
        --target "$cpu-apple-darwin" --cfg 'feature="observation-efi"' "$lib" \
        -o "$dest/libnovaos_vtd_multi.rlib"
    "$compilateur" --edition=2024 --target "$cpu-apple-darwin" -D warnings \
        -Coverflow-checks=yes --extern "novaos_vtd_multi=$dest/libnovaos_vtd_multi.rlib" \
        "$v/p25_relations.rs" -o "$dest/relations"
    lipo -verify_arch "$isa" "$dest/relations"
    opts=(--pages "$pages" --sonde "$dest/relations")
    "${lance[@]}" "$v/p25_remise.py" "${opts[@]}" --prive > "$dest/prive.json"
    "${lance[@]}" "$v/p25_remise.py" "${opts[@]}" > "$dest/resultats.json"
    "${lance[@]}" "$v/test_p25_dynabook.py" --pages "$pages" -v
    "${lance[@]}" "$v/test_p25_msi.py" -v
    "${lance[@]}" "$v/test_p25_independant.py" --pages "$pages" --rapport "$dest/prive.json"
    "${lance[@]}" "$v/test_p25_remise.py" "${opts[@]}" -v
    (cd "$v" && "${lance[@]}" -m unittest discover -p 'test_p25_*.py' -v)
    "${lance[@]}" -O "$v/p25_remise.py" "${opts[@]}" | cmp - "$dest/resultats.json"
    (cd "$dest" && shasum -a 256 relations libnovaos_vtd_multi.rlib prive.json resultats.json)
done
for rapport in prive.json resultats.json; do
    cmp "$sortie/arm64/$rapport" "$sortie/x86_64/$rapport"
done
espace_p25
print 'P25 ARM64 et x86_64, rapports identiques'
