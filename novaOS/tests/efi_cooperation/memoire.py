# SPDX-License-Identifier: MIT
"""Rejouer les mêmes octets du cas 3 (abandon anticipé), sans reconstruction."""
import json
from pathlib import Path
import laboratoire as lab

if __name__ == "__main__":
    out = lab.BASE / "OS-build"
    entree = json.loads((out / "double.json").read_text())
    sha = entree["images"]["3"]["image"]
    tailles = [4096, 16384, 32768, 65536, 131072]
    lab.exiger((out / "double/controle.json").is_file(), "Campagne de base requise")
    lab.campagne(out / "memoire", [(out / "double-3.raw", sha)] * len(tailles), tailles)
