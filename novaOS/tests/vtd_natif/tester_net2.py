# SPDX-License-Identifier: MIT
"""Altérations en mémoire seulement. Le journal d'origine reste inchangé."""
from pathlib import Path
import re
import sys
from lire_net2 import verifier, exiger


def tester(s,niveau):
    verifier(s,niveau)
    cas = [re.sub(r"(?m)^(NET2|PROC).*?\n", "", s[s.index("NET2 debut"):])]
    # Conserver tout le témoin ancien pour vérifier le refus d'une trace sans raccord.
    cas[0]=s[:s.index("NET2 debut")]+cas[0]
    for g in (10,11):
        for mot in ("debut","trame","mesure","pilote","bilan","apres_sortie","fin"):
            ligne = re.search(rf"(?m)^NET2 {mot} g={g} .+\n",s)[0]
            cas.extend((s.replace(ligne,"",1),s.replace(ligne,ligne*2,1)))
        for pid in re.search(rf"NET2 debut g={g} intel=. pid=([\d,]+)",s)[1].split(","):
            for sens in (0,1):
                ligne = re.search(rf"NET2 trame g={g} pid={pid} sens={sens} [0-9a-f]+",s)[0]
                cas.append(s.replace(ligne,ligne[:-1]+str(int(ligne[-1]=="0")),1))
            cas.append(re.sub(rf"NET2 bilan g={g} pid={pid} .*empreinte=",r"\g<0>0",s,count=1))
            cas.append(s.replace(f"PROC pid={pid} niveau={niveau}",f"PROC pid={pid} niveau=noyau",1))
        for champ in ("credits","rendus_rx","plein","retenus_tx","retenus_rx","delai","ticks","reception","libres_apres"):
            cas.append(re.sub(rf"(NET2 \w+ g={g} .*?\b{champ}=)\d+",r"\g<1>0",s,count=1))
    for i,contre in enumerate(cas):
        exiger(contre!=s, f"mutation vide {i}")
        try:
            verifier(contre,niveau)
        except ValueError:
            continue
        raise AssertionError(f"mutation admise {i}")
    print(len(cas),"altérations refusées")


if __name__=="__main__":
    tester(Path(sys.argv[1]).read_text(),sys.argv[2])
