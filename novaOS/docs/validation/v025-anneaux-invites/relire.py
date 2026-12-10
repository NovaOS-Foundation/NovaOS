# SPDX-License-Identifier: MIT
"""Relire une série invitée entière. Aucune option de succès sans ANX."""
import hashlib
import json
from pathlib import Path
import re
import sys

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI.parents[2] / "tests/vtd_natif"))
from isolation_q35 import relire
from fil_net2 import dialogue

T = [(0x3800,4096),(0x3804,0),(0x3808,4096),(0x3810,0),(0x3818,0),
     (0x2800,8192),(0x2804,0),(0x2808,4096),(0x2810,0),(0x2818,0)]
A = [(0x1544,0),(0x1580,4096),(0x1584,256),(0x1540,0),(0x1550,8192),
     (0x1560,256),(0x1564,2048),(0x1568,12288),(0x1578,256),(0x1534,1)]


def exige(ok, motif):
    if not ok:
        raise ValueError(motif)


def booléen(v):
    return str(bool(v)).lower()


def séquence(g, intel, pid, f):
    plan = T if intel else A
    r, v = plan[-1]
    ancien = g - (1 if g == 34 else 2)
    yield f"ANX ancien g={g} origine={ancien} depots=0 refuse"
    yield f"ANX plan g={g} pid={pid} intel={int(intel)} faute={f} dernier={r:04x}/{v ^ int(f == 2):x} masque=1"
    e = l = charge = 0
    série = plan if intel else plan[:-1]
    if f not in (1, 2):
        for r,v in série:
            e += 1
            yield f"ANX W g={g} r={r:04x} v={v:08x}"
            if f == 3 and e == 3:
                break
            l += 1
            if f == 4 and l == 2:
                yield f"ANX R g={g} r={r:04x} v=None"
                break
            yield f"ANX R g={g} r={r:04x} v=Some({v})"
        else:
            for r,v in série:
                l += 1
                if f == 5 and v == 4096:
                    yield f"ANX R g={g} r={r:04x} v=Some(0)"
                    break
                yield f"ANX R g={g} r={r:04x} v=Some({v})"
            else:
                if not intel:
                    e += 1
                    charge = 1
                    yield f"ANX W g={g} r=1534 v=00000001"
                    image = "None" if f == 8 else f"Some({[v for _,v in série]})"
                    yield f"ANX L g={g} v={image}"
    yield (f"ANX bilan g={g} e={e} l={l} charge={charge} "
           f"programme={booléen(f in (0,6,7))} reponse_possible={booléen(not f)}")


def case(g, intel, op, n, taille):
    i = (n-1) % 256
    tx = op <= 24
    base = 4096 if tx else 12288 if not intel and op >= 27 else 8192
    adresse = base + 16*i
    tampon = ((1 if tx else 2)*1048576 + i*2048).to_bytes(8,"little")
    d = bytearray(16)
    if tx and intel:
        d[:8] = tampon
        d[8:10] = taille.to_bytes(2,"little")
        d[11:13] = bytes([11,int(op >= 23)])
    elif tx and op <= 22:
        d[:2] = taille.to_bytes(2,"little")
        d[7] = 128
        d[8:] = tampon
    elif tx:
        d[0] = n % 256
    elif op <= 26:
        d[:8] = tampon
    elif intel:
        d[8] = 3
        d[12:14] = taille.to_bytes(2,"little")
    else:
        d[2:4] = (16*i+1).to_bytes(2,"little")
        d[12:14] = (taille+4).to_bytes(2,"little")
        d[15] = 128
    return f"ANX case g={g} op={op} rang={n} adresse={adresse:x} d=[{', '.join(f'{x:02x}' for x in d)}]"


def cases(g, intel):
    trames = list(dialogue())
    for i in (42,44):
        trames.extend(trames[i:i+2]*192)
    rang = [0,0]
    for sens, trame in trames:
        rang[sens] += 1
        if rang[sens] in (1,256,257):
            for op in range(21+4*sens,25+4*sens):
                yield case(g,intel,op,rang[sens],len(trame))
    exige(rang == [410,404], "dialogue différent")


