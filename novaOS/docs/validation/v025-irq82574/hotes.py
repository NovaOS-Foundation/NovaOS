# SPDX-License-Identifier: MIT
"""Relire les témoins Darwin au reçu strict de cette campagne."""
import json
from pathlib import Path
import sys
from types import ModuleType

import runpy

# Le lecteur du lot 7 réserve le nom « campagne » à la recette du lot 6.
_local = runpy.run_path(str(Path(__file__).with_name("campagne.py")), run_name="irq82574_local")
REV, KERNEL, DRIVERS, NET, controle, identites = (
    _local[k] for k in ("REV", "KERNEL", "DRIVERS", "NET", "controle", "identites")
)

RECU = "60577e6a1149f54508a8e643af315d6dce610f1c48ae023e9599286c45faf8d4"
BASE = Path(__file__).resolve().parents[1]


def charger(nom, source, somme):
    m = ModuleType(nom)
    m.__file__ = str(source)
    exec(compile(controle(source, somme), str(source), "exec"), m.__dict__)
    return m


def verifier(dossier):
    p = BASE / "v025-notifications/temoins.py"
    t = charger("temoins", p, "8b6bdb03dc971334eed45cc20cd971c9c7b8483d6963d0249cd83ea0729cdbdf")
    t.REV, t.KERNEL, t.DRIVERS, t.NET, t.RECU = REV, KERNEL, DRIVERS, NET, RECU
    sys.modules["temoins"] = t
    m = charger("lecture", BASE / "v025-anneaux-invites/bilan.py",
                "30f2df98616edba8b596d7dbe54471973709b3b154cadd036cc80d5d55171604")
    resultat = m.hôtes(dossier)
    historique = BASE / "v025-net6/campagne.py"
    if Path(sys.modules["campagne"].__file__).resolve() != historique.resolve():
        raise ValueError("Origine de la recette du lot 6")
    return resultat


if __name__ == "__main__":
    print(json.dumps(verifier(Path(sys.argv[1])), indent=2, sort_keys=True))
