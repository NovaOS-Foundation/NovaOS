# SPDX-License-Identifier: MIT
"""Relire les preuves privées closes et produire une projection sans chemins locaux."""
import json
from pathlib import Path
import subprocess as sp
import sys
from types import ModuleType
from temoins import REV, KERNEL, DRIVERS, NET, RECU, V, exige, reçu, sha

ICI = Path(__file__).resolve().parent


def hôtes(a):
    reçu(a)
    p = V/"v025-raccord-famille/relire_lot.py"
    exige(sha(p)=="77e4b14e6a66dca90553a83ba939cb22fdf339487344f0f8d4edaa57203a925c", "lecteur hôte")
    s = p.read_text()
    for avant,après in [
        ("0ed68fc6db8c1674a595cc1d9228b7df1325379b",REV),
        ("c05bd53625aeaa4c105df13bcbb33488677d3a75",KERNEL),
        ("e4f86417a1c883184ce6ae2ea537f3563861a077",DRIVERS),
    ]:
        exige(s.count(avant)==1,avant)
        s = s.replace(avant,après)
    r = ModuleType("hotes_invite")
    r.__file__ = str(p)
    exec(compile(s,str(p),"exec"),r.__dict__)
    bilan = r.bilan(a)
    ancien = json.loads((p.parent/"resultats.json").read_bytes())
    for k in ("cas","courts","historiques"):
        exige(bilan[k]==ancien[k],k)
    return bilan


def chronologie(lignes,g):
    # L'oracle de relire.py a déjà contrôlé mots, valeurs, rangs et PID.
    # Vérifier aussi l'entrelacement de la première paire et la limite du tour.
    def positions(début):
        return [i for i,x in enumerate(lignes) if x.startswith(f"{début} g={g} ")]
    t = positions("NET2 trame")
    c = positions("ANX case")
    m = positions("NET2 mesure")
    exige(len(c)==24 and len(t)>=6 and len(m)==6,"effectifs")
    exige(t[0]<c[0]<t[1]<c[1]<t[2]<c[2]<c[3]<c[4]<c[5]<t[3]<c[6]<c[7]<t[4]<t[5],
          "première paire hors ordre")
    exige(m[2]<c[8]<c[-1]<m[3],"tour hors intervalle")


def invités(a,profil,mio):
    reçu(a)
    sys.path.insert(0,str(V/"v025-net4"))
    import preuves
    preuves.REV = REV
    sorties = []
    for machine,niveau in (("q35","Ring3"),("arm","EL0")):
        d = a/machine
        t = preuves.trial(a,machine,mio,profil,RECU)
        brut = sp.check_output([sys.executable,"-B",ICI/"relire.py",d/"serie.log",niveau,profil])
        exige(brut==(d/"bilan").read_bytes(),"nouvelle lecture")
        v = json.loads(brut)
        exige(v["sha256"]==t["serial"],"série")
        lignes = (d/"serie.log").read_text().splitlines()
        for cycle in t["cycles"]:
            g = cycle["generation"]
            chronologie(lignes,g)
            déplacées = list(lignes)
            i = next(i for i,x in enumerate(lignes) if x.startswith(f"ANX case g={g} "))
            x = déplacées.pop(i)
            j = next(j for j,x in enumerate(déplacées) if x.startswith(f"NET2 trame g={g} "))
            déplacées.insert(j,x)
            try:
                chronologie(déplacées,g)
            except ValueError:
                continue
            raise ValueError("dépôt avant émission non détecté")
        v["refus_ordre"] = len(t["cycles"])
        if sorties:
            exige(sorties[0]["baux"]==v["baux"],"écart entre ISA")
        sorties.append({**v, **{k:t[k] for k in ("MiB","build","image","bail","contre","negatifs","cycles")}})
    return sorties


if __name__=="__main__":
    a = Path(sys.argv[1]).resolve()
    résultat = dict(revision=REV,kernel=KERNEL,drivers=DRIVERS,net=NET,recu=RECU)
    for nom in sys.argv[2:]:
        if nom=="hotes":
            résultat[nom] = hôtes(a/nom)
        elif nom in ("net4","net3","grand"):
            résultat[nom] = invités(a/nom,"net3" if nom=="net3" else "net4",4096 if nom=="grand" else 384)
        else:
            raise ValueError(nom)
    print(json.dumps(résultat,indent=2,sort_keys=True,ensure_ascii=False))
