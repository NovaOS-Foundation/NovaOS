# SPDX-License-Identifier: MIT
"""Relire les seules observations des deux hôtes, sans démarrage ni matériel."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sys

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI.parent / "v025-net7"))
import relire7 as precedent

BASE = "4b307a6948dae42571501a4c2dffb51823e51c05"
MESURE = "090d901398551bf3b6d3c37ad272154c11c22d5b"
DRIVERS = "1f06b218a384a04feb01ea3ddfb92acab393b17d"
CAS = [(0,0,0),(0,0,1),(1,1,0),(1,1,1),(4,4,1),(3,0,0),(0,3,0),
       (3,1,1),(1,3,0),(255,255,1),(256,256,1),(257,257,1),(513,513,1)]
# Lectures tentées, constats effectivement complets avant la décision.
BORNES = dict(Aucune=(4,4), OrigineInconnue=(0,0), CaseAbsente=(1,0),
              ViergeModifiee=(1,0), Intervalle=(1,0), PretExterne=(2,2),
              CauseFinale=(1,0), LectureAbsente=(0,0), TardApresRetour=(4,3),
              AncienneFin=(0,0))


def plan():
    for famille in ("I219Tgp", "AlxB0"):
        for trafic in CAS:
            for i in (5,6):
                yield famille, i, "Aucune", trafic
        yield famille, 5, "Aucune", (513,513,1)
        yield famille, 6, "Aucune", (0,0,0)
        for f in BORNES:
            if f not in ("Aucune","AncienneFin"):
                yield famille, 5, f, (1,1,1)
        yield famille, 5, "Aucune", (1,1,1)
        yield famille, 6, "AncienneFin", (1,1,1)


def egal(lu, attendu):
    if lu != attendu:
        raise ValueError((lu, attendu))


def oui(b):
    return str(bool(b)).lower()


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def verifier_bloc(lignes, profil, inc, faute, trafic):
    # Recalcul indépendant à partir du programme de trafic. Aucun compte
    # fourni par le pilote ne sert à prédire la décision du courtier.
    alx = int(profil == "AlxB0")
    pages = 258 + alx
    refuse = faute != "Aucune"
    initial = faute == "OrigineInconnue"
    ancien = faute == "AncienneFin"
    retrait = not (initial or ancien)
    essais, coupes = BORNES[faute]
    t, r, pret = trafic
    tx, rx = (0,0) if initial else (t,r)
    offres = rx + pret*retrait
    n = max(tx,rx)
    notif = alx * int(n > 0)
    cause = int(faute == "CauseFinale")
    if faute == "TardApresRetour":
        cause = 0x8000 if alx else 1
    mutations = (2-alx)*tx + (2+alx)*rx + pret*retrait - alx*ancien
    brut = mutations + int(initial or faute == "ViergeModifiee") + 2*(faute == "Intervalle")
    cases = 0 if initial else 512+256*alx-int(faute == "CaseAbsente")
    solde_t, solde_r = (0,0) if ancien else (tx,rx)
    retenues = pages if refuse else 0
    generation = f"inc={inc} e={inc+1}"
    attendues = [f"FILES7 debut profil={profil} panne={faute} mio=384 {generation} pages={pages} reprise={oui(inc==6)}"]

    def curseurs(nt,nr,no):
        qt = nt % 256 if nt or not alx else None
        qr = (no-1+alx)%256 if no else (None if alx else 0)
        return qt,qr

    def nic(nt,nr,no):
        qt,qr = curseurs(nt,nr,no)
        if qt is None or qr is None:
            return "None"
        return f"Some(([{nt}, {nr}], [{nt%256}, {nr%256}], [{qt}, {qr}]))"

    for j in range(1,n+1,256):
        a,b = min(j,tx),min(j,rx)
        u,v = min(j-1,tx),min(j-1,rx)
        signal = (0x8000 if alx else 1) if j<=tx else 0
        msi = int(alx and j>1)
        attendues.append(f"FILES7 phase=engagement {generation} tx={a},{u},{u} rx={b},{v},{v} "
                         f"nic={nic(a,v,b)} cause={signal} acquits={j-1} notifications={msi} "
                         f"sondages={j-1-msi} livrees={v} pression={min(a,b)} lectures=0 anciens={2*int(inc==6 and j>257)}")

    dettes = f"tx={tx},{solde_t},{solde_t} rx={offres},{solde_r},{solde_r}"
    historiques = int(ancien) + 2*int(inc==6 and min(tx,rx)>=257)

    def phase(nom, residu, lectures):
        return (f"FILES7 phase={nom} {generation} {dettes} nic={nic(tx,rx,offres)} "
                f"cause={residu} acquits={n} notifications={notif} sondages={n-notif} "
                f"livrees={solde_r} pression={min(tx,rx)} lectures={lectures} anciens={historiques}")

    if retrait:
        attendues.append(phase("revocation",0,0))
    vierges = 512-min(tx,256)-min(offres,256)
    for k in range(1,coupes+1):
        attendues.append(f"COUPE {k} {vierges} {pret} 0 {512-vierges-pret} {tx} {rx} {offres} {mutations} {n} {notif}")
    if refuse:
        attendues.append(phase("isolement",cause,essais))
    attendues.append(f"{profil} 384 MiB {faute} paires={min(solde_t,solde_r)} pages={pages} retenues={retenues}")
    attendues.append(phase("decision",cause,essais))
    attendues.append(f"FILES7 fin cpu=false dma={oui(not retrait)} route=false iec={oui(retrait)} "
                     f"iotlb={oui(retrait)} reserve={oui(refuse)} dettes={oui(refuse)} voisin=ok")
    if refuse:
        prets = [] if initial else [offres]
        autres = [2] if faute=="PretExterne" else []
        attendues.append(f"FILES7 conservation prets={prets} autres={autres} pages={pages} admission=refusee")

    def pub(nombre, indice):
        valeur = "None" if indice is None else f"Some({indice})"
        return f"({nombre+1-alx}, {valeur})"

    qt,qr = curseurs(tx,rx,offres)
    attendues.append(f"BUS rang={brut} fins={tx},{rx} tetes={tx%256},{rx%256} "
                     f"publications=[{pub(tx,qt)}, {pub(offres,qr)}] cause={cause} acquits={n}")
    attendues.append(f"COURT {profil} 384 {faute} tx={t} rx={r} pret={oui(pret)} {generation} "
                     f"origine={oui(not initial)} cases={cases} mutations={mutations} causes={n} "
                     f"notifications={notif} lectures={essais} tx_obs={tx},{solde_t},{solde_t} "
                     f"rx_obs={offres},{solde_r},{solde_r} pages={pages} conservees={retenues} "
                     f"reserve={oui(refuse)} voisin=ok")
    egal(len(lignes),len(attendues))
    for lu,attendu in zip(lignes,attendues):
        egal(lu,attendu)
    return lignes[-1]


def lire(texte):
    egal(len(re.findall(r"^test result: ok\. 1 passed; 0 failed;",texte,re.M)),1)
    blocs=[]
    for ligne in texte.splitlines():
        ligne=ligne.removeprefix("test fin_bail::partage::restitution_courte ... ")
        if ligne.startswith("FILES7 debut "):
            blocs.append([])
        if ligne.startswith(("FILES7 ", "COUPE ", "BUS ", "COURT ", "I219Tgp 384 MiB ", "AlxB0 384 MiB ")):
            if not blocs:
                raise ValueError("événement sans début")
            blocs[-1].append(ligne)
    programme=list(plan())
    egal(len(blocs),len(programme))
    return [verifier_bloc(lignes,*cas) for lignes,cas in zip(blocs,programme)]


def contre(texte):
    changement = [
        ("COUPE 2 512", "COUPE 2 511"), ("COUPE 4 ", "COUPE 3 "),
        ("origine=true", "origine=false"), ("cases=768", "cases=767"),
        ("BUS rang=0", "BUS rang=1"), ("(0, None)", "(1, Some(0))"),
        ("notifications=0", "notifications=1"), ("acquits=0", "acquits=1"),
        ("prets=[2]", "prets=[]"), ("autres=[2]", "autres=[]"),
        ("tx_obs=1,0,0", "tx_obs=1,1,1"), ("admission=refusee", "admission=accordee"),
        ("conservees=259", "conservees=0"), ("reserve=true", "reserve=false"),
        ("voisin=ok", "voisin=inconnu"), ("iotlb=true", "iotlb=false"),
        ("reprise=true", "reprise=false"), ("inc=6 e=7", "inc=5 e=6"),
        ("cause=32768 acquits=1", "cause=1 acquits=1"),
        ("mutations=0", "mutations=0 mutations=0"), ("test result: ok.", "incomplet"),
    ]
    return precedent.contre(lire,texte,changement)


def bilan(d):
    recu=json.loads((d/"tech.json").read_bytes())
    egal(recu["novaOS"],MESURE)
    egal(recu["novaDrivers"]["commit"],DRIVERS)
    egal(recu["novaKernel"]["commit"],precedent.KERNEL)
    egal(recu["novaNet"]["commit"],"2ec802c3eac30bafda509eaa32a383b2714567de")
    historique=precedent.hotes(d)
    egal(len(historique["cas"]),103)
    # Les 103 verdicts du lot 7, sérialisés par json.dumps(sort_keys=True).
    egal(hashlib.sha256(json.dumps(historique["cas"],sort_keys=True).encode()).hexdigest(),
         "e8c8447323c126009e200ba18074bea479234f753233e49960a7d19c87a8bcb7")
    h={}
    temoins=None
    for isa in ("aarch64","x86_64"):
        p=d/("court-"+isa)
        texte=p.read_text()
        lignes=lire(texte)
        if temoins is not None:
            egal(lignes,temoins)
        temoins=lignes
        egal((d/("files-"+isa)).read_text().splitlines()[0],(d/("exe-"+isa)).read_text().strip())
        h[isa]=dict(journal=sha(p),executable=(d/("exe-"+isa)).read_text().strip(),
                    refus_lecture=contre(texte),historique=historique["hotes"][isa])
    decisions=Counter()
    for ligne in temoins:
        _,famille,_,faute,*champs=ligne.split()
        conserve=dict(x.split("=") for x in champs)["reserve"]=="true"
        decisions[f"{famille} {'conservation' if conserve else 'retour'}"]+=1
    return dict(revision=MESURE,drivers=DRIVERS,recu=sha(d/"tech.json"),hotes=h,
                historiques_par_hote=len(historique["cas"]),decisions=dict(decisions),observations=temoins)


if __name__=="__main__":
    print(json.dumps(bilan(Path(sys.argv[1])),indent=2,sort_keys=True))
