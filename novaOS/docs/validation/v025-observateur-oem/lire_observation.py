# SPDX-License-Identifier: MIT
"""Relire cinq témoins de sortie du pilote 82574L. Aucune VM lancée ici."""
import json
import os
from pathlib import Path
import sys

REV = "21443698556778b8805226a1acd4763e6f636de7"
NOMS = ("multi-msi", "multi-msix", "multi-reprise", "multi-neuf", "retard")
NOVA = Path.cwd() / "novaOS"
sys.path[:0] = [str(NOVA / "tests/vtd_natif"), str(NOVA / "tests/ethernet_v1"),
                str(NOVA / "docs/validation/v025-net5")]
if (os.environ.get("NOVA_PROFIL_RETRAIT_Q35"), os.environ.get("NOVA_MESURE_MSI")) != (
        "irq82574-observation", "1"):
    raise ValueError("Lecture réservée à la mesure 82574L observée")
import observer_retrait as obs
import conserver
import relire_bail as bail
import lire_avis_82574 as avis


def relire(a):
    p = a / "temoin82574/preuves"
    if (p / "tech.json").read_bytes() != (a / "provenance-1.json").read_bytes():
        raise ValueError("assemblage")
    provenance = json.loads((p / "provenance.json").read_bytes())
    obs.verifier_entrees_observees(provenance)
    if obs.empreinte((p / "tech.json").read_bytes()) != provenance["recu"]:
        raise ValueError("Reçu étranger à la campagne")
    obs.verifier_implantation(obs.PROFIL, (a / "82574-candidat.elf").read_bytes(),
                              (a / "produits/q35").read_bytes())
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
    sys.stdout.write(relire(a))
