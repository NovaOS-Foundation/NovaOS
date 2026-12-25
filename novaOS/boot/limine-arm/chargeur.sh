#!/bin/sh
# Usage : chargeur.sh archive dossier-neuf
# Limine 10.8.5 pour AArch64 avec le seul correctif de la carte mémoire.
set -eu
d=$(cd "$(dirname "$0")" && pwd)
test "$#" -eq 2
printf '%s  %s\n' 84e1e2789a0be980f791627da0e9b189b9ae95cf629acd1994992ba3dc275c5d "$1" | shasum -a 256 -c -
mkdir "$2" "$2/source" "$2/build"
tar -xf "$1" -C "$2/source" --strip-components=1
patch -d "$2/source" -p1 < "$d/limine.patch"
export PATH="/opt/homebrew/opt/llvm/bin:$PATH"
rustc=$(rustup which --toolchain stable rustc)
host=$("$rustc" -vV | sed -n 's/^host: //p')
export LD_FOR_TARGET=$("$rustc" --print sysroot)/lib/rustlib/$host/bin/gcc-ld/ld.lld
cd "$2/build"
../source/configure --enable-uefi-aarch64
make -j4 limine-uefi-aarch64
shasum -a 256 bin/BOOTAA64.EFI
