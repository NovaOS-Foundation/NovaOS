# SPDX-License-Identifier: MIT
"""Relire la chronologie TX du profil OEM RAM fixe. Aucune entrée matérielle."""
import re

from oem_avis_q35 import INITIAL, echo_ipv4, empreinte, verifier, verifier_lien


def sortie_tx(texte, cas):
    profil, famille = cas.rsplit("-", 1)
    mode = {"tx-avant": 30, "tx-sans-fin": 31, "tx-tardif": 32, "tx-apres": 33}[profil]
    verifier(famille in ("tgp", "alx"), "famille")
    alx = famille == "alx"
    pages = 259 if alx else 258
    tx, rx = (32768, 65536) if alx else (1, 128)
    lignes = re.findall(r"^(?:OEM |PROC |TX |LIEN |SMP arret).*", texte, re.M)

    def unique(motif):
        trouve = re.findall("^" + motif + "$", texte, re.M)
        verifier(len(trouve) == 1, (motif, trouve[:3]))
        return trouve[0]

    def comparer(motif):
        ligne = lignes.pop(0) if lignes else ""
        m = re.fullmatch(motif, ligne)
        verifier(m is not None, (motif, ligne))
        return m.groups()

    def lire(s):
        comparer(re.escape(s))

    def sortie(code):
        return comparer(rf"PROC pid=(\d+) niveau=Ring3 pc=0x[0-9a-f]+ sortie={code}")[0]

    pid, cle = comparer(rf"OEM debut famille={famille.upper()} cas={mode} pid=([1-9]\d*) canal=([1-9]\d*) droits=SEND")
    unite, inc, ep, premier, dernier = comparer(
        rf"OEM reserve pid={pid} canal={cle} unite=([0-9a-f]+) incarnation=([1-9]\d*) epoque=([1-9]\d*) "
        rf"did=1 index=6 pages={pages} tables=5 premier=([0-9a-f]+) dernier=([0-9a-f]+)")
    adresses = {int(x, 16) for x in (unite, premier, dernier)}
    verifier(len(adresses) == 3 and all(a and a % 4096 == 0 for a in adresses), "ressources")
    lire("OEM QI n=1 tete=0 fin=48 op=800000031 suivant=100e2 retour=1")
    lire("OEM QI n=2 tete=48 fin=80 op=600000014 suivant=0 retour=2")
    lire(f"OEM publication pid={pid} issue=Publie")
    lire(f"LIEN reprise prematuree refusee pid={pid}")
    tiers = sortie(0)
    lire(f"OEM tiers pid={tiers} titulaire={pid} sans_effet=1")
    lire(f"OEM perime pid={pid} avant_effet=1")
    verifier_lien(texte, unique, famille, mode, pid, inc)
    # Quatre lignes jusqu'à la proposition, une ou trois relectures,
    # cinq lignes de confirmation et de refus de seconde consommation.
    verifier(lignes and lignes[0].startswith("LIEN observe "), "début de préparation")
    del lignes[:9 + (1 if alx else 3)]
    lire("OEM longueur TX refusee avant depot utile=2049")
    lire("OEM pair TX rang=1 deposes=60 octets_exacts=true")

    comptes = [0]*6

    def appel(op, reception=False, issue="Maintenu"):
        if op != 2 and issue == "Maintenu":
            comptes[3*reception + {1: 0, 3: 1, 4: 2}[op]] += 1
        lire(f"OEM portal pid={pid} op={op} rx={str(reception).lower()} issue={issue} comptes={comptes}")

    def avis(rang, reception=False):
        s = str(reception).lower()
        appel(2, reception)
        if reception:
            fil, = comparer(rf"LIEN attente pid={pid} fil=([1-9]\d*) rx=true")
            lire(f"LIEN attente confirmee pid={pid} fil={fil} rx=true")
        lire(f"OEM IPC envoi pid={pid} rang={rang} rx={s} cause={rx if reception else tx} bloque_pret={s}")

    appel(1)
    avis(1)
    appel(1, True)
    sommes = []
    for reception in (False, True):
        s = str(reception).lower()
        if reception:
            avis(1, True)
        lire(f"OEM plage rang=1 rx={s} utile={60 if reception else 47} observes=60 bords=intacts")
        appel(3, reception)
        sommes.append(f"{empreinte(INITIAL, echo_ipv4(1, reception)):016x}")
        lire(f"OEM IPC recolte pid={pid} rang=1 index=0 rx={s} empreinte={sommes[-1]}")
        appel(4, reception)
        appel(4, reception, "Refus")

    # Calculer la requête ICMP indépendamment du modèle. La comparaison
    # octet par octet du pair s'ajoute à cette empreinte de série.
    paire = mode != 30
    fini = mode == 33
    marque = "CONS" if alx else "DD"
    h = f"{empreinte(INITIAL, echo_ipv4(2, False)) if paire else 0:016x}"
    if paire:
        lire("OEM pair TX rang=2 deposes=157 octets_exacts=true")
        lire(f"TX pair rang=2 index=1 longueur=157 empreinte={h}")

    def etat(phase, termine):
        valeur = int(alx) + int(termine)
        lire(f"TX case phase={phase} rang=2 index=1 marque={marque} valeur={valeur} pair={h}")
        return valeur

    avant = etat("depot", fini)
    appel(1)
    if fini:
        avis(2)
    lire(f"OEM IPC purge pid={pid} attente={str(fini).lower()} bits={tx if fini else 0} attentes=0 "
         f"envois={2+fini} recus=2 reveils=1 tx={sommes[0]} rx={sommes[1]}")
    verifier(sortie(125) == pid, "sortie du pilote")
    lire(f"OEM causes RAM pid={pid} tx={1+fini} rx=1 masque={tx|rx:x} w1c={2+fini if alx else 0}")
    lire(f"OEM collecte pid={pid} resultat=Exit(125) comptes={comptes} prises=1")
    lire(f"TX collecte pid={pid} inc={inc} epoque={ep} journal={comptes} purge=true")
    collecte = etat("apres_collecte", fini)
    final = etat("final", mode >= 32)
    lire(f"TX bilan pid={pid} journal={comptes}")
    autre = sortie(0)
    verifier(len({tiers, pid, autre}) == 3, "identités de processus")
    comparer(rf"OEM IPC tiers apres purge pid={autre} ancien={pid} racine_meme_case=(true|false) "
             r"endpoint_meme_case=(true|false) reception=vide")
    lire(f"OEM bilan pid={pid} unite={unite} pages={pages} tables=5 index=Some((6, 86)) "
         "contexte=true route=true seq=2 voisin=true rendu=false")
    lire(f"OEM readmission refusee pid={pid}")
    lire(f"LIEN nouvelle attribution refusee pid={pid}")
    lire(f"OEM fin cas={mode}")
    lire("SMP arret motif=normal coordinateur=0 attendus=0x1 en_ligne=0x1 ack=0x1 absents=0x0 muets=0x0")
    verifier(not lignes and comptes == [2, 1, 1, 1, 1, 1], "fin ou solde indu")
    return dict(cas=cas, famille=famille, pid=pid, autre=autre, incarnation=inc, epoque=ep,
                comptes=comptes, rendu=False, retenues=pages, invalidations=2, marque=marque,
                valeurs=[avant, collecte, final], pair=h if paire else None, avis=2+fini, recus=2)
