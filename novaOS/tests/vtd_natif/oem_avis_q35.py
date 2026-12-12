# SPDX-License-Identifier: MIT
"""Relire les avis livrés au pilote OEM Q35 et les octets récoltés dans le lot."""
import json
import os
from pathlib import Path
import re
import sys
import struct

MODES = {"avis": (4, 2), "257": (5, 257), "513": (6, 513),
         "mort-avis": (7, 1), "ferme-avis": (8, 1), "wait-avis": (9, 2)}
CAS = [f"{profil}-{famille}" for profil in MODES for famille in ("tgp", "alx")]
MODES.update({"trames": (10, 2), "capacite": (11, 1),
              "longueur": (12, 1), "mort-trames": (13, 1)})
MODES.update({"incomplet": (14, 0), "cent": (15, 0), "proposition": (16, 0), "relecture": (17, 0), "copie": (18, 0), "retour": (19, 0), "resolution": (20, 0), "coupure": (21, 0), "fermeture": (22, 0), "bmsr-final": (23, 0)})
MODES.update({"perte-active": (24, 1), "perte-wait": (29, 1), "perte-due": (25, 1),
              "perte-breve": (26, 1), "suivi-incomplet": (28, 1)})
TX_SORTIE = ("tx-avant", "tx-sans-fin", "tx-tardif", "tx-apres")
MODES.update({p: (30 + i, 2) for i, p in enumerate(TX_SORTIE)})
CAS_ADMIS = {f"{profil}-{famille}" for profil in MODES for famille in ("tgp", "alx")}
# Les nouveaux cas exigent une sélection explicite et leur propre profil.
AUTOMATIQUES = ("auto-dix", "auto-cent", "auto-mille", "auto-descente", "auto-remontee",
                "auto-changement", "auto-breve", "auto-due", "auto-vide", "auto-perime",
                "auto-relecture", "auto-resolution")
OBSERVES = tuple("obs-" + n for n in ("rx", "court", "mini", "asym", "long", "due",
                                         "absent", "discordant", "etranger", "curseur"))
CAS_ADMIS.update(f"{p}-{f}" for p in OBSERVES for f in ("tgp", "alx"))
MIXTES = tuple("mix-" + n for n in ("tt", "tr", "rt", "rr", "tour", "separe", "rx", "due", "ferme", "sans"))
CAS_ADMIS.update(f"{p}-{f}" for p in MIXTES for f in ("tgp", "alx"))
CAS_ADMIS.add("mix-intercale-alx")
AUTONOMES = ("rx-long", "rx-coupe-tx", "rx-coupe-rx", "rx-due")
CAS_ADMIS.update(f"{p}-{f}" for p in AUTONOMES for f in ("tgp", "alx"))
NOVANET = ("nova-mille", "nova-cent", "nova-dix", "nova-reprise", "nova-due")
CAS_ADMIS.update(f"{p}-{f}" for p in NOVANET for f in ("tgp", "alx"))
CAS_ADMIS.update(f"{p}-{f}" for p in AUTOMATIQUES for f in ("tgp", "alx"))
INITIAL = 0xcbf29ce484222325


def verifier(ok, raison):
    if not ok:
        raise ValueError(raison)


def selection(demandes):
    cas = demandes or list(CAS)
    verifier(set(cas) <= CAS_ADMIS and len(cas) == len(set(cas)), "sélection des scénarios")
    verifier(len({(nom.startswith("auto-"), nom.startswith("nova-"), nom.startswith("rx-"), nom.startswith("obs-"), nom.startswith("mix-")) for nom in cas}) == 1, "mélange des profils OEM")
    return cas


def trame(rang, rx):
    adresses = bytes([2 if rx else 4])*6 + bytes([4 if rx else 2])*6
    data = bytearray(adresses + bytes.fromhex("88b5") + rang.to_bytes(8, "little") + b"\x35"*42)
    if rx:
        data[-1] = 0x79
        if rang % 2 == 0:
            data[14:22] = (rang-1).to_bytes(8, "little")
            data[22:30] = rang.to_bytes(8, "little")
    return data


def empreinte(precedente, data):
    for octet in data:
        precedente = ((precedente ^ octet)*0x100000001b3) & 0xffffffffffffffff
    return precedente


