# SPDX-License-Identifier: MIT
"""Relire trois témoins de sortie du pilote 82574L. Aucune VM lancée ici."""
import json
import os
from pathlib import Path
import sys

REV = "6c0ad44b7c6ac0fcff7b9998f15c605532efe723"
NOMS = ("multi-reprise", "multi-neuf", "retard")
NOVA = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(NOVA / "tests/vtd_natif"), str(NOVA / "tests/ethernet_v1"),
                str(NOVA / "docs/validation/v025-net5")]
os.environ["NOVA_PROFIL_RETRAIT_Q35"] = "irq82574"
import conserver
import relire_bail as bail
import lire_avis_82574 as avis


def relire(a):
    p = a / "temoin82574/preuves"
    if (p / "tech.json").read_bytes() != (a / "recu.json").read_bytes():
        raise ValueError("assemblage")
    r = bail.campagne(p, supplement=(NOMS, bail.multi))
    if r["provenance"]["revision"] != REV:
        raise ValueError("révision")
    r["avis"] = {n: avis.relire(p / n) for n in NOMS}
    if not r["avis"]["retard"][0]["attente_purgee"]:
        raise ValueError("sortie sans notification pendante")
    return json.dumps(r, indent=2, sort_keys=True, ensure_ascii=False) + "\n"


if __name__ == "__main__":
    a = Path(sys.argv[1])
    if len(sys.argv) == 3:
        conserver.REV = REV
        conserver.garder(Path(sys.argv[2]), a / "temoin82574/preuves")
        (a / "temoin82574/resultats.json").write_text(relire(a))
    else:
        sys.stdout.write(relire(a))
