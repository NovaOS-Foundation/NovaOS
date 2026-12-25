#!/bin/zsh
# SPDX-License-Identifier: MIT
set -eu
set -o pipefail
umask 077
cd -P .
: ${LOT:?} ${ARCHIVE:?} ${LAB:?} ${LIM:?}
[[ "$LOT" != *[^a-zA-Z0-9_-]* && "$ARCHIVE" == /* && "$LAB" == /* && "$LIM" == /* ]]
t=$(cd ../../.. && pwd -P)
b=$t/OS-build/NovaOS/$LOT
z=$ARCHIVE
I=novaOS/docs/validation/v025-anneaux-invites
Y=novaOS/docs/validation/v025-raccord-famille
H=novaOS/docs/validation/v025-pcie-autonome
rev=1bd33d4189aa1f8608e046cd0ec7b4b6a614a380
export GIT_ALLOW_PROTOCOL=file
P=$(cd .. && pwd -P)
export CARGO_NET_OFFLINE=true RUSTUP_AUTO_INSTALL=0 RUSTUP_TOOLCHAIN=stable GIT_TERMINAL_PROMPT=0 PYTHONDONTWRITEBYTECODE=1 GIT_NO_REPLACE_OBJECTS=1 GIT_NO_LAZY_FETCH=1
py=/opt/homebrew/bin/python3
assemble(){ "$py" -B components/novacoreutils.py assemble --revision "$1" "$P/NovaCoreUtils" "$2" --novafs-repo "$P/NovaFS" --novasdk-repo "$P/NovaSDK" --novakernel-repo "$P/NovaKernel" --novadrivers-repo "$P/NovaDrivers" --novashell-repo "$P/NovaShell" --novanet-repo "$P/NovaNet" --novaauth-repo "$P/NovaAuth" --novakeystore-repo "$P/NovaKeyStore"; }
export TMPDIR="$b/tmp" NOVAOS_TMPDIR="$b/tmp" CARGO_TARGET_DIR="$b/OS-build/cargo" RUSTC="$(rustup which --toolchain stable rustc)" RUSTDOC="$(rustup which --toolchain stable rustdoc)"
export PATH="$(dirname "$RUSTC"):/opt/homebrew/opt/llvm/bin:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin:$HOME/.cargo/bin"
run(){ (cd "$S" && "$py" -B components/novacoreutils.py run -- "$@"); }


O=$PWD
Q=$b/OS-build/vtd-remise-materielle
V=novaOS/tests/vtd_natif
F=novaOS/tests/ethernet_pci
S=$b/system
a=$z
espace(){ df -k "$t";test "$(df -k "$t"|awk 'END{print $4}')" -ge 52428800; }
controle(){
 local lock=$t/OS-worktrees/.qualification-utilitaires-exclusive.lock procs
 [[ ! -e "$lock" && ! -L "$lock" ]] || return 81
 procs=$(ps -axo comm) || return 82
 [[ -n "$procs" ]] || return 82
 if print -r -- "$procs"|grep -E 'qemu-system-|qemu-img';then return 83;fi
 df -k . >>"$a/espace";test "$(df -k .|awk 'END{print $4}')" -ge 52428800
}
while read -r sha name; do
 case "$name" in
 python) exe=$LAB ;;
 limine-10.8.5.tar.xz) exe=$LIM ;;
 *) exe=$(command -v "$name") ;;
 esac
 [[ $(shasum -a 256 "$exe"|awk '{print $1}') = "$sha" ]] || { echo "$name";exit 3; }
done <"$O/novaOS/docs/validation/v025-pcie-autonome/outils.sha256"
