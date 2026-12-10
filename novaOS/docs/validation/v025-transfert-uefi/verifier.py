# SPDX-License-Identifier: MIT
"""Comparer les archives originales et les deux passages invités sans extrapolation physique."""
from pathlib import Path
import hashlib
import json
import re
import sys

from archives import pairs, require


def read(old, new):
    def load(root, key):
        return json.loads((root / (key + ".json")).read_text(), object_pairs_hook=pairs)

    def log(key):
        return (new / key).read_text()

    def digest(data):
        return hashlib.sha256(data).hexdigest()

    rev = "0fc01322d6ac62b7383fa4c23615327c322cdf3a"
    tech = load(new, "tech")
    require(tech["novaOS"] == rev and
            tech["novaDrivers"]["commit"] == "cc88f55862b0c1f98bc82041ff73ed849abf39b3" and
            tech["novaKernel"]["commit"] == "611a839e372d97808c9aa6c6f798a5481b02779b", "composition")
    builds = [json.loads(s) for s in log("tech-build").splitlines() if s.startswith('{"acteur.elf":')]
    require(len(builds) == 2, "constructions")
    q, retire = load(new, "q35/controle"), load(new, "q35/retrait")
    x, arm = load(new, "q35/entrees"), load(new, "arm/controle")
    require(x["revision"] == arm["revision"] == rev, "révision invitée")
    require(all(x[k] == v for k, v in builds[0].items()), "Q35")
    require(builds[1] == {"acteur.elf": arm["acteur"], "novaos": arm["kernel"],
                          ".novacoreutils.json": arm["recu"]}, "Arm")
    require(all(d[".novacoreutils.json"] == digest((new / "tech.json").read_bytes())
                for d in builds), "reçu")
    require(q["verrou_libere"] and retire["copie_supprimee"] and retire["verrou_libere"]
            and arm["retrait"] and arm["verrou"]["liberation"] and arm["avant"] == arm["apres"],
            "retrait")
    for store, more in [(q["ovmf"], {"SecureBootEnable", "CustomMode"}), (arm["controle"], set())]:
        keys = store["avant"]["bases"]
        require(set(keys) == {"PK", "KEK", "db", "dbx"} | more and
                keys == store["apres"]["bases"], "bases")
    rows = {}
    for isa, result in (("q35", q["ovmf"]["resultat"]), ("arm", arm["resultat"])):
        require(result == dict(cycles=9, processus=18, restitues=2, retenus=7), isa)
        require(log(isa + "/negatifs").strip() == str(result) + " 30 altérations refusées", isa)
        def lines(root):
            return [s for s in (root / isa / "serie.log").read_bytes().splitlines(keepends=True)
                    if s.startswith(b"BAIL ")]
        current = lines(new)
        require(current == lines(old) and len(current) == 1771, "écart BAIL")
        for marker, count in [(b"op=8 phase=Arret resultat=Ok(128)", 4),
                              (b"op=8 phase=ArretIncomplet resultat=Ok(128)", 1),
                              (b"op=3 phase=Ferme resultat=Ok(128)", 2),
                              (b"op=3 phase=Incertain resultat=Err(12)", 3)]:
            require(sum(marker in s for s in current) == count, str(marker))
        rows[isa] = dict(result, alterations_refusees=30,
                         bail_sha256=digest(b"".join(current)),
                         serie_sha256=digest((new / isa / "serie.log").read_bytes()))
    for key, counts in [("host", [(40, 2)] * 2 + [(8, 0)] * 2),
                        ("extra", [(5, 0)] * 2), ("dmar", [(1, 0)] * 2)]:
        got = re.findall(r"test result: ok\. (\d+) passed; 0 failed; (\d+) ignored;", log(key))
        require([(int(a), int(b)) for a, b in got] == counts, key)
    for key, counts in [("chaine", [2]), ("communs", [9]), ("abi", [9, 5])]:
        require([int(i) for i in re.findall(r"Ran (\d+) tests in .*?s\s+OK\b", log(key))] == counts, key)
    require("257 fonctions, 17 domaines, 48 sélecteurs" in log("abi"), "registre")
    require((new / "trajets.json").read_bytes() == (old / "trajets.json").read_bytes(), "trajets")
    require(log("ancien").count("accepté malgré génération différente") == 2, "témoin historique")
    return dict(revision=rev, constructions=dict(zip(("q35", "arm"), builds)), invites=rows,
                verrous={k: tech[k]["lock_sha256"] for k in ("novaDrivers", "novaKernel")},
                outils={Path(line.split(maxsplit=1)[1]).name: line.split()[0]
                        for line in log("outils").splitlines()})


if __name__ == "__main__":
    print(json.dumps(read(*map(Path, sys.argv[1:])), indent=2, sort_keys=True))
