#!/bin/zsh
set -eu
set -o pipefail
umask 077
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
D=novaOS/docs/validation/v025-publication-oem
J=novaOS/docs/validation/v025-notifications
controle
(cd "$J"; shasum -a 256 -c LANCEMENT)
(cd "$I"; shasum -a 256 -c SHA256SUMS)
shasum -a 256 "$D/invite.zsh" "$D/relire-net4.zsh" "$V/tester_net4.py" "$J/campagne.py" "$I/env.zsh" "$I/invite.zsh" >"$a/fige-net4"
(export LOT=$LOT-net4 ARCHIVE=$a/net4
"$py" -B - "$J/campagne.py" <<'PY'
from pathlib import Path
import runpy, subprocess, sys
m=runpy.run_path(sys.argv[1])
m["commande"].__globals__["REV"]="9c86a656fb4f6614a7bb217b8e67a40e40ea1201"
m["commande"]("preparer",[])
# Même phase VM que la recette historique. La lecture hors ligne suit
# séparément pour exécuter le test de doublon corrigé sur les séries brutes.
sources = m["sources"]()
debut, fin = sources["invite.zsh"].decode().rsplit("for k in q35 arm;do", 1)
if "isolation_arm.py" not in debut or "tester_$profil.py" not in fin:
    raise ValueError("frontière de relecture")
subprocess.run(["zsh", "-c", debut + "controle\n", "invite", "net4", "campagne"], check=True)
if m["sources"]() != sources:
    raise ValueError("recette modifiée")
PY
)
shasum -a 256 -c "$a/fige-net4"
zsh "$D/relire-net4.zsh"
controle