def echo_ipv4(rang, rx):
    """Octets attendus, calculés hors invité depuis les en-têtes IPv4/ICMP."""
    def checksum(data):
        data += bytes(len(data) % 2)
        total = sum(v[0] for v in struct.iter_unpack("!H", data))
        while total >> 16:
            total = (total & 65535) + (total >> 16)
        return (~total) & 65535
    donnee = bytes((j + rang) % 256 for j in range(5 if rang == 1 else 115))
    a, b = (2, 1) if rx else (1, 2)
    src, dst = (bytes([192, 0, 2, k]) for k in (a, b))
    icmp = struct.pack("!BBHHH", 0 if rx else 8, 0, 0, 0x2511, rang) + donnee
    icmp = icmp[:2] + struct.pack("!H", checksum(icmp)) + icmp[4:]
    ip = struct.pack("!BBHHHBBH4s4s", 0x45, 0, 20 + len(icmp), rang, 0x4000, 64, 1, 0, src, dst)
    ip = ip[:10] + struct.pack("!H", checksum(ip)) + ip[12:]
    mac = bytes([2 if rx else 4])*6 + bytes([4 if rx else 2])*6
    return (mac + bytes.fromhex("0800") + ip + icmp).ljust(60, bytes(1))


def longueurs(texte, unique, cas, mode, pid, tiers, pages, unite, inc, ep):
    nominal = mode == 10
    unique("OEM longueur TX refusee avant depot utile=2049")
    sommes = [INITIAL, INITIAL]
    for rang in range(1, 3 if nominal else 2):
        n = len(echo_ipv4(rang, False))
        unique(f"OEM pair TX rang={rang} deposes={n} octets_exacts=true")
        for i in range(2 if nominal else 1):
            rx = "true" if i else "false"
            utile = 47 if i == 0 and rang == 1 else n
            unique(f"OEM plage rang={rang} rx={rx} utile={utile} observes={n} bords=intacts")
            sommes[i] = empreinte(sommes[i], echo_ipv4(rang, i))
            unique(f"OEM IPC recolte pid={pid} rang={rang} index={rang-1} rx={rx} empreinte={sommes[i]:016x}")
    if not nominal:
        verifier("OEM IPC recolte pid="+pid+" rang=1 index=0 rx=true" not in texte, "récolte RX indue")
    comptes = [2]*6 if nominal else [1,1,1,1,int(mode == 11),0]
    unique(rf"OEM collecte pid={pid} resultat=Exit\({125 if mode==13 else 0}\) comptes={re.escape(str(comptes))} prises=1")
    if mode == 13:
        unique(rf"OEM mort avis pid={pid} code=125")
    else:
        unique(rf"PROC pid={pid} niveau=Ring3 pc=0x[0-9a-f]+ sortie=0")
    unique(rf"PROC pid={tiers} niveau=Ring3 pc=0x[0-9a-f]+ sortie=0")
    if nominal:
        unique(rf"OEM portal pid={pid} op=8 rx=false issue=Rendu comptes={re.escape(str(comptes))}")
        unique(rf"OEM bilan pid={pid} unite={unite} pages=0 tables=0 index=None contexte=false route=false seq=5 voisin=true rendu=true")
    else:
        unique(rf"OEM bilan pid={pid} unite={unite} pages={pages} tables=5 index=Some\(\(6, 86\)\) contexte=true route=true seq=2 voisin=true rendu=false")
        unique(rf"OEM readmission refusee pid={pid}")
    unique(rf"OEM fin cas={mode}")
    unique(r"SMP arret motif=normal coordinateur=0 attendus=0x1 en_ligne=0x1 ack=0x1 absents=0x0 muets=0x0")
    return dict(cas=cas, pid=pid, incarnation=inc, epoque=ep, comptes=comptes, rendu=nominal,
                retenues=0 if nominal else pages, empreintes=[f"{x:016x}" for x in sommes])