def lire(texte, niveau, profil):
    base = relire(texte,niveau)
    robuste = profil == "net4"
    exige(profil in ("net3","net4") and profil in base,"profil")
    lignes = texte.splitlines()
    # L'oracle réseau historique a déjà vérifié les octets aux trois processus,
    # les empreintes des séries, les sorties et les soldes. Recouper leur ordre
    # avec les événements privés, sans trier par bail ou registre.
    flux = [(i,x) for i,x in enumerate(lignes) if x.startswith(("ANX","FILES7","NET2 debut ","NET3 retrait "))]
    pos = 0

    def prendre():
        nonlocal pos
        exige(pos < len(flux),"série interrompue")
        pos += 1
        return flux[pos-1]

    def exact(x):
        i,y = prendre()
        exige(x == y, f"ligne {i+1}, attendu {x}, lu {y}")
        return i

    résultats = []
    for g in range(10,35 if robuste else 14):
        intel = g%2 == 0 and g != 34
        f = 0 if g < 20 else 1+(g-20)//2
        début, annonce = prendre()
        préfixe = f"ANX refus g={g} faute={f}" if f else f"NET2 debut g={g} intel={int(intel)}"
        fin = "prive=1" if f else "racines=3"
        m = re.fullmatch(préfixe+r" pid=(\d+),(\d+),(\d+) "+fin,annonce)
        exige(m is not None, f"annonce {g}")
        station,pilote,pair = m.groups()
        if f:
            exact(f"ANX tiers g={g} pid={station} refuse")
        for x in séquence(g,intel,pilote,f):
            exact(x)
        dette = int(g in (12,13,16,17))
        rendu = not (f or dette)
        if f:
            for _ in range(2):
                exact(f"ANX revoque g={g}")
        else:
            actif = exact(f"ANX actif g={g} pid={pilote} copie=128")
            points = [exact(x) for x in cases(g,intel)]
            comptes = f"tx={410+dette},410,410 rx={404+dette},404,404"
            avant = exact(f"FILES7 avant g={g} {comptes}")
            exact(f"FILES7 g={g} intel={int(intel)} {comptes} retenu={dette}")
            trafic = [i for i,x in enumerate(lignes) if x.startswith(f"NET2 trame g={g} ")]
            tours = [i for i,x in enumerate(lignes) if x.startswith(f"NET2 mesure g={g} ")]
            exige(actif < trafic[0] < points[0] < trafic[-1] < tours[2] < points[8] < points[-1] < tours[-1] < avant, "bornes du trafic")
        arrêt = exact(f"ANX fin g={g} etait_arme={booléen(not f)} tx={0 if f else 410} rx={0 if f else 404} "
                      f"dettes={dette},{dette} retours={0 if f or intel else 404} cause={booléen(f==7)} masque=1 rendre={booléen(rendu)}")
        sorties = [i for i,x in enumerate(lignes) if any(x.startswith(f"PROC pid={p} ") for p in (station,pilote,pair))]
        exige(len(sorties)==3-int(robuste and dette) and début < min(sorties) and max(sorties)<arrêt,"sorties hors bail")
        révocation = flux[pos-2][0]
        exact(f"ANX scelle g={g} actif=0 cartes={0 if rendu else 2 if intel else 3}")
        if f:
            exige(révocation<min(sorties),"révocation après sortie")
            exact(f"ANX conserve g={g} slot={g-20} droits=0 voisin=ok ancien=refuse")
            _,solde = prendre()
            m = re.fullmatch(rf"ANX reserve g={g} pages=(\d+),(\d+) libres=(\d+),(\d+) blocs=(\d+),(\d+) octets=(\d+),(\d+) cout=(\d+)",solde)
            exige(m is not None, "solde terminal")
            p,q,u,v,b,c,x,y,coût = map(int,m.groups())
            exige((u+p,b+2,x+coût)==(v+q+1,c,y) and coût>4096, "cadre ou blocs")
            exige((u+p,b,x,coût)==précédent, "rupture entre deux soldes")
            précédent = (v+q,c,y,coût)
        else:
            if robuste and g==19:
                _,q,_,c,_,y,coût,_,v = base[profil][-1]["tas"]
                précédent = (v+q,c,y,coût)
            exact(f"NET3 retrait g={g} portails=revoques cadre={'rendu' if rendu else 'retenu'}")
        résultats.append(dict(g=g, famille="TGP" if intel else "ALX", faute=f, rendu=rendu, dette_par_sens=dette))
    if robuste:
        exact("ANX terminal reserves=15 voisins=4 plein=refuse")
    exige(pos==len(flux),"événement supplémentaire")
    return résultats


def contre(texte,niveau,profil):
    essais = [
        ("ANX ancien g=12 origine=10","ANX ancien g=12 origine=11"),
        ("ANX W g=10 r=3800","ANX W g=11 r=3800"),
        ("ANX R g=10 r=3818 v=Some(0)","ANX R g=10 r=3818 v=None"),
        ("ANX L g=11 v=Some","ANX L g=11 v=None"),
        ("adresse=1ff0","adresse=1000"),
        ("rang=257 adresse=1000 d=[00","rang=257 adresse=1000 d=[ff"),
        ("ANX actif g=10","supprimé g=10"),
        ("dettes=1,1","dettes=0,0"),
        ("masque=1 rendre=false","masque=1 rendre=true"),
        ("actif=0 cartes=0","actif=0 cartes=1"),
        ("FILES7 avant g=10","FILES7 avant g=11"),
    ]
    if profil=="net4":
        essais.extend([
            ("ANX tiers g=20","ANX tiers g=19"),
            ("ANX bilan g=22","ANX W g=22 r=3800 v=00001000\nANX bilan g=22"),
            ("ANX revoque g=24","absent"),
            ("ANX R g=26 r=3804 v=None","ANX R g=26 r=3804 v=Some(0)"),
            ("ANX R g=28 r=3800 v=Some(0)","ANX R g=28 r=3800 v=Some(4096)"),
            ("ANX fin g=30 etait_arme=false","ANX fin g=30 etait_arme=true"),
            ("cause=true","cause=false"),
            ("ANX L g=34 v=None","ANX L g=34 v=Some([])"),
            ("ANX reserve g=20","ANX reserve g=21"),
            ("voisin=ok","voisin=inconnu"),
            ("ANX terminal","ANX terminal\nANX terminal"),
        ])
    for avant,après in essais:
        exige(avant in texte, "mutation sans cible "+avant)
        try:
            lire(texte.replace(avant,après,1),niveau,profil)
        except ValueError:
            continue
        raise ValueError("mutation acceptée "+avant)
    return len(essais)


if __name__=="__main__":
    _, fichier,niveau,profil = sys.argv
    brut = Path(fichier).read_bytes()
    texte = brut.decode()
    r = lire(texte,niveau,profil)
    print(json.dumps(dict(niveau=niveau,profil=profil,sha256=hashlib.sha256(brut).hexdigest(),
                          refus_hors_ligne=contre(texte,niveau,profil),baux=r),indent=2))
