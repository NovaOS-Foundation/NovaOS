# SPDX-License-Identifier: MIT
"""Relire les décisions du lot 7 sur les sorties conservées, hors VM."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sys

from lot7 import ICI, KERNEL, REV

sys.path.insert(0, str(ICI.parent / "v025-net4"))
import preuves as net

net.REV = REV
RAM = (384, 4096, 16384, 32768, 65536, 131072)
COMMUN = """Attente CauseFinale Commande DoubleFin Drain DrainTardif EnVol Exclusion
Feuille Fin Generation Identite Irte Journal LectureAbsente MdioAncien MdioDelai
MdioEcho MdioRupture Ordre PertePilote Pret QueueModifiee Racine RetourModifie Route
TardApresRetour TardApresSolde TourRx TourTx Tx Voisin""".split()


def exiger(ok, objet):
    if not ok:
        raise ValueError(objet)


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def champs(s):
    d = {}
    for champ in re.split(r" (?=\w+=)", s.strip()):
        k, sep, v = champ.partition("=")
        exiger(sep and v and k not in d, champ)
        d[k] = v
    return d


def triplet(a, b, c):
    return f"{a},{b},{c}"


def modele(texte):
    exiger("test result: ok. 2 passed; 0 failed" in texte, "fin du banc")
    lignes = [s.split("FILES7 ", 1)[1] for s in texte.splitlines() if "FILES7 " in s]
    blocs = "\n".join(lignes).split("debut ")
    exiger(not blocs.pop(0), "début")
    attendu = Counter()
    for p in ("I219Tgp", "AlxB0"):
        for m in RAM:
            for n, i in ((257, 5), (513, 5), (513, 6)):
                attendu[p, m, "Aucune", n, i] += 1
        for faute in COMMUN + (["RrdAncien", "SansIrq", "Phy"] if p == "AlxB0" else []):
            attendu[p, 384, faute, 5] += 1
    mesures = []
    precedent = None
    for bloc in blocs:
        entete, *suite = bloc.splitlines()
        h = champs(entete)
        p, f, m, i = h["profil"], h["panne"], int(h["mio"]), int(h["inc"])
        alx = p == "AlxB0"
        pages = 259 if alx else 258
        ok = f == "Aucune"
        exiger(h == dict(profil=p, panne=f, mio=str(m), inc=str(i), e=str(i+1),
                         pages=str(pages), reprise=str(i == 6).lower()), entete)
        if i == 6:
            exiger(precedent == (p, m, "Aucune", 513, 5), "ordre du réemploi")
        garde = None
        if not ok:
            exiger(suite[-1].startswith("conservation "), "absence de réserve")
            garde = champs(suite.pop().removeprefix("conservation "))
            exiger(garde["admission"] == "refusee" and int(garde["pages"]) == pages, garde)
        exiger(suite[-1].startswith("fin "), "fin")
        fin = champs(suite.pop().removeprefix("fin "))
        exiger(fin["voisin"] == "ok" and fin["cpu"] == fin["route"] == "false"
               and fin["reserve"] == fin["dettes"] == str(not ok).lower(), fin)
        phases = list(map(champs, suite))
        etapes = [x["phase"] for x in phases]
        exiger(etapes[-1] == "decision" and etapes.count("decision") == 1, etapes)
        for x in phases:
            exiger((x["inc"], x["e"]) == (str(i), str(i+1)), "étranger")
            for sens in ("tx", "rx"):
                a, b, c = map(int, x[sens].split(","))
                exiger(0 <= c <= b <= a <= c+1, sens)
        d = phases[-1]
        n = int(d["livrees"])
        if ok:
            cle = p, m, f, n, i
            tours = list(range(1, n+1, 256))
            exiger(etapes == ["engagement"] * len(tours) + ["revocation", "decision"], etapes)
            for x, j in zip(phases, tours):
                exiger(x["tx"] == x["rx"] == triplet(j, j-1, j-1), "dépôts")
            exiger(d["tx"] == triplet(n,n,n) and d["rx"] == triplet(n+1,n,n), "solde")
            exiger(d["nic"] == f"Some(([{n}, {n}], [1, 1], [1, {1+alx}]))", "curseurs")
            exiger(d["cause"] == "0" and d["acquits"] == d["pression"] == str(n)
                   and int(d["notifications"]) == int(alx) and int(d["sondages"]) == n-alx
                   and int(d["anciens"]) == 2*(i == 6) and d["lectures"] == "4", d)
            exiger(fin["dma"] == "false" and fin["iec"] == fin["iotlb"] == "true", fin)
        else:
            cle = p, m, f, i
            exiger(etapes[-2] == "isolement", etapes)
            exiger(dict(phases[-2], phase="decision") == d, "variation après isolement")
            if f in ("RrdAncien", "PertePilote", "TourTx", "TourRx", "DoubleFin"):
                exiger(n == 256 and garde["prets"] == "[257]", f)
                tx = triplet(257, 256 + (f in ("TourRx","DoubleFin")), 256)
                rx = triplet(257 - (f == "RrdAncien"), 256 + (f == "DoubleFin"), 256)
                exiger((d["tx"],d["rx"]) == (tx,rx), "crédit indu")
                physique = 256 if f in ("RrdAncien","PertePilote") else 257
                exiger(d["nic"].startswith(f"Some(([257, {physique}],"), "progression NIC")
            if f == "SansIrq":
                exiger(d["tx"] == d["rx"] == "1,0,0" and d["nic"].startswith("Some(([1, 1],")
                       and d["notifications"] == d["acquits"] == "0" and garde["prets"] == "[1]", f)
            lectures = dict(LectureAbsente=0, CauseFinale=1, RetourModifie=1,
                            QueueModifiee=1, TardApresSolde=3, TardApresRetour=4)
            if f in lectures:
                exiger(int(d["lectures"]) == lectures[f] and garde["prets"] == "[258]"
                       and fin["iec"] == fin["iotlb"] == "true", f)
        exiger(attendu[cle] == 1, cle)
        del attendu[cle]
        precedent = cle
        mesures.append(dict(**h, observations=phases, fin=fin, conservation=garde))
    exiger(not attendu, "cas manquants")
    return mesures


def invite(texte, robuste=True):
    # La recette net4 vérifie séparément processus, octets et sorties.
    # Exiger les deux lectures du journal de la même génération autour de la sortie.
    vus = [s for s in texte.splitlines() if s.startswith(("FILES7 ", "NET3 courtier ",
            "NET3 retrait ", "NET4 arret ", "NET4 tardif ", "NET4 solde "))]
    i = 0

    def prendre(p):
        nonlocal i
        exiger(i < len(vus) and re.fullmatch(p, vus[i]), (p, vus[i:i+1]))
        i += 1

    retenus = 0
    for g in range(10,20 if robuste else 14):
        perte = int(g in (12,13,16,17))
        retenus += perte
        compte = f"tx={410+perte},410,410 rx={404+perte},404,404"
        prendre(f"FILES7 avant g={g} {compte}")
        prendre(f"NET3 courtier g={g} tx=410 rx=404 empreinte=e284698f63254f24 "
                f"ancienne=refusee lien=coupe_refus_reprise en_vol={perte},{perte}")
        if perte and robuste:
            prendre(f"NET4 arret g={g} pid=[0-9]+ .*")
            prendre(f"NET4 tardif g={g} apres_mort=refus_tx_rx")
        prendre(f"FILES7 g={g} intel={1-g%2} {compte} retenu={perte}")
        if robuste:
            prendre(f"NET4 solde g={g} retenus={retenus} tx={retenus} rx={retenus} .*")
        prendre(f"NET3 retrait g={g} portails=revoques cadre=" + ("retenu" if perte else "rendu"))
    exiger(i == len(vus), "ligne en trop")


def contre(lire, texte, changements):
    lire(texte)
    for a,b in changements:
        exiger(a in texte, a)
        try:
            lire(texte.replace(a,b,1))
        except ValueError:
            continue
        raise ValueError(f"altération acceptée {a!r}")
    return len(changements)


def hotes(d):
    precedent = None
    h = {}
    for isa in ("aarch64","x86_64"):
        p = d / ("files-" + isa)
        texte = p.read_text()
        bilan = modele(texte)
        exiger(precedent is None or precedent == bilan, "désaccord hôte")
        precedent = bilan
        nombre = contre(modele, texte, [
            ("prets=[257]", "prets=[]"), ("admission=refusee","admission=accordee"),
            ("voisin=ok","voisin=inconnu"), ("lectures=4 anciens=2","lectures=4 anciens=0"),
            ("reserve=true","reserve=false"), ("iec=true","iec=false"),
            ("reprise=true","reprise=false"), ("phase=decision inc=5","phase=decision inc=6"),
            ("tx=257,256,256 rx=256,256,256 nic=", "tx=257,257,257 rx=256,256,256 nic="),
            ("pression=513 lectures=4","pression=512 lectures=4"),
            ("phase=decision inc=5 e=6 tx=257,256,256 rx=256,256,256", "phase=decision inc=5 e=6 tx=257,257,257 rx=256,256,256"),
            ("phase=engagement","phase=decision"), ("dettes=true","dettes=true dettes=true"),
        ])
        h[isa] = dict(exe=texte.splitlines()[0], journal=sha(p), refus_lecture=nombre)
    return dict(hotes=h, cas=bilan)


def relire(root):
    sortie = hotes(root / "g")
    recu = root / "g/tech.json"
    identite = json.loads(recu.read_bytes())
    exiger(identite["novaOS"] == REV and identite["novaKernel"]["commit"] == KERNEL, "révisions")
    sortie.update(revision=REV, kernel=KERNEL, recu=sha(recu), invites=[])
    for groupe, ram in (("g",384),("h",4096),("j2",384)):
        a = root / groupe
        exiger(sha(a / "tech.json") == sha(recu), "assemblage")
        for arch in ("q35","arm"):
            x = net.trial(a,arch,ram,"net3" if groupe == "j2" else "net4",sha(recu))
            texte = (a / arch / "serie.log").read_text()
            x.pop("ALX_256",None)
            if groupe == "j2":
                invite(texte, False)
                sortie["invites"].append(x)
                continue
            x["refus_lecture"] = contre(invite, texte, [
                ("FILES7 avant g=12","FILES7 avant g=14"),
                ("FILES7 g=11 intel=0","FILES7 g=11 intel=1"),
                ("tx=411,410,410","tx=411,410,411"),
                ("rx=405,404,404","rx=405,405,404"),
                ("retenu=1","retenu=0"), ("NET4 arret g=12","absent"),
                ("NET4 tardif g=17","absent"), ("FILES7 g=19","absent"),
                ("NET3 retrait g=10","NET3 retrait g=12"),
            ])
            sortie["invites"].append(x)
    return sortie


if __name__ == "__main__":
    print(json.dumps(relire(Path(sys.argv[1])), indent=2, sort_keys=True))
