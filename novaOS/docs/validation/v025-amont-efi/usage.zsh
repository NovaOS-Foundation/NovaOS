#!/bin/zsh
# SPDX-License-Identifier: MIT
# Depuis NovaOS, avec l'environnement du lot et les dépendances hors ligne.
set -eu
set -o pipefail
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
controle
espace
case "${1:-}" in
    "") out=$b/OS-build/usage ;;
    formate) out=$b/OS-build/usage-formate ;;
    *) exit 2 ;;
esac
mkdir "$out"
export RECU_EDU="$out/edu.bin"
"$py" -B - "$a/double/0/trace" "$RECU_EDU" <<'PY'
import hashlib, json, struct, sys
from pathlib import Path
lines = Path(sys.argv[1]).read_text("ascii").splitlines()
[dossier] = [json.loads(x[8:]) for x in lines if x.startswith("DOSSIER ")]
[somme] = [bytes.fromhex(x[4:]) for x in lines if x.startswith("SHA ")]
raw = struct.pack("<32Q", *dossier)
if hashlib.sha256(raw).digest() != somme:
    raise ValueError("dossier EDU")
with Path(sys.argv[2]).open("xb") as f:
    f.write(raw + somme)
PY
for fichier in "$V/amont_bsp.rs" novaOS/tests/efi_cooperation/liaison.rs;do
    cmp "$fichier" "$S/$fichier"
done
for archi in aarch64 x86_64;do
    triple=$archi-apple-darwin
    deps="$b/OS-build/tests-amont-1/$triple/debug/deps"
    sha=("$deps"/libsha2-*.rlib)
    [[ $#sha == 1 ]]
    "$RUSTC" --edition=2021 --test --target "$triple" -L "dependency=$deps" \
      --extern "sha2=$sha[1]" novaOS/docs/validation/v025-amont-efi/usage.rs -o "$out/$archi"
    shasum -a 256 "$out/$archi"
    "$out/$archi" --test-threads=1
done
controle
espace
