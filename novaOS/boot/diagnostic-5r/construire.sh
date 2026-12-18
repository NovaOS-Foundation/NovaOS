#!/bin/sh
set -eu
: "${NOVAOS_TMPDIR:?répertoire temporaire du projet requis}"
export TMPDIR="$NOVAOS_TMPDIR/" RUSTC="$(rustup which --toolchain nightly-2026-12-18 rustc)"
export RUSTFLAGS="--remap-path-prefix=$PWD=/nova --remap-path-prefix=$HOME/.cargo=/cargo --remap-path-prefix=$HOME/.rustup=/rustup -C link-arg=/timestamp:0 -C link-arg=/debug:none"
exec rustup run nightly-2026-12-18 cargo build --offline --locked --release --target x86_64-unknown-uefi --manifest-path novaOS/boot/diagnostic-5r/Cargo.toml --target-dir "${1:-novaOS/build/5r/rust}"
