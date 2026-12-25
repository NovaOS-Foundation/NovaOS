# SPDX-License-Identifier: MIT
"""Relire les pièces privées du passage mesuré. Aucune entrée matérielle."""
import hashlib
import json
from pathlib import Path
import re
import sys


def require(ok, label):
    if not ok:
        raise ValueError(label)


def verify_bases(store, *, q35):
    expected = {"PK", "KEK", "db", "dbx"}
    if q35:
        expected.update(("SecureBootEnable", "CustomMode"))
    before = store["avant"]["bases"]
    require(set(before) == expected and before == store["apres"]["bases"], "bases")


def read(root):
    here = Path(__file__).resolve().parent
    def load(name):
        return json.loads((root / (name + ".json")).read_text())

    def log(name):
        return (root / name).read_text()

    def builds(name):
        pairs = [json.loads(line) for line in log(name).splitlines()
                 if line.startswith('{"acteur.elf":')]
        require(len(pairs) == 2, name)
        return dict(zip(("q35", "arm"), pairs))

    for line in (here / "photos.sha256").read_text().splitlines():
        digest, photo = line.split()
        require(photo in ("IMG_5742.HEIC", "IMG_5743.HEIC") and
                hashlib.sha256((root / photo).read_bytes()).hexdigest() == digest, photo)
    rev = "db8f42c0e27b73a8a64747faafbfde5b4c36db64"
    tech = load("tech")
    require(tech["novaOS"] == rev, "assemblage")
    require(tech["novaDrivers"]["commit"] == "627789da558e092657d367536920fa60aaa39afc", "pilotes")
    require(tech["novaKernel"]["commit"] == "611a839e372d97808c9aa6c6f798a5481b02779b", "noyau")
    built = builds("tech-build")
    q, retire = load("q35/controle"), load("q35/retrait")
    arm, x = load("arm/controle"), load("q35/entrees")
    require(x["revision"] == arm["revision"] == rev, "invités")
    require(all(x[k] == v for k, v in built["q35"].items()), "binaires Q35")
    require(built["arm"] == {"acteur.elf": arm["acteur"], "novaos": arm["kernel"],
                             ".novacoreutils.json": arm["recu"]}, "binaires Arm")
    require(q["verrou_libere"] and retire["copie_supprimee"] and retire["verrou_libere"]
            and arm["retrait"] and arm["verrou"]["liberation"] and arm["avant"] == arm["apres"],
            "retrait")
    verify_bases(q["ovmf"], q35=True)
    verify_bases(arm["controle"], q35=False)
    rows = {}
    for name, result in (("q35", q["ovmf"]["resultat"]), ("arm", arm["resultat"])):
        require(result == dict(cycles=9, processus=18, restitues=2, retenus=7), name)
        require(log(name + "/negatifs").strip() == str(result) + " 30 altérations refusées", name)
        serial = log(name + "/serie.log")
        require(serial.count(" op=5 phase=Libre resultat=Ok(128)") == 9, name)
        rows[name] = dict(result, alterations_refusees=30,
                          serie_sha256=hashlib.sha256((root / name / "serie.log").read_bytes()).hexdigest())
    for name, counts in [("host", [(40, 2)] * 2 + [(8, 0)] * 2), ("dmar", [(1, 0)] * 2)]:
        got = re.findall(r"test result: ok\. (\d+) passed; 0 failed; (\d+) ignored;", log(name))
        require([(int(a), int(b)) for a, b in got] == counts, name)
    for name, counts in [("chaine", [2]), ("communs", [9]), ("abi", [9, 5])]:
        require([int(i) for i in re.findall(r"Ran (\d+) tests in .*?s\s+OK\b", log(name))] == counts, name)
    require("257 fonctions, 17 domaines, 48 sélecteurs" in log("abi"), "registre")
    require((root / "trajets.json").read_bytes() ==
            (here.parents[1] / "v025-trajets/trajets.json").read_bytes(), "trajets")
    return dict(revision=rev, temoins_compiles=builds("base-build"), candidat=built, invites=rows,
                verrous={k: tech[k]["lock_sha256"] for k in ("novaDrivers", "novaKernel")},
                outils={Path(line.split(maxsplit=1)[1]).name: line.split()[0]
                        for line in log("outils").splitlines()})


if __name__ == "__main__":
    print(json.dumps(read(Path(sys.argv[1])), indent=2, sort_keys=True))
