#!/bin/bash
# SPDX-License-Identifier: MIT
# Lancer depuis la racine d'un assemblage contrôlé sous OS-build.
set -eu
umask 077
test "$#" = 2 || { echo "usage: $0 OS-build/sortie-neuve aarch64|x86_64" >&2; exit 2; }
case "$2" in
    aarch64) machine=-arm64; bare=aarch64-unknown-none-softfloat ;;
    x86_64) machine=-x86_64; bare=x86_64-unknown-none ;;
    *) exit 2 ;;
esac
out=$1
src=novaOS/tests/ethernet_pci
python3 -B components/novacoreutils.py check
python3 -B - "$out" <<'PY'
from pathlib import Path
import shutil
import sys
source = Path.cwd()
root = next((p for p in source.parents if p.name == "OS-build"), None)
dest = Path(sys.argv[1]).absolute()
if (root is None or dest.resolve() != dest or root not in dest.parents
        or source in dest.parents or not dest.parent.is_dir()):
    raise SystemExit("Sortie neuve sous OS-build, hors assemblage et sans lien")
if shutil.disk_usage(dest.parent).free < (32 << 30):
    raise SystemExit("Réserve de 30 Gio et marge du banc de 2 Gio")
PY
mkdir "$out"
out=$(cd "$out" && pwd -P)
export TMPDIR="$out" PYTHONDONTWRITEBYTECODE=1 RUSTUP_AUTO_INSTALL=0
rustc=$(rustup which --toolchain nightly-2026-12-18 rustc)
mkdir "$out/$bare"
cross=("$rustc" --edition=2024 --target "$bare" -Coverflow-checks=yes -O --crate-type=rlib)
"${cross[@]}" --crate-name ethernet_v1 novaOS/tests/ethernet_v1/lib.rs -o "$out/$bare/libethernet_v1.rlib"
"${cross[@]}" --crate-name ethernet_pci --extern "ethernet_v1=$out/$bare/libethernet_v1.rlib" novaOS/user/ethernet-pci/lib.rs -o "$out/$bare/libethernet_pci.rlib"
echo "$bare ethernet_v1 + ethernet_pci (compilation seule)"
rust=("$rustc" --edition=2024 --target "$2-apple-darwin" -Coverflow-checks=yes -O)
"${rust[@]}" --crate-name ethernet_v1 --crate-type=rlib novaOS/tests/ethernet_v1/lib.rs -o "$out/libethernet_v1.rlib"
rust+=(-L "$out" --extern "ethernet_v1=$out/libethernet_v1.rlib")
"${rust[@]}" --crate-name ethernet_pci --crate-type=rlib novaOS/user/ethernet-pci/lib.rs -o "$out/libethernet_pci.rlib"
rust+=(--extern "ethernet_pci=$out/libethernet_pci.rlib")
"${rust[@]}" "$src/nv25/bout.rs" -o "$out/bout"
for banc in validation nv25/bout; do
    exe="$out/${banc##*/}-tests"
    "${rust[@]}" --test "$src/$banc.rs" -o "$exe"
    /usr/bin/arch "$machine" "$exe" --test-threads=1
done
# Les deux processus lancés par Python sont des exécutables mono-architecture.
file "$out/bout"
python3 -B "$src/test_premier_echange.py" -v
python3 -B "$src/nv25/test_echange.py" "$out/bout" -v
for station in tgp alx 82574; do
    for pair in tgp alx 82574; do
        python3 -B "$src/echange_nv25.py" echanger "$out/bout" "$station" "$pair" "$out/$station-$pair"
    done
done
