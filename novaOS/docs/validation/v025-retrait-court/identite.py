# SPDX-License-Identifier: MIT
"""Comparer les deux assemblages complets avant toute construction."""
import hashlib
import json
import os
from pathlib import Path
import stat
import sys


def exiger(ok, objet):
    if not ok:
        raise ValueError(objet)


def inventaire(racine):
    sortie = {}
    for p in sorted(racine.rglob("*")):
        m = p.lstat().st_mode
        if stat.S_ISDIR(m):
            continue
        exiger(stat.S_ISREG(m) or stat.S_ISLNK(m), p)
        octets = os.fsencode(os.readlink(p)) if stat.S_ISLNK(m) else p.read_bytes()
        sortie[p.relative_to(racine).as_posix()] = [
            oct(m), len(octets), hashlib.sha256(octets).hexdigest()]
    return sortie


def comparer(ancien, nouveau):
    recu = "components/.novacoreutils.json"
    a, b = [json.loads((p / recu).read_bytes()) for p in (ancien, nouveau)]
    noms = set("novaOS coreutils novaFS novaSDK novaKernel novaDrivers novaShell novaNet novaAuth novaKeyStore".split())
    exiger(a.keys() == b.keys() == noms, "fournisseurs")
    exiger(a["novaOS"] == "5d6146e548ca5f0bd710904f36308415e86c9fb5" and
           b["novaOS"] == "1c2ae7d8f25ab38068b7c4c63851a461a96117d1", "révisions")
    exiger(a["novaDrivers"]["commit"] == "66ba20d51eabd7b7817a426c7fa557863551609b" and
           b["novaDrivers"]["commit"] == "1f06b218a384a04feb01ea3ddfb92acab393b17d", "pilote")
    # Les deux reçus ont été vérifiés chacun par l'assembleur. Les preuves
    # de chemins Git de l'intégrateur changent avec sa racine.
    for r in (a, b):
        for k in ("novaNet", "novaAuth", "novaKeyStore"):
            exiger(r[k].pop("novaOS") == r["novaOS"], k)
        exiger(r["novaNet"]["providers"].pop("NovaDrivers") == r["novaDrivers"]["commit"], "composition")
        for k in ("novaAuth", "novaKeyStore", "novaDrivers"):
            h = r[k].pop("history")
            exiger(h.keys() == {"commit", "trees"} and
                   hashlib.sha1(b"commit %d\0" % (len(h["commit"]) // 2) +
                                bytes.fromhex(h["commit"])).hexdigest() == r["novaOS"], k)
    exiger({k for k in noms if a[k] != b[k]} == {"novaOS", "novaDrivers"}, "reçus")
    x, y = inventaire(ancien), inventaire(nouveau)
    exiger(x.keys() == y.keys(), "périmètre")
    delta = {k: [x[k], y[k]] for k in x if x[k] != y[k]}
    permis = {recu, "components/.novacoreutils.sha256", "components/novadrivers.lock.json"}
    permis.update("novaOS/tests/ethernet_pci/" + n for n in ("modele.rs", "files7.rs", "partage.rs"))
    exiger(delta.keys() == permis, sorted(delta))
    exiger(all(u[0] == v[0] for u, v in delta.values()), "modes")
    commun = {k: v for k, v in x.items() if k not in delta}
    return dict(base=a["novaOS"], mesure=b["novaOS"], delta=delta, identiques=len(commun),
                commun_sha256=hashlib.sha256(json.dumps(commun, sort_keys=True).encode()).hexdigest())


if __name__ == "__main__":
    print(json.dumps(comparer(*map(Path, sys.argv[1:])), indent=2, sort_keys=True))
