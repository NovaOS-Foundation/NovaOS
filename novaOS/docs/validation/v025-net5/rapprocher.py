# SPDX-License-Identifier: MIT
"""Relecture des deux campagnes closes. Comparer les binaires effectivement amorcés."""
import json
from pathlib import Path
import sys

from conserver import REV, sha

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "tests/vtd_natif"))
from relire_bail import campagne, exiger, lire

RECU = "0403f39bbf4b20ac770e1aeddafef01fc23c1c777d2e120e015e8500dcc7d8f9"


def etat(x):
    tables = x["tables"]
    nic = tables["domaines"].get("56")
    disque = "64" in tables["domaines"]
    compte = x["compteurs"]["donnees"]
    r = dict(etape=x["etape"], wait=tables["wait"], voisin=disque,
             lectures=compte["rd_operations"], route="56" in tables["routes"],
             did=nic["did"] if nic else None,
             cadres=len(nic["arbre"] + nic["cadres"]) if nic else 0)
    if "anneaux" in x:
        a = x["anneaux"]
        # Offsets du seul couple de descripteurs du parcours court 82574.
        r.update(indices=x["indices"], bme=bool(x["commande"] & 4),
                 irq_cumulees=x["irq"] & ((1 << 61) - 1),
                 dd_tx=bool(bytes.fromhex(a["tx"])[12] & 1),
                 dd_rx=bool(bytes.fromhex(a["rx"])[8] & 1))
    return r


def relire(racine, matrice):
    resultat = campagne(racine, matrice)
    p = resultat["provenance"]
    exiger(p["revision"] == REV and sha(racine / "tech.json") == p["recu"] == RECU,
           "Révision ou reçu Foundation")
    artefacts = lire(racine / "artefacts.json")
    exiger(set(artefacts) == set(p["images"]), "Inventaire des supports")
    for nom, cas in zip(p["profils"], resultat["cas"], strict=True):
        image = p["images"][nom]
        a = artefacts[nom]
        d = lire(racine / nom / "controle.json")
        exiger(a["demarrage.img"] == image and a["stage/NOVAOS.ELF"] == resultat["noyau"]
               and a["sata.raw"] == d["sata_sha256"], "Support différent")
        o = d["ovmf"]
        if d["profil"].startswith("multi-"):
            cas["domaines"] = [etat(x) for x in o["jalons"]]
            cas["files"] = [etat(x) for x in o.get("baux", [])]
        if nom == "suite":
            suivi = o["liaison"]
            exiger(suivi["tx"] == cas["livrees"] + len(cas["pertes"])
                   and suivi["pertes_tx_base_un"] == [x["rang_tx"] for x in cas["pertes"]],
                   "Livraisons ou crédits non rapprochés")
            cas["liaison"] = suivi
    return resultat


def rapprocher(complet, matrice):
    a = relire(complet, False)
    b = relire(matrice, True)
    exiger(a["noyau"] == b["noyau"] and all(a["provenance"][k] == b["provenance"][k]
           for k in ("elf", "pilote", "recu")), "Constructions différentes")
    initial = lire(complet / "retrait.json")
    suivant = lire(matrice / "retrait.json")
    exiger(all(initial[k] == suivant[k] for k in ("original", "firmware", "bases")),
           "Origines firmware différentes")
    for nom, image in b["provenance"]["images"].items():
        exiger(image == a["provenance"]["images"][nom.rsplit("-", 1)[0]],
               "Image différente pour la matrice")
    return {"complet": a, "matrice": b}


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("rapprocher.py COMPLET MATRICE")
    print(json.dumps(rapprocher(Path(sys.argv[1]), Path(sys.argv[2])), indent=2, sort_keys=True))
