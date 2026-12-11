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
    t = charger("temoins", p, "0b1f01e3fae11f5877f1155081195157fafa03665c2c331004965e186e2f0433")
    t.REV, t.KERNEL, t.DRIVERS, t.NET, t.RECU = REV, KERNEL, DRIVERS, NET, RECU
    sys.modules["temoins"] = t
    m = charger("lecture", BASE / "v025-anneaux-invites/bilan.py",
                "da5225377239c05fcbf373c54dfb3d0c1d3027876894a9efb7f4a6e8daa7aa85")
    resultat = m.hôtes(dossier)
    historique = BASE / "v025-net6/campagne.py"
    if Path(sys.modules["campagne"].__file__).resolve() != historique.resolve():
        raise ValueError("Origine de la recette du lot 6")
    return resultat


if __name__ == "__main__":
    print(json.dumps(verifier(Path(sys.argv[1])), indent=2, sort_keys=True))
