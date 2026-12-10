# SPDX-License-Identifier: MIT
"""Relire la programmation RAM. Les dépôts sont des tentatives, y compris sans effet."""
from pathlib import Path
import hashlib
import json
import re
import sys

ICI = Path(__file__).resolve().parent
J = ICI.parent / "v025-retrait-court"
sys.path.insert(0, str(J))
import relire as court

egal = court.egal
NON = "SansGardeAnneaux SansTitreAnneaux AncienPlan LargeurAnneau OrdreAnneaux AdresseVoisine DernierMot".split()
ACTIFS = "Aucune CauseFinale PretExterne TardApresRetour PertePilote".split()
CAS = ["Aucune"] + NON + "PerteGardeAnneaux EcritureIncertaine LectureAnneau DeriveAnneaux PerteReponse".split() + ACTIFS[1:]
TGP = [(0x3800,4096),(0x3804,0),(0x3808,4096),(0x3810,0),(0x3818,0),
       (0x2800,8192),(0x2804,0),(0x2808,4096),(0x2810,0),(0x2818,0)]
ALX = [(0x1544,0),(0x1580,4096),(0x1584,256),(0x1540,0),(0x1550,8192),
       (0x1560,256),(0x1564,2048),(0x1568,12288),(0x1578,256)]


def attendus(alx, faute):
    if faute in NON:
        return []
    mots = ALX if alx else TGP
    seq = []
    for i, (o, v) in enumerate(mots, 1):
        seq.append(f"DEPOT {o:04x} 32 {v:08x}")
        if (faute, i) in [("PerteGardeAnneaux",3),("EcritureIncertaine",4)]:
            return seq
        if faute == "LectureAnneau" and i == 2:
            return seq + [f"RELU {o:04x} absent"]
        seq.append(f"RELU {o:04x} {v:08x}")
    for o, v in mots:
        if faute == "DeriveAnneaux" and o == (0x1580 if alx else 0x3800):
            return seq + [f"RELU {o:04x} 00000000"]
        seq.append(f"RELU {o:04x} {v:08x}")
    if alx:
        image = [v for _, v in ALX]
        if faute == "ChargeEtrangere":
            image[1] = 0
        seq.extend(["DEPOT 1534 32 00000001",
                    "CHARGE absente" if faute == "SansCharge" else f"CHARGE {image}"])
    return seq


def verifier(bloc, profil, faute):
    alx = profil == "AlxB0"
    pages = 258 + int(alx)
    actif = faute in ACTIFS
    reserve = faute != "Aucune"
    perdu = faute == "PertePilote"
    invalide = actif and not perdu
    oui = court.oui
    egal(bloc[0], f"FILES7 debut profil={profil} panne={faute} mio=384 inc=5 e=6 pages={pages} reprise=false")
    mots = attendus(alx, faute)
    egal(bloc[1:1+len(mots)], mots)
    e, l, c = [sum(x.startswith(k) for x in mots) for k in ("DEPOT ", "RELU ", "CHARGE ")]
    egal(bloc[-1], f"ANNEAUX {profil} {faute} inc=5 e=6 depots={e} lectures={l} charges={c} arme={oui(actif)} reserve={oui(reserve)} voisin=ok")
    fins = [f"FILES7 fin cpu=false dma={oui(not invalide)} route=false iec={oui(invalide)} iotlb={oui(invalide)} reserve={oui(reserve)} dettes={oui(reserve)} voisin=ok"]
    if reserve:
        prets = [257] if perdu else [2] if actif else []
        autres = [2] if faute == "PretExterne" else []
        fins.append(f"FILES7 conservation prets={prets} autres={autres} pages={pages} admission=refusee")
    egal([x for x in bloc if x.startswith(("FILES7 fin ", "FILES7 conservation "))], fins)
    lignes = [x for x in bloc if x.startswith("COURT ")]
    egal(len(lignes), 1)
    if invalide:
        court.verifier_bloc([x for x in bloc if x.startswith(("FILES7 ","COUPE ","BUS ","COURT ",profil+" "))],
                            profil, 5, faute, (1,1,1))
    else:
        egal(lignes[0].split()[:4], ["COURT",profil,"384",faute])
        v = court.precedent.champs(" ".join(lignes[0].split()[4:]))
        for k, valeur in dict(inc=5,e=6,origine=oui(perdu),pages=pages,conservees=pages,
                              reserve="true",voisin="ok",lectures=0).items():
            egal(v[k], str(valeur))
        for k in ("tx_obs","rx_obs"):
            egal(v[k], "257,256,256" if perdu else "0,0,0")
    return [profil, faute, e, l, c, actif, pages if reserve else 0]


