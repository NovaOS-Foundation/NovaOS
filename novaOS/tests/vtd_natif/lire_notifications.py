# SPDX-License-Identifier: MIT
"""Relier les notifications aux cases, aux processus et aux soldes, dans l'ordre série."""
from pathlib import Path
import hashlib
import json
import re
import sys

from lire_pages import bref, case, dialogue, exige, lire


def attendus(b, pid, profil):
    g, tx, rx = b["g"], b["tx"], b["rx"]
    intel = b["famille"] == "TGP"
    causes = (1, 128) if intel else (32768, 65536)
    ack = "icr" if intel else "w1c"
    manque = int(tx >= 4)
    publié = tx + rx - manque
    if not b["faute"]:
        yield f"ANX actif g={g} pid={pid} copie=128"
        court = profil == "net3" and g >= 14
        flux = bref(g) if court else list(dialogue())
        if not court:
            for i in (42, 44):
                flux.extend(flux[i:i+2]*192)
        rangs = [0, 0]
        for sens, trame in flux:
            rangs[sens] += 1
            r = rangs[sens]
            if r > 5 and r not in (255, 256, 257):
                continue
            c = causes[sens]
            op = 23 + 4*sens
            témoin = r in (1, 255, 256, 257)
            if témoin:
                yield case(g, intel, op, r, len(trame))
            if sens == 0:
                if r == 1:
                    ancien = g - (2 if g > 11 else 1)
                    yield f"NTF refus g={g} ancien={ancien} source=refusee bits=0"
                elif r == 3:
                    yield f"NTF masque g={g} s=3 cause={c} bits=0"
                elif r == 5:
                    yield f"NTF fusion g={g} s=5 repetitions=64 rang_unique=1"
            attente = int(not sens and r == 2)
            ipc = int(sens != 0 or r != 4)
            if ipc:
                yield (f"NTF envoi g={g} s={r} pid={pid} cause={c} "
                       f"attend={attente} intx=masque")
                if attente:
                    yield f"NTF reveil g={g} s=2 pid={pid} bloque=1 pret=1"
            else:
                yield f"NTF silence g={g} s=4 cause={c} bits=0"
            if témoin:
                yield case(g, intel, op+1, r, len(trame))
            yield f"NTF recolte g={g} s={r} cause={c} ipc={ipc} ack={ack} reste=0"
            if not sens and r == 5:
                yield f"NTF double g={g} arret=0 bits={c} credit=0"
        exige(rangs == [tx, rx], "dialogue et comptes")
        yield f"NET2 pilote g={g} credits={tx} rendus_rx={rx}"
        yield (f"NTF pilote g={g} pid={pid} recus={publié + int(tx >= 5)} "
               f"delais={manque} tx={tx} rx={rx}")
        d = b["dette_par_sens"]
        comptes = f"tx={tx+d},{tx},{tx} rx={rx+d},{rx},{rx}"
        yield f"FILES7 avant g={g} {comptes}"
        if profil == "net4" and g in (16, 17):
            yield f"PAG perte g={g} index={b['pages']-54} rx=405 refuse"
            yield f"NTF double g={g} arret=1 bits={causes[0]} credit=0"
        yield f"FILES7 g={g} intel={int(intel)} {comptes} retenu={d}"
    yield (f"NTF fin g={g} pid={pid} publiees={publié} silencieuses={manque} "
           f"recoltes={tx+rx} cause=0 purge=1")
    yield f"ANX fin g={g} etait_arme={str(not b['faute']).lower()} tx={tx} rx={rx}"


def vérifier(texte, baux, profil):
    # Le lecteur des pages vérifie indépendamment les autres colonnes des bornes.
    lignes = texte.splitlines()
    pilotes = dict(re.findall(r"^ANX plan g=(\d+) pid=(\d+) ", texte, re.M))
    exige(len(pilotes) == len(baux), "identités")
    flux = []
    for ligne in lignes:
        if ligne.startswith(("NTF", "ANX actif ", "FILES7 ", "PAG perte ")):
            flux.append(ligne)
        elif re.match(r"ANX case g=\d+ op=(23|24|27|28) ", ligne):
            flux.append(ligne)
        elif ligne.startswith("NET2 pilote "):
            flux.append(ligne.split(" plein=")[0])
        elif ligne.startswith("ANX fin "):
            flux.append(ligne.split(" dettes=")[0])
    i = 0
    for b in baux:
        for x in attendus(b, pilotes[str(b["g"])], profil):
            exige(i < len(flux) and flux[i] == x, f"événement {i}, attendu {x}")
            i += 1
    exige(i == len(flux), "événement supplémentaire")
    return dict(purges=len(baux), réveils=texte.count("NTF reveil "),
                délais=texte.count("NTF silence "), doublons=texte.count("NTF double "),
                récoltes=sum(b["tx"] + b["rx"] for b in baux))


def contre(texte, baux, profil):
    essais = [
        ("NTF envoi g=10", "NTF envoi g=12"),
        ("s=1 pid=", "s=1 pid=0"),
        ("cause=32768 attend=0", "cause=1 attend=0"),
        ("attend=0 intx=masque", "attend=1 intx=masque"),
        ("cause=32768 attend=0 intx=masque", "cause=32768 attend=0 intx=ouvert"),
        ("bloque=1 pret=1", "bloque=1 pret=0"),
        ("ancien=10 source=refusee", "ancien=12 source=acceptee"),
        ("NTF masque g=11", "absent"),
        ("s=4 cause=1 ipc=0", "s=4 cause=1 ipc=1"),
        ("rang_unique=1", "rang_unique=0"),
        ("ack=w1c", "ack=icr"),
        ("ack=icr reste=0", "ack=icr reste=1"),
        ("s=257 cause=65536", "s=1 cause=65536"),
        ("credit=0", "credit=1"),
        ("recus=814 delais=1", "recus=813 delais=1"),
        ("recoltes=814", "recoltes=815"),
        ("purge=1", "purge=0"),
        ("NTF fin g=11", "NTF fin g=11\nNTF fin g=11"),
    ]
    if profil == "net4":
        essais.append(("arret=1 bits=32768", "arret=0 bits=32768"))
    else:
        essais.append(("recus=0 delais=0 tx=0", "recus=1 delais=0 tx=0"))
    lignes = texte.splitlines()
    i = next(i for i, x in enumerate(lignes) if x.startswith("NTF envoi g=10 "))
    j = next(i for i, x in enumerate(lignes) if x.startswith("ANX case g=10 op=23 "))
    lignes[i], lignes[j] = lignes[j], lignes[i]
    mutations = ["\n".join(lignes)]
    for avant, après in essais:
        copie = texte.splitlines()
        cible = next((i for i, x in enumerate(copie) if x.startswith("NTF ") and avant in x), None)
        exige(cible is not None, "mutation sans cible " + avant)
        copie[cible] = copie[cible].replace(avant, après, 1)
        mutations.append("\n".join(copie))
    for n, copie in enumerate(mutations):
        try:
            vérifier(copie, baux, profil)
        except ValueError:
            continue
        raise ValueError(f"mutation admise {n}")
    return len(mutations)


if __name__ == "__main__":
    _, fichier, niveau, profil = sys.argv
    brut = Path(fichier).read_bytes()
    texte = brut.decode()
    baux = lire(texte, niveau, profil)
    résultat = vérifier(texte, baux, profil)
    print(json.dumps(dict(**résultat, refus_hors_ligne=contre(texte, baux, profil),
                          sha256=hashlib.sha256(brut).hexdigest()), sort_keys=True))
