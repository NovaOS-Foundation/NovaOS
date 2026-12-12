# SPDX-License-Identifier: MIT
"""Altérations en mémoire des observations réelles du candidat. Aucune écriture de trace."""
import sys
from pathlib import Path
from unittest.mock import patch
import verifier as v


def cas(d, nv):
    lecture_originale = v.lire
    pid = lecture_originale(d/"mesure-0.json")["requete"][2]
    essais = {
        "génération de stockage remplacée par la génération EFI": lambda m: m["requete"].__setitem__(24, m["requete"][18]),
        "autre titulaire": lambda m: m["requete"].__setitem__(2, pid+1),
        "route périmée": lambda m: m["requete"].__setitem__(27, 86),
        "écriture supplémentaire": lambda m: m["volumes"][0][1].__setitem__(2, 1),
        "FLUSH supplémentaire": lambda m: m["volumes"][0][1].__setitem__(4, 1),
        "recul des lectures": lambda m: m["volumes"][0][1].__setitem__(0, 5),
        "remplacement du nœud": lambda m: m["volumes"][0][0].update(noeud=m["volumes"][1][0]["noeud"]),
        "dernier octet du secteur altéré": lambda m: m["lecture"].update(octets=m["lecture"]["octets"][:-2]+"00"),
        "réponse UART périmée": lambda m: m.update(rendu_uart=lecture_originale(d/"mesure-2.json")["rendu_uart"]),
        "ancienne complétion relue": lambda m: m.update(lecture=lecture_originale(d/"mesure-2.json")["lecture"]),
    }
    for nom, alterer in essais.items():
        def charger(p):
            m = lecture_originale(p)
            if p.name == "mesure-3.json":
                alterer(m)
            return m
        with patch.object(v, "lire", charger):
            try:
                v.mesures(d, nv, "n", pid)
            except ValueError:
                print(d.parent.name, nom, "refusé")
            else:
                raise ValueError(f"altération acceptée : {nom}")
    return len(essais)


if __name__ == "__main__":
    archive = Path(sys.argv[1])
    compteur = sum(cas(archive/("final-"+mode)/"0", mode == "nvme") for mode in ("nvme", "ahci"))
    print(f"{compteur} altérations refusées")
