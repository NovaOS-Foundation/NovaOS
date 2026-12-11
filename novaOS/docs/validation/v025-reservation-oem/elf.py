# SPDX-License-Identifier: MIT
"""Mesures des produits conservés jusqu'à la comparaison des segments."""
import json
from pathlib import Path
import sys
ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI.parent / "v025-raccord-famille"))
from produits import elf, sha


def comparer(racine):
    resultat = {}
    for nom in ("products/arm", "products/x86", "products/q35", "products/modele.elf",
                "OS-build/passif/photo-decodeurs", "OS-build/passif/live-admission-a8"):
        u, v = (racine / d / nom for d in ("corrigeBuild", "candidatBuild"))
        a, b = elf(u), elf(v)
        if not nom.endswith(".elf"):
            u, v = u.with_suffix(".stripped"), v.with_suffix(".stripped")
        x, y = u.read_bytes(), v.read_bytes()
        resultat[nom] = dict(temoin=a[1], candidat=b[1], segments=a[0] == b[0],
                             sans_symboles=x == y, sha_temoin=sha(x), sha_candidat=sha(y))
    return resultat


if __name__ == "__main__":
    print(json.dumps(comparer(Path(sys.argv[1])), indent=2, sort_keys=True))