def verifier_lien(texte, unique, famille, mode, pid, inc):
    """Attendus indépendants du calcul Rust. Ordonner les accusés réellement émis."""
    alx = famille == "alx"
    zero = re.escape(str([0]*6))
    fin = "ffffffff" if mode == 14 else "0" if mode == 23 else "24"
    resolu = ("6800" if alx else "43") if mode in (15, 20) else ("a800" if alx else "83")
    epoque, premier = (3, "24") if mode in (27, 29) else (1, "0")
    motifs = [rf"LIEN observe inc={inc} epoque={epoque} bmsr={premier}/24/{fin} resolution={resolu}",
              rf"OEM portal pid={pid} op=5 rx=false issue=Programme comptes={zero}",
              rf"OEM copie pid={pid} programmation=128",
              rf"LIEN proposition inc={inc} epoque={epoque} source={3 if mode==23 else epoque} mbits={100 if mode in (15,16) else 1000} duplex=true"]
    attendus = ([("1480","630fcef","201ce0")] if alx else
                [("5008","8000","8000"), ("100","ffffffff","4000000"), ("400","ffffffff","400f8")])
    if mode in (14, 15, 16, 20, 23):
        attendus = []
    elif mode == 17:
        attendus = attendus[:1]
    verifier(texte.count("LIEN mac offset=") == len(attendus), "nombre de dépôts MAC")
    for off, masque, depot in attendus:
        relu = "0" if mode == 17 else depot
        motifs.append(f"LIEN mac offset={off} masque={masque} depot={depot} relu={relu}")
    if mode in (14, 15, 16, 17, 20, 23):
        motifs.append(rf"OEM portal pid={pid} op=6 rx=false issue=Conserve\(Reprise\) comptes={zero}")
    else:
        motifs.append(rf"OEM portal pid={pid} op=6 rx=false issue=Maintenu comptes={zero}")
        if mode == 18:
            motifs.append(rf"LIEN copie refusee pid={pid}")
        else:
            motifs.append(rf"LIEN copie configuration pid={pid} octets=128")
            if mode not in (3,22):
                motifs.append(rf"LIEN decision inc={inc} epoque={epoque} source={3 if mode==19 else 2 if mode==21 else epoque} bmsr={'0' if mode==21 else '24'}")
            resultat = ("Refus" if mode in (3,22) else r"Conserve\(Reprise\)" if mode in (19,21) else "Maintenu")
            motifs.append(rf"OEM armement pid={pid} issue={resultat} prises={int(resultat=='Maintenu')}")
            if resultat=="Maintenu":
                motifs.append(rf"OEM portal pid={pid} op=6 rx=false issue=Refus comptes={zero}")
    positions = [texte.index(unique(motif)) for motif in motifs]
    verifier(positions == sorted(positions) and len(set(positions)) == len(positions), "ordre du dialogue")
    if 14 <= mode <= 23:
        verifier("prises=1" not in texte and "op=1 rx=" not in texte, "activation ou dépôt indu")


