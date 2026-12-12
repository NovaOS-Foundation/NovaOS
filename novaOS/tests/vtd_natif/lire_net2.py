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


def bref(g):
    exiger(14<=g<=21,"génération courte")
    arp = [(sens, f) for sens,f in dialogue() if f[12:14]==bytes.fromhex("0806")]
    exiger([d for d,_ in arp]==[0,1],"paire ARP")
    return [] if g<=15 else arp[:1]*3 if g in (18,19) else arp


def cycle(lignes, niveau, g, vus, commun=False, robuste=False, automatique=False):
    exiger(not automatique or (commun and robuste), "Vitesses hors NET4")
    def prendre(patron):
        m = re.fullmatch(patron, lignes.pop(0)) if lignes else None
        exiger(m, f"NET2 {g} attendait {patron}")
        return m.groups()

    court = commun and not robuste and g>=14
    perte = int(g in (12,13) or robuste and g in (16,17))
    force = robuste and bool(perte)
    reprise = robuste and g>=14 and not force
    retenus = sum(i<g for i in (12,13,16,17))
    if robuste:
        prendre(f"NET4 admission g={g} retenus={retenus} plein={int(retenus==4)} cadre=distinct ancien=refuse")
    ids = prendre(rf"NET2 debut g={g} intel={1-g%2} pid=([1-9]\d*),([1-9]\d*),([1-9]\d*) racines=3")
    exiger(len(set(ids)-vus) == 3, "réemploi de processus")
    vus.update(ids)
    attendu = bref(g) if court else list(dialogue())
    ordre = []
    for sens, f in attendu:
        ordre.extend((p, sens, f) for p in (ids if sens == 0 else ids[::-1]))
    for index,(p, sens, f) in enumerate(ordre):
        # Après lecture TX 4 par le pair, puis après son journal RX et
        # avant toute remise au pilote. Aucune réorganisation de la trace.
        if reprise and index==21:
            for op,serie in ((23,411),(27,411),(23,4)):
                prendre(f"NET4 ancien g={g} origine={g-2} op={op} serie={serie} tx=1 rx=0")
        if reprise and index==22:
            prendre(f"NET4 ancien g={g} origine={g-2} op=27 serie=4 tx=0 rx=1")
        h, = prendre(rf"NET2 trame g={g} pid={p} sens={sens} ([0-9a-f]+)")
        exiger(h == f.hex(), f"octets différents pid={p} sens={sens}")
    empreinte = hashlib.sha256(b"".join(bytes([d])+len(f).to_bytes(2,"little")+f for d,f in attendu))
    mesures = []
    for i in range(0 if court else 6):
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
    if force and g<14:
        prendre(f"NET4 rupture g={g} tx=1 rx=1 scelle=1")
    sortie = 0 if robuste else 8*perte if commun else 8
    solde = perte if commun else 8
    rx_du = perte if commun else 1
    prendre(f"NET2 pilote g={g} credits={tx} rendus_rx={rx} plein={solde} retenus_tx={solde} retenus_rx={rx_du} delai={sortie}")
    for p in ids:
        prendre(f"NET2 bilan g={g} pid={p} tx={tx} rx={rx} octets_tx={ot} octets_rx={orr} empreinte={h:016x}")
    if commun:
        lien = "auto" if automatique else "stable" if court else "coupe_refus_reprise"
        prendre(f"NET3 courtier g={g} tx={tx} rx={rx} empreinte={h:016x} ancienne=refusee lien={lien} en_vol={perte},{perte}")
    if robuste:
        prendre(f"NET4 pression g={g} boot_inconnu=refuse tx=8 rx=255 retour=0 ipc=delai_repris fifo=8_plein_reprise")
        if reprise:
            prendre(f"NET4 reprise g={g} ancienne={g-2} tx_rx=refuses valides=livres delai=repris")
    if force:
        avant="scelle" if g<14 else "ouvert"
        prendre(f"NET4 arret g={g} pid={ids[1]} attente=rx impose=125 avant={avant} apres=incertain station=avant_apres")
    else:
        prendre(rf"PROC pid={ids[1]} niveau={niveau} pc=0x[0-9a-f]+ sortie={sortie}")
    for p in (ids[0],ids[2]):
        if force and p==ids[2]:
            prendre(f"NET4 tardif g={g} apres_mort=refus_tx_rx")
        prendre(f"NET2 apres_sortie g={g} pid={p} reception=5")
        prendre(rf"PROC pid={p} niveau={niveau} pc=0x[0-9a-f]+ sortie=0")
    if robuste:
        retenus+=perte
        prendre(f"NET4 solde g={g} retenus={retenus} tx={retenus} rx={retenus} place={retenus} cadre_test=rendu octets=intacts")
    if commun:
        cadre="retenu" if perte or court and g>=20 else "rendu"
        prendre(f"NET3 retrait g={g} portails=revoques cadre={cadre}")
    if robuste:
        tas = list(map(int,prendre(rf"NET4 tas g={g} pages=(\d+),(\d+) blocs=(\d+),(\d+) octets=(\d+),(\d+) cout=(\d+) libres=(\d+),(\d+)")))
    avant,charge,apres = map(int,prendre(rf"NET2 fin g={g} libres_avant=(\d+) libres_charge=(\d+) libres_apres=(\d+)"))
    exiger(0<charge<avant and apres>charge, "libération à examiner")
    extra = dict(generation=g,cadre=cadre,tx_du=perte,rx_du=perte) if commun else {}
    if robuste:
        p,q,b,c,x,y,cout,u,w = tas
        exiger((avant,apres)==(u,w) and min(tas)>0 and cout>4096, "instantanés du tas")
        exiger(avant+p==apres+q+(259+g%2)*perte and c==b+3*perte and y==x+cout*perte, "solde de pages et allocations")
        extra.update(tas=tas)
        extra.update(retenus_total=retenus,sortie_imposee=force,reprise_de=g-2 if reprise else None)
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
