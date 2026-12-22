#!/bin/sh
# Usage : chargeur.sh archive source-neuve
# Limine 10.8.5 avec la seule garde DMA. Pour une clé physique, appliquer
# plutôt « --greffer source » à l'arbre produit par preparation-a8/chargeur.sh,
# avant sa compilation finale.
set -eu
d=$(cd "$(dirname "$0")" && pwd)
greffer() {
    cp "$d/nova_garde_pmr.h" "$d/nova_releve.h" "$1/common/lib/"
    # make compare des dates à la seconde : sans attente, un objet récent serait gardé.
    sleep 1
    patch -d "$1" -p1 < "$d/limine.patch"
    touch "$1/common/lib/misc.c" "$1/common/lib/panic.s2.c" "$1/common/protos/limine.c"
}
if [ "$1" = --greffer ]; then
    test "$#" -eq 2
    greffer "$2"
    src=$2
else
    test "$#" -eq 2
    src=$2
    printf '%s  %s\n' 84e1e2789a0be980f791627da0e9b189b9ae95cf629acd1994992ba3dc275c5d "$1" | shasum -a 256 -c -
    mkdir "$src"
    tar -xf "$1" -C "$src" --strip-components=1
    greffer "$src"
fi
cd "$src"
export PATH="/opt/homebrew/opt/llvm/bin:$PATH"
rustc=$(rustup which --toolchain stable rustc)
host=$("$rustc" -vV | sed -n 's/^host: //p')
export LD_FOR_TARGET=$("$rustc" --print sysroot)/lib/rustlib/$host/bin/gcc-ld/ld.lld
test -f GNUmakefile || ./configure --enable-uefi-x86-64
make -j4
