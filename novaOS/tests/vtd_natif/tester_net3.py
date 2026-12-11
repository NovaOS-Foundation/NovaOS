# SPDX-License-Identifier: MIT
"""Relire obligatoirement les douze baux et refuser les divergences par rôle."""
from pathlib import Path
import re
import sys
from isolation_q35 import relire
from lire_net2 import exiger


def verifier(s, niveau):
    r = relire(s, niveau)
    exiger(len(r.get("net3", [])) == 12, "profil courtier obligatoire")
    return r


def tester(s, niveau):
    verifier(s, niveau)
    nombre = 0

    def refuser(t):
        nonlocal nombre
        exiger(t != s, "mutation vide")
        try:
            verifier(t, niveau)
        except ValueError:
            nombre += 1
            return
        raise AssertionError("altération admise")

    refuser(re.sub(r"(?m)^NET3 .*\n", "", s))
    refuser(s.replace("retenus=4 anciens=7", "retenus=1 anciens=7"))
    for g in range(14,22):
        for genre in ("pilote","bilan","retrait"):
            refuser(re.sub(rf"(?m)^NET[23] {genre} g={g} .+\n","",s, count=1))
        if g>=16:
            refuser(re.sub(rf"(?m)^NET2 trame g={g} .+\n","",s,count=1))
    for g in range(10, 14):
        ids = re.search(rf"NET2 debut g={g} intel=. pid=([\d,]+)", s)[1].split(",")
        for genre in ("debut", "trame", "mesure", "pilote", "bilan", "courtier", "apres_sortie", "retrait", "fin"):
            ligne = re.search(rf"(?m)^NET[23] {genre} g={g} .+\n", s)[0]
            refuser(s.replace(ligne, "", 1))
            refuser(s.replace(ligne, ligne*2, 1))
        for pid in ids:
            for sens in (0, 1):
                prefix = f"NET2 trame g={g} pid={pid} sens={sens} "
                refuser(s.replace(prefix, prefix+"ff", 1))
            marker = f"PROC pid={pid} niveau={niveau}"
            refuser(s.replace(marker, marker+"x", 1))
        for champ in ("credits", "rendus_rx", "retenus_tx", "retenus_rx", "delai", "ticks", "reception",
                      "ancienne", "lien", "en_vol", "portails", "cadre"):
            refuser(re.sub(rf"(NET[23] \w+ g={g} .*?\b{champ}=)", r"\g<1>x", s, count=1))
        for qui in ("courtier", "bilan"):
            refuser(re.sub(rf"(NET[23] {qui} g={g} .*?empreinte=)", r"\g<1>0", s, count=1))
    print(nombre, "altérations refusées")


if __name__ == "__main__":
    tester(Path(sys.argv[1]).read_text(), sys.argv[2])
