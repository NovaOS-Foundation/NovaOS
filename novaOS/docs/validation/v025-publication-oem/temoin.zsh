#!/bin/zsh
# SPDX-License-Identifier: MIT
set -eu
set -o pipefail
umask 077
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
export NOVA_PROFIL_RETRAIT_Q35=irq82574
export CARGO_TARGET_DIR="$Q/cargo"
D=novaOS/docs/validation/v025-publication-oem
dst=$a/temoin82574
controle
mkdir "$Q" "$dst"
cmp "$a/recu.json" "$S/components/.novacoreutils.json"
shasum -a 256 "$D/temoin.zsh" "$D/relire.py" "$I/env.zsh" "$S/$V"/{bail_q35,relire_bail,lire_avis_82574}.py >"$dst/fige"
run sh "$V/chargeur.sh" "$LIM" "$Q/limine" >"$dst/limine" 2>&1
run sh -ec 'cd novaOS; cargo build --offline --locked --release --target x86_64-unknown-none -p novaos --features vtd-natif-q35' >"$dst/build" 2>&1
controle
run "$LAB" -B -c 'import sys; sys.path.insert(0,"novaOS/tests/vtd_natif"); import bail_q35 as banc; banc.lancer(("multi-reprise","multi-neuf","retard"))' >"$dst/campagne" 2>&1
controle
test ! -e "$Q/inactif/admission.fd"
shasum -a 256 -c "$dst/fige"
"$LAB" -B "$D/relire.py" "$a" "$b"
"$LAB" -B "$D/relire.py" "$a" | cmp - "$dst/resultats.json"
controle
