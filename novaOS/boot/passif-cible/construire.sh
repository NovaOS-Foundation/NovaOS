#!/bin/sh
# SPDX-License-Identifier: MIT
# À lancer par components/novacoreutils.py run depuis l'assemblage.
set -eu
umask 077
ici=novaOS/boot/passif-cible
test "$#" = 2
out=$1
crate=$2
test "$out" = "$(cd ../OS-build && pwd -P)"
test -f "$crate"
export CARGO_NET_OFFLINE=true RUSTUP_AUTO_INSTALL=0
export TMPDIR="$out/tmp" NOVAOS_TMPDIR="$out/tmp"
mkdir "$TMPDIR"
rustc -vV
cargo -V
python3 -V
for arch in aarch64 x86_64
do
    cargo test --locked --offline --manifest-path "$ici/Cargo.toml" --lib \
        --target "$arch-apple-darwin" --target-dir "$out/tests" -- --test-threads=1 \
        --nocapture > "$out/$arch.log"
    tail -n 2 "$out/$arch.log"
done
export RUSTFLAGS="-C link-arg=/timestamp:0 -C link-arg=/debug:none --remap-path-prefix=$HOME=/src"
for passe in a b
do
    cargo build --locked --offline --release --bins --manifest-path "$ici/Cargo.toml" \
        --target x86_64-unknown-uefi --target-dir "$out/$passe"
done
for nom in passif temoin
do
    rel="x86_64-unknown-uefi/release/$nom.efi"
    cmp "$out/a/$rel" "$out/b/$rel"
    python3 -B "$ici/image.py" creer "$out/a/$rel" "$crate" "$out/$nom.img" > "$out/$nom.json"
    cat "$out/$nom.json"
done
python3 -B "$ici/tests_image.py" "$out/a/x86_64-unknown-uefi/release/passif.efi" "$crate"
