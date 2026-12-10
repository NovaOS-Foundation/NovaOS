# SPDX-License-Identifier: MIT
"""Relire obligatoirement les deux raccordements en plus du témoin historique."""
import hashlib
import json
from pathlib import Path
import re
import sys
from fil_net2 import dialogue


def exiger(ok, cause):
    if not ok:
        raise ValueError(cause)


def cycle(lignes, niveau, g, vus, commun=False):
    def prendre(patron):
        m = re.fullmatch(patron, lignes.pop(0)) if lignes else None
        exiger(m, f"NET2 {g} attendait {patron}")
        return m.groups()

    ids = prendre(rf"NET2 debut g={g} intel={1-g%2} pid=([1-9]\d*),([1-9]\d*),([1-9]\d*) racines=3")
    exiger(len(set(ids)-vus) == 3, "réemploi de processus")
    vus.update(ids)
    attendu = list(dialogue())
    ordre = []
    for sens, f in attendu:
        ordre.extend((p, sens, f) for p in (ids if sens == 0 else ids[::-1]))
    for p, sens, f in ordre:
        h, = prendre(rf"NET2 trame g={g} pid={p} sens={sens} ([0-9a-f]+)")
        exiger(h == f.hex(), f"octets différents pid={p} sens={sens}")
    empreinte = hashlib.sha256(b"".join(bytes([d])+len(f).to_bytes(2,"little")+f for d,f in attendu))
    mesures = []
    for i in range(6):
        taille = (16,256)[i//3]
        t, libres = map(int, prendre(rf"NET2 mesure g={g} tour={i+1} ticks=([1-9]\d*) hz=250 libres=(\d+)"))
        bloc = attendu[42+2*(i//3):44+2*(i//3)]
        exiger(len(bloc)==2, "référence UDP")
        attendu.extend(bloc*64)
        mesures.append(dict(utile=taille, ticks=t, pages_libres=libres,
                            aller_retour_moyen_us=4000*t/64, utile_par_sens_octets_s=taille*64*250/t))
    compte = [0]*4
    h = 0xcbf29ce484222325
    for d, f in attendu:
        compte[d] += 1
        compte[2+d] += len(f)
        for octet in bytes([d])+len(f).to_bytes(2,"little")+f:
            h = ((h ^ octet)*0x100000001b3) & ((1<<64)-1)
    tx,rx,ot,orr = compte
    perte = int(g >= 12)
    sortie = 8*perte if commun else 8
    solde = perte if commun else 8
    rx_du = perte if commun else 1
    prendre(f"NET2 pilote g={g} credits={tx} rendus_rx={rx} plein={solde} retenus_tx={solde} retenus_rx={rx_du} delai={sortie}")
    for p in ids:
        prendre(f"NET2 bilan g={g} pid={p} tx={tx} rx={rx} octets_tx={ot} octets_rx={orr} empreinte={h:016x}")
    if commun:
        prendre(f"NET3 courtier g={g} tx={tx} rx={rx} empreinte={h:016x} ancienne=refusee lien=coupe_refus_reprise en_vol={perte},{perte}")
    prendre(rf"PROC pid={ids[1]} niveau={niveau} pc=0x[0-9a-f]+ sortie={sortie}")
    for p in (ids[0],ids[2]):
        prendre(f"NET2 apres_sortie g={g} pid={p} reception=5")
        prendre(rf"PROC pid={p} niveau={niveau} pc=0x[0-9a-f]+ sortie=0")
    if commun:
        cadre="retenu" if perte else "rendu"
        prendre(f"NET3 retrait g={g} portails=revoques cadre={cadre}")
    avant,charge,apres = map(int,prendre(rf"NET2 fin g={g} libres_avant=(\d+) libres_charge=(\d+) libres_apres=(\d+)"))
    exiger(0<charge<avant and apres>charge, "libération à examiner")
    extra = dict(generation=g,cadre=cadre,tx_du=perte,rx_du=perte) if commun else {}
    return dict(**extra,profil="TGP" if g%2==0 else "ALX", niveau=niveau, processus=ids,
                dialogue_sha256=empreinte.hexdigest(), tx=tx, rx=rx, octets_tx=ot, octets_rx=orr,
                concordance_charge=f"{h:016x}", mesures=mesures, pages=[avant,charge,apres])


def verifier(texte,niveau):
    from isolation_q35 import relire
    r = relire(texte,niveau)
    exiger(len(r.get("net2",[]))==2, "profil NET2 obligatoire")
    return r


if __name__=="__main__":
    print(json.dumps(verifier(Path(sys.argv[1]).read_text(),sys.argv[2]),indent=2))
