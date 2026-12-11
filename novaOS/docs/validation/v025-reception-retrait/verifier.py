# SPDX-License-Identifier: MIT
"""Régressions hors ligne de la réception. Ne modifie aucun produit."""
import hashlib
import json
from pathlib import Path
import runpy
import struct
import sys


def verifier(a, ancien, kernel):
    sys.path.insert(0, str(a))
    import analyser
    import modele
    m = runpy.run_path(str(a / "attribuer-fin.py"))
    lire = lambda f: json.loads((a / f).read_bytes())
    elf = lire("commun.json")
    assert len(elf) == 6 and elf == lire("produits.json")
    assert lire("compare.json").keys() == elf.keys()
    for nom, refs in elf.items():
        for phase, cle in (("corrigeBuild", "temoin"), ("candidatBuild", "candidat")):
            p = a / phase / nom
            assert hashlib.sha256(p.read_bytes()).hexdigest() == refs[cle]
            if nom.endswith(".elf"):
                continue
            assert hashlib.sha256(p.with_suffix(".stripped").read_bytes()).hexdigest() == refs["sha_"+cle]
        if nom.endswith(".elf"):
            continue
        for dossier in (ancien, a/"corrigeBuild", a/"candidatBuild"):
            p = dossier / nom
            x, y = [analyser.lire(f)[0] for f in (p, p.with_suffix(".stripped"))]
            assert all(x[k] == y[k] for k in ("isa", "entry", "type", "load"))
    assert modele.verifier(ancien, a/"corrigeBuild", a/"attribuer-fin.py")["modifiees"] == 123
    resultat = m["analyse"](a, kernel)
    assert resultat == lire("attribution3.json")
    assert not resultat["products/arm"] and not resultat["products/modele.elf"]
    for nom in ("OS-build/passif/live-admission-a8", "OS-build/passif/photo-decodeurs"):
        r = resultat[nom]
        assert len(r["table"]) == 89
        x, y = (a/d/nom for d in ("corrigeBuild", "candidatBuild"))
        gx, u, _ = analyser.lire(x)
        gy, v, _ = analyser.lire(y)
        g = gx["load"][2]
        (touches, destinations), texte = m["deplacements"](x,y,gx["load"][1],gy["load"][1],u,v)
        assert texte == r["text"]
        j = min(int(p,16) for p in r["table"]) + g["offset"]
        if nom.endswith("live-admission-a8"):
            assert j - g["offset"] == 0x40da30
        # Destination réelle mais d'un rang différent puis adresse hors code.
        def mot(buf, i):
            return struct.unpack_from("<Q", buf, i)[0]
        autre = next(mot(v, i) for i in range(j+8,j+89*8,8) if mot(v, i) != mot(v,j))
        assert autre in destinations
        for valeur in (autre, 0):
            copie = bytearray(v)
            struct.pack_into("<Q", copie, j, valeur)
            try:
                m["lignes"](g,u,copie,kernel,(touches,destinations,{}))
            except ValueError as e:
                assert e.args[0][0] == hex(j-g["offset"])
            else:
                raise ValueError("pointeur incohérent accepté")
    print("OK : 15 dérivés vérifiés, adresses courtes, deux tables de 89 cibles, quatre mutations refusées")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Assertions requises")
    verifier(*map(Path,sys.argv[1:]))
