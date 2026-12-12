#!/bin/zsh
# SPDX-License-Identifier: MIT
set -eu
set -o pipefail
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
commun=novaOS/docs/validation/v025-avis-oem-invite/campagne.zsh
sortie=$a/lanceur-intercale.zsh
[[ ! -e "$sortie" ]]
"$py" -B - "$commun" "$sortie" <<'PY'
from pathlib import Path
import sys
src, dst = map(Path, sys.argv[1:])
s = src.read_text()
assert s.count("oem_avis_q35.py") == 5 and s.count("{oem_q35,isolation_q35,") == 1
with dst.open("x") as f:
    f.write(s.replace("oem_avis_q35.py", "intercale_q35.py")
             .replace("{oem_q35,isolation_q35,", "{oem_avis_q35,oem_q35,isolation_q35,"))
PY
zsh "$sortie" "$1" "$2" intercale-meme-alx intercale-autre-alx