def suivi_actif(texte, cas, famille, mode):
    """Séparer les générations par le scénario réellement lancé dans la VM."""
    parties = re.split(r"(?=^OEM debut famille=)", texte, flags=re.M)[1:]
    modes = {24: [24, 27], 29: [24, 29]}.get(mode, [mode])
    verifier(len(parties) == len(modes), "nombre de titulaires")
    verifier(texte.count("SMP arret motif=") == 1 and
             "SMP arret motif=normal coordinateur=0 attendus=0x1 en_ligne=0x1 ack=0x1 absents=0x0 muets=0x0" in parties[-1],
             "arrêt unique")
    baux = []
    pages = 258 + int(famille == "alx")
    for partie, numero in zip(parties, modes):
        def unique(motif):
            lignes = re.findall("^" + motif + "$", partie, re.M)
            verifier(len(lignes) == 1, (motif, lignes[:3]))
            return lignes[0]

        pid, canal = unique(rf"OEM debut famille={famille.upper()} cas={numero} pid=(\d+) canal=(\d+) droits=SEND")
        inc = 2 if numero in (27, 29) else 1
        unite = unique(rf"OEM reserve pid={pid} canal={canal} unite=([0-9a-f]+) incarnation={inc} epoque={inc} "
                       rf"did=1 index=6 pages={pages} tables=5 premier=[0-9a-f]+ dernier=[0-9a-f]+")
        unique(rf"OEM publication pid={pid} issue=Publie")
        unique(rf"LIEN reprise prematuree refusee pid={pid}")
        tiers = unique(rf"OEM tiers pid=(\d+) titulaire={pid} sans_effet=1")
        verifier(tiers != pid, "titulaire")
        for acteur in (pid, tiers):
            unique(rf"PROC pid={acteur} niveau=Ring3 pc=0x[0-9a-f]+ sortie=0")
        verifier_lien(partie, unique, famille, numero, pid, inc)
        verifier(partie.count("OEM armement ") == 1, "réarmement")
        if inc == 2:
            ancien = baux[0]
            verifier(ancien["unite"] == unite and ancien["pid"] != pid and ancien["canal"] != canal,
                     "unité ou génération de titulaire")
            unique(rf"LIEN succession ancien={ancien['pid']} pid={pid} inc=2 epoque=2 avis_perime=refuse reception=vide")
            verifier(partie.count(f"OEM perime pid={pid} avant_effet=1") == 2, "ancienne identité")

        # Les empreintes viennent du contenu IPv4 calculé hors du pilote.
        n = inc
        dette = numero == 25
        soldes = [n, n, n, n, n - int(dette), n - int(dette)]
        comptes = re.escape(str(soldes))
        sommes = [INITIAL, INITIAL]
        for rang in range(1, n+1):
            longueur = len(echo_ipv4(rang, False))
            unique(f"OEM pair TX rang={rang} deposes={longueur} octets_exacts=true")
            for sens in range(1 if dette else 2):
                rx = str(bool(sens)).lower()
                sommes[sens] = empreinte(sommes[sens], echo_ipv4(rang, sens))
                unique(f"OEM IPC recolte pid={pid} rang={rang} index={rang-1} rx={rx} empreinte={sommes[sens]:016x}")
        verifier(partie.count("OEM pair TX ") == n and partie.count("OEM IPC recolte ") == sum(soldes[2::3]),
                 "progression indue")
        unique(rf"OEM collecte pid={pid} resultat=Exit\(0\) comptes={comptes} prises=1")
        livres = 1 if dette else 2*n
        purge = unique(rf"OEM IPC purge pid={pid} attente={str(dette).lower()} bits=0 attentes={int(dette)} "
                       rf"envois={livres} recus={livres} reveils={int(not dette)} tx={sommes[0]:016x} rx={sommes[1]:016x}")
        evenements = [x for x in partie.splitlines() if x.startswith("LIEN suivi ")]
        debut = f"LIEN suivi inc={inc} bmsr="
        fil = unique(rf"LIEN attente pid={pid} fil=(\d+) rx=true")
        if not dette:
            sonde = unique(f"LIEN attente confirmee pid={pid} fil={fil} rx=true")
            envoi = unique(rf"OEM IPC envoi pid={pid} rang=1 rx=true cause={65536 if famille=='alx' else 128} bloque_pret=true")
            verifier(partie.index("LIEN attente pid=") < partie.index(sonde) < partie.index(envoi),
                     "revalidation avant remise au fil bloqué")
        if dette:
            verifier("LIEN attente confirmee" not in partie, "remise après perte")
            annulation = unique(rf"LIEN annulation pid={pid} fil={fil} pret=true issue=Conserve\(Reprise\)")
            verifier(evenements == [debut+"0/0/0 valide=true deja_ferme=false"] and
                     partie.index(f"op=2 rx=true issue=Maintenu comptes={soldes}") <
                     partie.index("LIEN attente ") < partie.index(evenements[0]) <
                     partie.index(purge) < partie.index(annulation), "annulation du RECEIVE RX")
        elif numero == 28:
            verifier(evenements == [debut+"24/24/ffffffff valide=false deja_ferme=false"], "lecture incomplète")
            unique(rf"OEM portal pid={pid} op=1 rx=false issue=Conserve\(Reprise\) comptes={comptes}")
        elif numero in (24, 26):
            actuel = "24/24/24 valide=true deja_ferme=true"
            premier = "0/0/0" if numero == 24 else "0/24/24"
            retour = "0/24/24 valide=true deja_ferme=true" if numero == 24 else actuel
            verifier(evenements == [debut+x for x in
                     [premier+" valide=true deja_ferme=false", retour, actuel, actuel, actuel]],
                     "perte initiale, retour puis refus maintenu")
            refus = re.findall(rf"^OEM portal pid={pid} op=(\d+) rx=(\w+) issue=Refus comptes={comptes}$",
                               partie[partie.index(evenements[0]):], re.M)
            verifier(refus == [("1","false"), ("1","false"), ("1","true"), ("2","false")],
                     "engagement TX/RX ou avis sur ancien bail")
            verifier(partie.index(f"op=4 rx=true issue=Maintenu comptes={soldes}") <
                     partie.index(evenements[0]) < partie.index("op=8 rx=false issue=Rendu"), "ordre du retrait")
        else:
            verifier(not evenements, "nouveau lien")

        rendu = numero in (24, 26, 27)
        if rendu:
            unique(rf"OEM portal pid={pid} op=8 rx=false issue=Rendu comptes={comptes}")
            unique(rf"OEM bilan pid={pid} unite={unite} pages=0 tables=0 index=None contexte=false route=false seq={5*inc} voisin=true rendu=true")
        else:
            if numero == 29:
                unique(rf"OEM portal pid={pid} op=8 rx=false issue=Conserve\(Retrait\(DmaAvant\)\) comptes={comptes}")
                fin = "contexte=false route=false seq=10"
            else:
                fin = "contexte=true route=true seq=2"
            unique(rf"OEM bilan pid={pid} unite={unite} pages={pages} tables=5 index=Some\(\(6, 86\)\) {fin} voisin=true rendu=false")
            unique(rf"OEM readmission refusee pid={pid}")
        if numero != 24:
            unique(rf"LIEN nouvelle attribution refusee pid={pid}")
        verifier(partie.count("issue=Rendu") == int(rendu), "rendu unique")
        unique(rf"OEM fin cas={numero}")
        baux.append(dict(pid=pid, canal=canal, unite=unite, incarnation=inc, comptes=soldes,
                         rendu=rendu, retenues=0 if rendu else pages))
    commandes = [(48,"800000031","100e2"), (32,"600000014","0"), (32,"600000014","0"),
                 (48,"800010031","100e2"), (48,"800010031","100e2")]
    attendues = []
    tete = 0
    for bail in baux:
        for taille, op, suivant in commandes[:5 if bail["rendu"] or bail["incarnation"] == 2 else 2]:
            rang = len(attendues)+1
            retour = 5 if mode == 29 and rang == 10 else rang
            attendues.append(f"OEM QI n={rang} tete={tete} fin={tete+taille} op={op} suivant={suivant} retour={retour}")
            tete += taille
    verifier(re.findall("^OEM QI .*$", texte, re.M) == attendues, "ordre ou WAIT de la file")
    return dict(cas=cas, famille=famille, baux=baux, invalidations=len(attendues))


