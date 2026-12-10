#!/bin/zsh
# SPDX-License-Identifier: MIT
# Lancer depuis NovaOS, dans le laboratoire Darwin autorisé.
set -eu
set -o pipefail
umask 077
: "${TOP:?}" "${ID:?}" "${LAB:?}" "${LIM:?}" "${PREUVES:?}"
[[ "$ID" = [a-zA-Z0-9]* && "$ID" != *[^a-zA-Z0-9_-]* ]] || exit 1
cd -P .
P=$(cd .. && pwd -P)
T=$(cd "$TOP" && pwd -P)
R=$PWD/novaOS/docs/validation/v025-net5
V=novaOS/tests/vtd_natif
rev=b39113fa1681856cbb2a96434941ac2aa20699eb
export GIT_NO_REPLACE_OBJECTS=1 GIT_NO_LAZY_FETCH=1 GIT_TERMINAL_PROMPT=0
export CARGO_NET_OFFLINE=true RUSTUP_AUTO_INSTALL=0 RUSTUP_TOOLCHAIN=stable
export PYTHONDONTWRITEBYTECODE=1 NOVA_PROFIL_RETRAIT_Q35=bail5
export RUSTC="$(rustup which --toolchain stable rustc)" RUSTDOC="$(rustup which --toolchain stable rustdoc)"
export PATH="$(dirname "$RUSTC"):/opt/homebrew/opt/llvm/bin:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin:$HOME/.cargo/bin"
py=$(command -v python3)
while read -r sha name; do
    case "$name" in
        python) exe=$LAB ;;
        limine-10.8.5.tar.xz) exe=$LIM ;;
        *) exe=$(command -v "$name") ;;
    esac
    [[ $(shasum -a 256 "$exe" | awk '{print $1}') = "$sha" ]] || exit 3
done <"$R/../v025-pcie-autonome/outils.sha256"
[[ -d "$T/OS-build/NovaOS" && ! -L "$T/OS-build/NovaOS" && "$PREUVES" = /* ]] || exit 4
mkdir "$PREUVES"
function run() {
    (cd "$S" && "$py" -B components/novacoreutils.py run -- "$@")
}
for mode in complet matrice; do
    df -k "$T/OS-build"
    test "$(df -k "$T/OS-build" | awk 'END{print $4}')" -ge 52428800
    b=$T/OS-build/NovaOS/$ID-$mode
    a=$PREUVES/$mode
    mkdir "$b" "$a"
    mkdir "$b/tmp" "$b/OS-build"
    export TMPDIR=$b/tmp NOVAOS_TMPDIR=$b/tmp
    S=$b/system
    Q=$b/OS-build/vtd-remise-materielle
    unset CARGO_TARGET_DIR
    "$py" -B components/novacoreutils.py assemble --revision "$rev" "$P/NovaCoreUtils" "$S" \
        --novafs-repo "$P/NovaFS" --novasdk-repo "$P/NovaSDK" --novakernel-repo "$P/NovaKernel" \
        --novadrivers-repo "$P/NovaDrivers" --novashell-repo "$P/NovaShell" --novanet-repo "$P/NovaNet" \
        --novaauth-repo "$P/NovaAuth" --novakeystore-repo "$P/NovaKeyStore" >"$a/assemble"
    mkdir "$Q"
    export CARGO_TARGET_DIR=$Q/cargo
    run sh "$V/chargeur.sh" "$LIM" "$Q/limine" >"$a/limine" 2>&1
    elf=$Q/cargo/x86_64-unknown-none/release/novaos
    if [[ $mode == complet ]]; then
        run sh -ec 'cd novaOS; cargo build --offline --locked --release --target x86_64-unknown-none -p novaos --features vtd-natif-q35' >"$a/build" 2>&1
        original=$elf
        recette=bail_q35
    else
        mkdir -p "${elf:h}"
        cp "$original" "$elf"
        cmp "$original" "$elf"
        pilotes=("${original:h}"/build/novaos-*/out/82574-natif.elf)
        (( ${#pilotes} == 1 )) || exit 5
        cible="${elf:h}/build/${pilotes[1]:h:h:t}/out/82574-natif.elf"
        mkdir -p "${cible:h}"
        cp "$pilotes[1]" "$cible"
        cmp "$pilotes[1]" "$cible"
        recette=memoire_bail
    fi
    run "$LAB" -B "$V/$recette.py" campagne >"$a/campagne" 2>&1
    test ! -e "$Q/inactif/admission.fd"
    test ! -e "$T/OS-worktrees/.qualification-utilitaires-exclusive.lock"
    "$py" -B "$R/conserver.py" "$b" "$a/preuves"
    df -k "$b"
done
export PYTHONPATH=$S/novaOS/tests/ethernet_v1
"$LAB" -B "$V/test_relire_bail.py" "$PREUVES/complet/preuves" >"$PREUVES/negatifs"
"$LAB" -B "$R/rapprocher.py" "$PREUVES/complet/preuves" "$PREUVES/matrice/preuves" >"$PREUVES/resultats.json"
