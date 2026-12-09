# SPDX-License-Identifier: MIT
"""Relire les deux campagnes privées et émettre uniquement les mesures du lot."""
import json
from pathlib import Path
import sys

TECH = "84dbfe8e01d2b97d0dc24b96ab8adfc062c3fd75"
OBS = "242874fb8594bab51118a8a7699bd7c9a9d37acb"
KERNEL = "fd043c839b93e6e72fb49a10debaedeb1570f267"
DRIVERS = "9f176eb7f2eeb5cd2a23f44b211a7cbfd9980934"


def identique(valeur, octets):
    # Le lecteur MSI-X renvoie des tuples. Le format publié de ces couples
    # est un tableau JSON. Comparer tous les octets au format du producteur.
    return (json.dumps(valeur, indent=2, sort_keys=True, allow_nan=False) + "\n").encode() == octets


def mesurer(repo, system, recu, observation, retrait, commun):
    sys.path.insert(0, str(system / "novaOS/tests/vtd_natif"))
    import relire_acquits as qi
    import relire_foundation as f
    import relire_retrait as r
    from mesure_foundation import empreinte, exiger

    identite = f.lire(recu)
    exiger(identite["novaOS"] == TECH and identite["novaKernel"]["commit"] == KERNEL
           and identite["novaDrivers"]["commit"] == DRIVERS, "Révisions mesurées")
    from provenance import verifier
    autre = f.lire(observation)
    exiger(verifier(repo, autre, OBS) == verifier(repo, identite, TECH),
           "Identité des neuf fournisseurs")
    elf = f.lire(retrait / "provenance.json")["elf"]
    for root, revision, preuve in ((retrait, OBS, observation), (commun, TECH, recu)):
        digest = empreinte(preuve.read_bytes())
        p = f.lire(root / "provenance.json")
        exiger(p["revision"] == revision and p["recu"] == digest and p["elf"] == elf,
               "Provenance du démarrage")
        m = f.lire(root / "retrait.json")
        exiger({"PK", "KEK", "db", "dbx"} <= m["bases"].keys()
               and not m["avant_ouverture"] and m["copie_supprimee"]
               and m["verrou_libere"], "Cycle du magasin")
        exiger(all(f.lire(root / n / "controle.json")["verrou_libere"]
                   for n in p["images"]), "Libération par démarrage")
    a = r.campagne(retrait)
    b = f.campagne(commun)
    for root, valeur in ((retrait, a), (commun, b)):
        exiger(identique(valeur, (root / "resultats.json").read_bytes()), "Relecture divergente")
    exiger({f.lire(commun / c["profil"] / "controle.json")["noyau"] for c in b}
           == {a["noyau"]}, "Noyaux embarqués différents")
    resume = qi.verifier(retrait)
    resume.update(recu=empreinte(observation.read_bytes()), construction=TECH,
                  recu_construction=empreinte(recu.read_bytes()), noyau=a["noyau"], kernel=KERNEL, drivers=DRIVERS)
    for ligne, c in zip(resume["profils"], a["cas"], strict=True):
        o = f.lire(retrait / c["profil"] / "controle.json")["ovmf"]
        compteurs = o["compteurs_fin"]
        for d in (compteurs.values() if "interne" in compteurs else [compteurs]):
            exiger(d["wr_bytes"] == d["wr_operations"] == 0, "Écriture au témoin")
        ligne.update(trames=c["trames"], ecritures=0)
        if "donnees" in compteurs:
            ligne["lectures_voisin"] = compteurs["donnees"]["rd_operations"]
        if "retenus" in c:
            ligne["cadres_retenus"] = c["retenus"]
        for cycle, preuves in zip(ligne["retraits"], c.get("cycles", []), strict=True):
            cycle["nombre_annonces"] = len(preuves["annonces"])
            for k in ("remappages", "irq_invite", "cadres_rendus"):
                cycle[k] = preuves[k]
    resume["commun"] = [{k: c[k] for k in ("profil", "terminal", "trames", "livrees")
                         if k in c} for c in b]
    return resume


if __name__ == "__main__":
    if len(sys.argv) != 7:
        raise SystemExit("mesures.py DEPOT ASSEMBLAGE RECU_TECH RECU_OBSERVATION RETRAIT COMMUN")
    print(json.dumps(mesurer(*map(Path, sys.argv[1:])), indent=2, sort_keys=True))
