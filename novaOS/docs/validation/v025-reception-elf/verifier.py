# SPDX-License-Identifier: MIT
"""Régressions de lecture hors ligne sur les ELF originaux de la comparaison."""
from pathlib import Path
import sys
import analyser
import attribuer

def verifier(dossier, repo):
    bilan = attribuer.analyse(dossier, repo)
    nom = "OS-build/passif/live-admission-a8"
    x = dossier/"corrigeBuild"/nom
    h, data, _ = analyser.lire(x)
    texte = h["load"][1]
    code = attribuer.instructions(x, texte, data)
    # Le dernier octet précède directement la tabulation de llvm-objdump.
    assert code[0xffffffff8000119a][0] == bytes.fromhex("49 bb 00 00 00 00 00 00 00 80")
    # Le déplacement précède aussi un immédiat de quatre octets.
    lignes = bilan[nom]["text"]["references"]
    r, = [r for r in lignes if r[1] == "0xffffffff8010367b"]
    assert r[:5] == ["rip","0xffffffff8010367b","0xffffffff80103e4b",
                     "0xffffffff80587300","0xffffffff80587300"]
    assert r[5].endswith("00000000") and r[6].endswith("00000000") and r[5] != r[6]
    for nom, legende in bilan.items():
        for origine in ("corrigeBuild","candidatBuild"):
            fichier = dossier/origine/nom
            if nom.endswith(".elf"):
                continue
            brut = analyser.lire(fichier)[0]
            nu = analyser.lire(fichier.with_suffix(".stripped"))[0]
            assert all(brut[k] == nu[k] for k in ("isa","type","entry","load"))
    assert not bilan["products/modele.elf"]
    print("OK : décodage complet, RIP suivi d'un immédiat, 10 comparaisons brut/dépouillé")

if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Assertions requises")
    verifier(*map(Path,sys.argv[1:]))