def lire(texte):
    egal(len(re.findall(r"^test result: ok\. 1 passed; 0 failed;", texte, re.M)), 1)
    blocs = []
    for x in texte.splitlines():
        x = x.removeprefix("test fin_bail::partage::programmation_sous_bail ... ")
        if x.startswith("FILES7 debut "):
            blocs.append([])
        if x.startswith(("FILES7 ","DEPOT ","RELU ","CHARGE ","BUS ","COUPE ","COURT ","ANNEAUX ","I219Tgp ","AlxB0 ")):
            if not blocs or (blocs[-1] and blocs[-1][-1].startswith("ANNEAUX ")):
                raise ValueError("événement hors séquence")
            blocs[-1].append(x)
    plan = [(p,f) for p in ("I219Tgp","AlxB0") for f in CAS]
    plan.extend(("AlxB0",f) for f in ("SansCharge","ChargeEtrangere"))
    egal(len(blocs),len(plan))
    return [verifier(b,*cas) for b,cas in zip(blocs,plan)]


def bilan(d):
    recu = json.loads((d/"tech.json").read_bytes())
    egal(recu["novaOS"], "0c80b211615222116a5166f19c37e13131211db0")
    egal(recu["novaKernel"]["commit"], "c05bd53625aeaa4c105df13bcbb33488677d3a75")
    egal(recu["novaDrivers"]["commit"], "e4f86417a1c883184ce6ae2ea537f3563861a077")
    egal(recu["novaNet"]["commit"], "2ec802c3eac30bafda509eaa32a383b2714567de")
    hist = court.precedent.hotes(d)
    egal(hashlib.sha256(json.dumps(hist["cas"],sort_keys=True).encode()).hexdigest(),
         "e8c8447323c126009e200ba18074bea479234f753233e49960a7d19c87a8bcb7")
    ancien = json.loads((J/"resultats.json").read_bytes())["observations"]
    hotes = {}
    cas = None
    for isa in ("aarch64","x86_64"):
        p, q = d/("anneaux-"+isa), d/("court-"+isa)
        egal(court.lire(q.read_text()), ancien)
        texte = p.read_text()
        lu = lire(texte)
        if cas is not None:
            egal(lu,cas)
        cas = lu
        neg = court.precedent.contre(lire,texte,[
            ("DEPOT 3800 32","DEPOT 3800 16"),("RELU 3800 00001000","RELU 3800 00002000"),
            ("DEPOT 1534 32 00000001\n",""),("CHARGE absente","CHARGE [0]"),
            ("inc=5 e=6","inc=4 e=6"),("admission=refusee","admission=accordee"),
            ("reserve=true","reserve=false"),("voisin=ok","voisin=inconnu"),
            ("depots=10","depots=11"),("arme=false","arme=true"),
            ("tx_obs=257,256,256","tx_obs=257,257,257"),("prets=[257]","prets=[]"),
            ("RELU 3804 00000000","RELU 3804 00000000\nRELU 3804 00000000"),
            ("test result: ok.","incomplet")])
        egal(hist["hotes"][isa]["exe"], (d/("exe-"+isa)).read_text().strip())
        hotes[isa] = dict(anneaux=court.sha(p),court=court.sha(q),negatifs=neg,
                          negatifs_court=court.contre(q.read_text()),ancien=hist["hotes"][isa])
    return dict(revision=recu["novaOS"],recu=court.sha(d/"tech.json"),hotes=hotes,
                historiques=len(hist["cas"]),courts=len(ancien),
                colonnes="profil faute dépôts_tentés lectures_tentées images_demandées armé pages_conservées",
                cas=cas)


if __name__ == "__main__":
    print(json.dumps(bilan(Path(sys.argv[1])),indent=2,sort_keys=True,ensure_ascii=False))
