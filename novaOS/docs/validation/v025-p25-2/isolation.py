# SPDX-License-Identifier: MIT
"""Comparer les archives originales et les deux passages invités sans extrapolation physique."""
from pathlib import Path
import hashlib
import json
import re
import sys

def require(ok, label):
    if not ok:
        raise ValueError(label)


def pairs(items):
    require(len(dict(items)) == len(items), "clé JSON répétée")
    return dict(items)


def read(old, new):
    def load(root, key):
        return json.loads((root / (key + ".json")).read_text(), object_pairs_hook=pairs)

    def log(key):
        return (new / key).read_text()

    def digest(data):
        return hashlib.sha256(data).hexdigest()

    rev = "f21839d5db7aeabb408db93c433eec0e4dd889a7"
    tech = load(new, "tech")
    require(tech["novaOS"] == rev and
            tech["novaDrivers"]["commit"] == "57cb9e550a2b9efadfbc969928fd54fc7d04700a" and
            tech["novaKernel"]["commit"] == "ccd2d20b7d363c9298a47f24ea80fe9200d0226b", "composition")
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
    return rows


if __name__ == "__main__":
    print(json.dumps(read(Path(sys.argv[1]), Path(sys.argv[2])), indent=2))
