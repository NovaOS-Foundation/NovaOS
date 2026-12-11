# SPDX-License-Identifier: MIT
"""Extraire le journal public sans identifiants de machine ni chemins privés."""
from pathlib import Path
import sys


def extraire(src):
    lignes = src.read_text().splitlines()
    prefixe = "test fin_bail::partage::prise_sous_remise ... "
    if sum(t.startswith("test result: ok. 1 passed; 0 failed;") for t in lignes) != 1:
        raise ValueError("verdict manquant")
    return [t.removeprefix(prefixe) for t in lignes if t.removeprefix(prefixe).startswith(
        ("PRISE ", "AVANT ", "RETRAIT ", "COURT ", "ANNEAUX ", "FILES7 phase="))]


def publier(d):
    x, y = [extraire(d / ("prise-" + c)) for c in ("aarch64", "x86_64")]
    if x != y:
        raise ValueError("divergence des journaux")
    for p, n in (("I219Tgp", 258), ("AlxB0", 259)):
        refus = [t for t in x if t.startswith("PRISE " + p + " ")]
        if (len(refus) != 14 or len({t.split()[2] for t in refus}) != 14
                or sum("refus avant publication" in t for t in refus) != 8
                or sum("quarantaine" in t for t in refus) != 6
                or any(not t.endswith(f"pages={n} voisin=ok") for t in refus)
                or f'RETRAIT {p} vues=2 journal=["isolement"]' not in x
                or f"AVANT {p} DrainageIrq controles=0 swflag=0" not in x
                or sum(t.startswith(f"COURT {p} ") and "conservees=0 reserve=false voisin=ok" in t for t in x) != 1):
            raise ValueError(p)
    return "\n".join(x) + "\n"


if __name__ == "__main__":
    print(publier(Path(sys.argv[1])), end="")
