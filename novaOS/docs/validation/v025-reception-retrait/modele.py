# SPDX-License-Identifier: MIT
"""Complément ciblé au lecteur de la réception ELF pour le produit autonome modele.elf."""
from collections import Counter
import json
from pathlib import Path
import re
import runpy
import sys


def verifier(ancien, commun, lecteur):
    sys.path.insert(0, str(lecteur.parent))
    m = runpy.run_path(str(lecteur))
    analyser = m["analyser"]
    exiger = m["exiger"]

    def charger(racine):
        f = racine / "products/modele.elf"
        h, brut, _ = analyser.lire(f)
        texte, ro, rw = h["load"]
        exiger([texte["flags"], ro["flags"], rw["flags"]] == [5, 4, 6], "permissions")
        code = m["instructions"](f, texte, brut)
        # Régression des adresses à sept chiffres précédées d'un espace.
        exiger(len(code) == 7019 and next(iter(code)) == 0x1000000 and
               code[0x1000000][0] == bytes.fromhex("e8 4d 06 00 00"), "décodage bas")
        return code, ro["va"], brut[ro["offset"]:ro["offset"]+ro["filesz"]]

    (x, debut, u), (y, apres, v) = map(charger, (ancien, commun))
    exiger(debut == apres and x.keys() == y.keys(), "adresses de code")
    deltas, adresses, n = Counter(), [], 0
    for ip, (g, texte) in x.items():
        d, suite = y[ip]
        if g == d:
            continue
        def adresse(t):
            if "(%rip)" in t:
                return int(t.split("# 0x")[1], 16)
            return int(re.search(r"0x([0-9a-f]+)", t).group(1), 16)
        p, q = adresse(texte), adresse(suite)
        exiger(len(g) == len(d) and texte.split()[0] == suite.split()[0], hex(ip))
        exiger(("%rip" in texte) == ("%rip" in suite), "forme")
        rel = ip+len(g) if "%rip" in texte else 0
        left, right = ((t-rel).to_bytes(4, "little", signed=True) for t in (p, q))
        i = g.index(left)
        exiger(d == g[:i]+right+g[i+4:] and 0 <= p-debut < len(u)
               and 0 <= q-debut < len(v), (hex(ip), hex(p), hex(q)))
        adresses.append((hex(ip), hex(p), hex(q)))
        deltas[q-p] += 1
        n += sum(a != b for a, b in zip(g, d, strict=True))
    exiger(len(adresses) == 123 and n == 131, "couverture du texte")
    return dict(instructions=len(x), modifiees=len(adresses), octets=n,
                decalages=dict(deltas), adresses=adresses)


if __name__ == "__main__":
    print(json.dumps(verifier(*map(Path, sys.argv[1:])), indent=2, sort_keys=True))
