# SPDX-License-Identifier: MIT
"""Relire les deux exécutions et comparer uniquement le flux BAIL au retrait EFI précédent."""
from hashlib import sha256
import json
from pathlib import Path
import sys


def exiger(ok, motif):
    if not ok:
        raise ValueError(motif)


def uniques(paires):
    objet = dict(paires)
    exiger(len(objet) == len(paires), "Champ JSON répété")
    return objet


def charger(p):
    return json.loads(p.read_bytes(), object_pairs_hook=uniques)


def bilan(ancien, courant):
    rev = "afe2c49f3ddb6ae1d2c7d7f7dd351d06a6037418"
    recu = courant / "tech.json"
    tech = charger(recu)
    exiger(tech["novaOS"] == rev and
           tech["novaDrivers"]["commit"] == "a2e6093b33826036e8c3f98362233be273d988d0" and
           tech["novaKernel"]["commit"] == "4e28428996139e07cd8da9f5fc9a58bcde0bdacb", "Sources")
    exiger(charger(ancien / "tech.json")["novaOS"] ==
           "0366d91813ca0de08e2aa53bd6258ffa8a3f6a1e", "Témoin")
    builds = [json.loads(s, object_pairs_hook=uniques)
              for s in (courant / "tech-build").read_text().splitlines()
              if s.startswith('{"acteur.elf":')]
    exiger(len(builds) == 2, "Constructions")
    q = charger(courant / "q35/controle.json")
    r = charger(courant / "q35/retrait.json")
    x = charger(courant / "q35/entrees.json")
    a = charger(courant / "arm/controle.json")
    exiger(x["revision"] == a["revision"] == rev, "Révisions")
    exiger(q["verrou_libere"] and r["copie_supprimee"] and r["verrou_libere"]
           and a["retrait"] and a["verrou"]["liberation"] and a["avant"] == a["apres"], "Retrait")
    sorties = {}
    cas = [
        ("q35", q["ovmf"], x, {"CustomMode", "SecureBootEnable"}),
        ("arm", a["controle"], {"acteur.elf": a["acteur"], "novaos": a["kernel"],
                                ".novacoreutils.json": a["recu"]}, set()),
    ]
    for build, (isa, controle, entree, autres) in zip(builds, cas, strict=True):
        exiger(set(build) == {"acteur.elf", "novaos", ".novacoreutils.json"}
               and build[".novacoreutils.json"] == sha256(recu.read_bytes()).hexdigest()
               and all(entree[k] == v for k, v in build.items()), "Entrées")
        bases = controle["avant"]["bases"]
        exiger(set(bases) == {"PK", "KEK", "db", "dbx"} | autres
               and bases == controle["apres"]["bases"], "Bases")
        resultat = (q["ovmf"] if isa == "q35" else a)["resultat"]
        exiger(resultat == dict(cycles=9, processus=18, restitues=2, retenus=7), "Cycles")
        exiger((courant / isa / "negatifs").read_text().strip() ==
               str(resultat) + " 30 altérations refusées", "Contre-épreuves")

        def bail(racine):
            return [s for s in (racine / isa / "serie.log").read_bytes().splitlines(keepends=True)
                    if s.startswith(b"BAIL ")]

        lignes = bail(courant)
        exiger(len(lignes) == 1771 and lignes == bail(ancien), "Flux BAIL")
        sorties[isa] = dict(resultat, **build, bail_sha256=sha256(b"".join(lignes)).hexdigest())
    return sorties


if __name__ == "__main__":
    print(json.dumps(bilan(*map(Path, sys.argv[1:])), indent=2, sort_keys=True))
