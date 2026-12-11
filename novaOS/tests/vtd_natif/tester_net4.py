# SPDX-License-Identifier: MIT
"""Contre-épreuves sur copies en mémoire. Aucun accès aux magasins."""
from pathlib import Path
import re
import sys
from isolation_q35 import relire
from lire_net2 import exiger


def verifier(texte, niveau):
    r = relire(texte, niveau)
    cycles = r.get("net4", [])
    exiger(len(cycles) == 10, "profil NET4 obligatoire")
    exiger([x["reprise_de"] for x in cycles if x["reprise_de"]] == [12, 13, 16, 17], "reprises")
    exiger([x["generation"] for x in cycles if x["sortie_imposee"]] == [12, 13, 16, 17], "sorties")
    return r


def tester(s, niveau):
    verifier(s, niveau)
    nombre = 0

    def refus(t):
        nonlocal nombre
        exiger(s != t, "mutation vide")
        try:
            verifier(t, niveau)
        except ValueError:
            nombre += 1
            return
        raise AssertionError(f"mutation admise {nombre}")

    refus(re.sub(r"(?m)^NET4 .*\n", "", s))
    refus(s.replace("NET4 fin retenus=4", "NET4 fin retenus=3"))
    for m in re.finditer(r"(?m)^NET4 .+\n", s):
        ligne = m[0]
        refus(s[:m.start()] + s[m.end():])
        refus(s[:m.start()] + ligne + s[m.start():])
        for champ in re.finditer(r"=([^ \n]+)", ligne):
            i = m.start()+champ.start(1)
            refus(s[:i]+"x"+s[i:])
    for g in range(10,20):
        ids = re.search(rf"NET2 debut g={g} intel=. pid=([\d,]+)",s)[1].split(",")
        for p in ids:
            for sens in (0,1):
                prefix = f"NET2 trame g={g} pid={p} sens={sens} "
                refus(s.replace(prefix,prefix+"ff",1))
        for champ in ("pages","blocs","octets","libres"):
            m = re.search(rf"(?m)^NET4 tas g={g} .*?{champ}=(\d+),(\d+)",s)
            for k in (1,2):
                refus(s[:m.start(k)] + str(int(m[k])+1) + s[m.end(k):])
        # Solde local toujours juste, rupture entre deux baux.
        m = re.search(rf"(?m)^NET4 tas g={g} .*?blocs=(\d+),(\d+)",s)
        refus(s[:m.start(1)] + f"{int(m[1])+1},{int(m[2])+1}" + s[m.end(2):])
        for genre in ("pilote","bilan","courtier","retrait","apres_sortie","fin"):
            refus(re.sub(rf"(?m)^NET[23] {genre} g={g} .+\n","",s,count=1))
        if g in (14,15,18,19):
            ligne = re.search(rf"(?m)^NET4 ancien g={g} .+\n",s)[0]
            refus(ligne+s.replace(ligne,"",1))
            refus(s.replace(f"origine={g-2} op=",f"origine={g} op="))
        if g in (12,13,16,17):
            refus(s.replace(f"NET4 arret g={g} ",f"PROC pid={ids[1]} niveau={niveau} pc=0x1 sortie=125\nNET4 arret g={g} "))
            refus(s.replace(f"NET3 retrait g={g} portails=revoques cadre=retenu",f"NET3 retrait g={g} portails=revoques cadre=rendu"))
    for avant, apres in (
        ("TIT reserve g=2 ", "TIT reserve g=3 "),
        ("TIT refus g=3 ", "manque "),
        ("inhibe=1 depots=0", "inhibe=1 depots=1"),
        ("motif=Demande rendus=259", "motif=Sortie rendus=259"),
        ("etat=Ouvert mort=false", "etat=Attente(Sortie) mort=false"),
        ("etat=Attente(Sortie) mort=true", "etat=Attente(Sortie) mort=false"),
        ("sortie=125 motif=Sortie", "sortie=0 motif=Sortie"),
        ("motif=Revocation rendus=260", "motif=Revocation rendus=259"),
        ("garde=perdue rendus=0 retenus=259", "garde=perdue rendus=259 retenus=0"),
    ):
        refus(s.replace(avant, apres, 1))
    solde = next(x for x in s.splitlines(keepends=True) if x.startswith("TIT solde g=9 "))
    refus(s.replace(solde, solde + solde, 1))
    print(nombre, "altérations refusées")


if __name__ == "__main__":
    tester(Path(sys.argv[1]).read_text(),sys.argv[2])