def relire(texte, cas, *, lien_requis=False):
    profil, famille = cas.rsplit("-", 1)
    verifier(cas in CAS_ADMIS, "scénario OEM inconnu")
    texte = texte.replace("\r", "")
    verifier(not re.search(r"Panique|Erreur fatale|ABORT adresse=|Exception noyau|ASSERT \[BdsDxe\]", texte), "faute invitée")
    if profil in MIXTES or profil == "mix-intercale":
        from lire_mixte_oem import relire as mixte
        return mixte(texte, cas)
    if profil in OBSERVES:
        from lire_independant_oem import relire as observe
        return observe(texte, cas)
    if profil in AUTONOMES:
        from lire_autonome_oem import relire as autonome
        return autonome(texte, cas)
    if profil in NOVANET:
        from lire_novanet_oem import relire as novanet
        return novanet(texte, cas)
    if profil in AUTOMATIQUES:
        from lire_auto_oem import automatique
        return automatique(texte, cas)
    verifier(not re.search("^AUTO ", texte, re.M), "dialogue automatique dans le profil historique")
    mode, n = MODES[profil]
    if profil in TX_SORTIE:
        from lire_sortie_tx import sortie_tx
        return sortie_tx(texte, cas)
    if mode >= 24:
        return suivi_actif(texte, cas, famille, mode)
    def unique(motif):
        lignes = re.findall("^" + motif + "$", texte, re.M)
        verifier(len(lignes) == 1, (motif, lignes[:3]))
        return lignes[0]
    pid, canal = unique(rf"OEM debut famille={famille.upper()} cas={mode} pid=(\d+) canal=(\d+) droits=SEND")
    pages = 258 + int(famille == "alx")
    unite, inc, ep = unique(rf"OEM reserve pid={pid} canal={canal} unite=([0-9a-f]+) incarnation=(\d+) epoque=(\d+) did=1 index=6 pages={pages} tables=5 premier=[0-9a-f]+ dernier=[0-9a-f]+")
    unique(rf"OEM publication pid={pid} issue=Publie")
    tiers = unique(rf"OEM tiers pid=(\d+) titulaire={pid} sans_effet=1")
    verifier(pid != tiers, "tiers")
    if lien_requis or mode >= 14 or "LIEN observe " in texte:
        verifier_lien(texte, unique, famille, mode, pid, inc)
    if mode >= 14:
        unique(rf"PROC pid={pid} niveau=Ring3 pc=0x[0-9a-f]+ sortie=0")
        unique(rf"OEM collecte pid={pid} resultat=Exit\(0\) comptes={re.escape(str([0]*6))} prises=0")
        unique(rf"OEM bilan pid={pid} unite={unite} pages={pages} tables=5 index=Some\(\(6, 86\)\) contexte=true route=true seq=2 voisin=true rendu=false")
        unique(rf"OEM readmission refusee pid={pid}")
        unique(rf"OEM fin cas={mode}")
        unique(r"SMP arret motif=normal coordinateur=0 attendus=0x1 en_ligne=0x1 ack=0x1 absents=0x0 muets=0x0")
        return dict(cas=cas, famille=famille, pid=pid, incarnation=inc, prises=0, retenues=pages)
    if mode >= 10:
        unique(rf"OEM armement pid={pid} issue=Maintenu prises=1")
        return longueurs(texte, unique, cas, mode, pid, tiers, pages, unite, inc, ep)
    verifier(texte.splitlines().count(f"OEM perime pid={pid} avant_effet=1")==2, "ancienne incarnation, avant programmation et avec avis en attente")
    unique(rf"OEM armement pid={pid} issue=Maintenu prises=1")
    garde = mode in (7,8,9)
    interrompu = mode in (7,8)
    q = re.findall(r"^OEM QI n=(\d+) tete=(\d+) fin=(\d+) op=([0-9a-f]+) suivant=([0-9a-f]+) retour=(\d+)$", texte, re.M)
    attendus = [(0,48,"800000031","100e2"),(48,80,"600000014","0"),(80,112,"600000014","0"),
                (112,160,"800010031","100e2"),(160,208,"800010031","100e2")]
    verifier(q == [(str(j),str(a),str(b),c,d,str(0 if mode==9 and j==5 else j))
                   for j,(a,b,c,d) in enumerate(attendus[:2 if interrompu else 5],1)], "file d'invalidation RAM")
    sommes = [INITIAL]*2
    envois, recoltes = [], []
    for rang in range(1, n+1):
        for i in ((0,1) if rang % 2 else (1,0)):
            rx = "true" if i else "false"
            cause = ((1,128) if famille=="tgp" else (0x8000,0x10000))[i]
            bord = rang in (1,2,255,256,257,511,512,513)
            if bord and not (i and mode==8):
                bloque = "true" if i and rang==1 and not interrompu else "false"
                envois.append((str(rang),rx,str(cause),bloque))
            if i and interrompu:
                continue
            sommes[i] = empreinte(sommes[i],trame(rang,i))
            if bord:
                recoltes.append((str(rang),str((rang-1)%256),rx,f"{sommes[i]:016x}"))
    verifier(re.findall(rf"^OEM IPC envoi pid={pid} rang=(\d+) rx=(\w+) cause=(\d+) bloque_pret=(\w+)$", texte, re.M)==envois, "livraisons et réveils")
    verifier(re.findall(rf"^OEM IPC recolte pid={pid} rang=(\d+) index=(\d+) rx=(\w+) empreinte=([0-9a-f]{{16}})$",texte,re.M)==recoltes, "rangs, cases et octets")
    b = [n]*6 if not interrompu else [1,1,1,1,0,0]
    unique(rf"OEM collecte pid={pid} resultat=Exit\({125 if mode==7 else 0}\) comptes={re.escape(str(b))} prises=1")
    unique(rf"OEM IPC purge pid={pid} attente={str(interrompu).lower()} bits={((128 if famille=='tgp' else 65536) if mode==7 else 0)} attentes={int(mode==8)} envois={2*n-int(mode==8)} recus={2*n-int(interrompu)} reveils={int(not interrompu)} tx={sommes[0]:016x} rx={sommes[1]:016x}")
    if mode==8:
        unique("OEM remise perimee refusee avant ajout")
    if mode==7:
        unique(rf"OEM mort avis pid={pid} code=125")
    if not interrompu:
        # TX est soldé pendant la dette RX au premier rang ; ordre inverse au second.
        for rx, comptes in [(False,[1,1,1,1,0,0]),(True,[2,1,1,2,2,2])]:
            unique(rf"OEM portal pid={pid} op=4 rx={str(rx).lower()} issue=Maintenu comptes={re.escape(str(comptes))}")
        issue = r"Conserve\(Retrait\(DmaAvant\)\)" if mode==9 else "Rendu"
        unique(rf"OEM portal pid={pid} op=8 rx=false issue={issue} comptes={re.escape(str(b))}")
    index = r"Some\(\(6, 86\)\)" if garde else "None"
    present = str(interrompu).lower()
    unique(rf"OEM bilan pid={pid} unite={unite} pages={pages if garde else 0} tables={5 if garde else 0} index={index} contexte={present} route={present} seq={2 if interrompu else 5} voisin=true rendu={str(not garde).lower()}")
    if garde:
        unique(rf"OEM readmission refusee pid={pid}")
    unique(rf"OEM fin cas={mode}")
    unique(r"SMP arret motif=normal coordinateur=0 attendus=0x1 en_ligne=0x1 ack=0x1 absents=0x0 muets=0x0")
    sorties = re.findall(r"^PROC pid=(\d+) niveau=Ring3 pc=0x[0-9a-f]+ sortie=(\d+)$",texte,re.M)
    attendues = [(tiers,"0")] + ([] if mode==7 else [(pid,"0")])
    if interrompu:
        nouveau, _, _ = unique(rf"OEM IPC tiers apres purge pid=(\d+) ancien={pid} racine_meme_case=(true|false) endpoint_meme_case=(true|false) reception=vide")
        verifier(nouveau not in (tiers,pid), "identité du nouveau processus")
        attendues.append((nouveau,"0"))
    verifier(sorties == attendues, "sorties Ring 3")
    return dict(cas=cas, famille=famille, pid=pid, canal=canal, incarnation=inc, epoque=ep,
                envois=2*n-int(mode==8), recoltes=2*n-int(interrompu), reveils=int(not interrompu),
                comptes=b, retenues=pages if garde else 0, empreintes=[f"{x:016x}" for x in sommes])


if __name__ == "__main__":
    os.umask(0o077)
    if sys.argv[1:2] == ["relire"] and len(sys.argv)==3:
        p = Path(sys.argv[2])
        print(json.dumps(relire(p.read_text(errors="replace"),p.parent.name,lien_requis=True)))
    else:
        sys.path.insert(0,str(Path.cwd()/"novaOS/tests/vtd_natif"))
        import isolation_q35 as q
        import oem_q35
        if sys.argv[1:2]==["campagne"]:
            cas = selection(sys.argv[2:])
            oem_q35.campagne(q, cas, str(Path(__file__).resolve()))
        elif len(sys.argv)==5 and sys.argv[1]=="boot" and sys.argv[2] in CAS_ADMIS:
            q.demarrer(q.f.charger(False),q.f.R/sys.argv[2],sys.argv[4],sys.argv[3],lecteur=Path(__file__).resolve())
        else:
            raise SystemExit("campagne [scénarios] | relire série")
