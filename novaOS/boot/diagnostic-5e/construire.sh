#!/bin/sh
# Depuis tout emplacement. Le répertoire de sortie appartient au worktree actif.
set -eu
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
nova=$(cd "$here/../.." && pwd)
repo=$(cd "$nova/.." && pwd)
python3 -B "$repo/components/novacoreutils.py" check
: "${NOVAOS_TMPDIR:?indiquer le répertoire temporaire privé NovaOS}"
export TMPDIR="$NOVAOS_TMPDIR/"
export RUSTC="$(rustup which --toolchain nightly-2026-12-18 rustc)"
export RUSTDOC="$(rustup which --toolchain nightly-2026-12-18 rustdoc)"
# Sous UEFI, seules les dépendances invitées reçoivent ces options de liaison.
export RUSTFLAGS="--remap-path-prefix=$repo=/nova --remap-path-prefix=$HOME/.cargo=/cargo --remap-path-prefix=$HOME/.rustup=/rustup -C link-arg=/timestamp:0 -C link-arg=/debug:none"
case "${NOVA_DIAGNOSTIC_PROFILE:-5e}" in
    5e) features=firmware ;;
    5i) features=firmware,diagnostic-5i ;;
    5i-temoin) features=firmware,diagnostic-5i-temoin ;;
    5h) features=firmware,diagnostic-5h ;;
    *) echo "Profil EFI inconnu" >&2; exit 2 ;;
esac
rustup run nightly-2026-12-18 cargo build --features "$features" --release --locked --offline --manifest-path "$here/Cargo.toml" \
    --target x86_64-unknown-uefi --target-dir "${NOVA5E_BUILD:-$nova/build/phase5e-target}"
