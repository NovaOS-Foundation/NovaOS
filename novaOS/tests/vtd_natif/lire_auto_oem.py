# SPDX-License-Identifier: MIT
"""Relire le dialogue cuivre OEM automatique sans lancer QEMU ni appeler le pilote."""
import re

from oem_avis_q35 import INITIAL, echo_ipv4, empreinte, verifier


# Stimuli du partenaire, en ordre de bail. Le lecteur ne prend jamais la
# vitesse du nom du scénario, ni de la proposition reçue sur le PORTAL.
TOUTES = (0x4141, 0x3800)
BASE = (0x4141, 0)
BASSE = (0x4041, 0)
ESSAIS = {
    "auto-dix": [(10, BASSE)],
    "auto-cent": [(10, BASE)],
    "auto-mille": [(10, TOUTES)],
    "auto-descente": [(24, TOUTES), (27, BASE)],
    "auto-remontee": [(24, BASE), (27, TOUTES)],
    "auto-changement": [(24, TOUTES), (27, BASE)],
    "auto-breve": [(26, BASSE)],
    "auto-due": [(25, BASE)],
    "auto-vide": [(20, (0x4001, 0))],
    "auto-perime": [(16, BASE)],
    "auto-relecture": [(17, BASE)],
    "auto-resolution": [(20, TOUTES)],
}
IDENTITE = {"tgp": 0x1234A5BC, "alx": 0x3456789B}
RESOLUTION = {"tgp": {10: 3, 100: 0x43, 1000: 0x83},
              "alx": {10: 0x2800, 100: 0x6800, 1000: 0xA800}}


def meilleur(local, pair, gb, distant):
    """Priorité des modes cuivre du banc, duplex intégral exclusivement."""
    verifier((local, gb) == (0x1e1, 0x200), "Capacités locales modifiées")
    verifier(pair & 0x601f == 0x4001 and not distant & 0x8000, "Annonce cuivre invalide")
    if gb & 0x200 and distant & 0x800:
        verifier(distant & 0x3000 == 0x3000, "Récepteurs gigabit")
        return 1000
    # Une résolution prioritaire en semi-duplex ne se rabat pas sur 10 plein.
    for bit, plein in ((0x100, 100), (0x80, None), (0x40, 10)):
        if local & pair & bit:
            return plein
    return None


class Chronologie:
    """Consommer chaque événement une fois, y compris les refus et les purges."""
    def __init__(self, texte):
        self.lignes = iter(l for l in texte.splitlines()
                           if l.startswith(("AUTO ", "OEM ", "LIEN ", "PROC pid=", "SMP arret ")))
        self.rang = 0
        self.tete = 0

    def lire(self, motif):
        ligne = next(self.lignes, "")
        m = re.fullmatch(motif, ligne)
        verifier(m is not None, ("Événement attendu", motif, ligne))
        return m.groups()

    def exiger(self, attendu):
        lu = next(self.lignes, "")
        verifier(lu == attendu, ("Chronologie OEM", attendu, lu))

    def invalidations(self, retraits):
        # La file de l'unité reste continue pendant la réattribution.
        prises = [(48, "800000031", "100e2"), (32, "600000014", "0")]
        fins = [(32, "600000014", "0"), (48, "800010031", "100e2"), (48, "800010031", "100e2")]
        for n, op, suivant in fins if retraits else prises:
            self.rang += 1
            self.exiger(f"OEM QI n={self.rang} tete={self.tete} fin={self.tete+n} "
                        f"op={op} suivant={suivant} retour={self.rang}")
            self.tete += n


def lire_lien(c, famille, mode, pid, inc, ep, annonces, portal):
    identite = IDENTITE[famille]
    mots, = c.lire(rf"AUTO offre inc={inc} epoque={ep} id={identite:x} mots=\[([0-9a-f, ]+)\]")
    verifier(re.fullmatch(r"[0-9a-f]{1,8}(?:, [0-9a-f]{1,8}){12}", mots), "13 mots PHY")
    image = [int(x, 16) for x in mots.split(", ")]
    ident = [identite >> 16, identite & 0xffff]
    verifier(image[:5] == ident + [0x24, 0x24, 0x1000] and image[10:] == ident + [0x24],
             "Identités, BMCR ou BMSR")
    verifier((image[6], image[8]) == annonces, "Offre effective du partenaire")
    commun = meilleur(*image[5:9])
    resolu = RESOLUTION[famille]
    observe = next((v for v, statut in resolu.items() if statut == image[9]), None)
    if mode == 20:
        verifier((commun, observe) in ((None, 10), (1000, 100)), "Refus sans désaccord")
    else:
        verifier(commun and observe == commun, "Résolution de la famille")
    c.exiger(f"LIEN observe inc={inc} epoque={ep} bmsr=24/24/24 resolution={image[9]:x}")
    portal(5, False, "Programme")
    c.exiger(f"OEM copie pid={pid} programmation=128")
    proposition = commun if observe == commun else 0
    origine = ep - int(mode == 16)
    c.exiger(f"LIEN proposition inc={inc} epoque={origine} source={ep} "
             f"mbits={proposition} duplex={str(bool(proposition)).lower()}")
    mac = []
    if mode not in (16, 20):
        # TGP ne code pas la vitesse dans ces mots. ALX distingue le gigabit
        # de 10/100. Seule la résolution de la famille départage 10 et 100.
        attendu = ([(0x1480, 0x630fcef, 0x201ce0 if commun == 1000 else 0x101ce0)]
                   if famille == "alx" else
                   [(0x5008, 0x8000, 0x8000), (0x100, 0xffffffff, 0x4000000),
                    (0x400, 0xffffffff, 0x400f8)])
        for off, masque, depot in attendu:
            relu = 0 if mode == 17 else depot
            c.exiger(f"LIEN mac offset={off:x} masque={masque:x} depot={depot:x} relu={relu:x}")
            mac.append(dict(offset=off, masque=masque, depot=depot, relu=relu))
            if relu != depot:
                break
    actif = mode not in (16, 17, 20)
    if actif:
        portal(6)
        c.exiger(f"LIEN copie configuration pid={pid} octets=128")
        c.exiger(f"LIEN decision inc={inc} epoque={ep} source={ep} bmsr=24")
        c.exiger(f"AUTO relecture inc={inc} epoque={ep} mots=[{mots}]")
        c.exiger(f"OEM armement pid={pid} issue=Maintenu prises=1")
        portal(6, False, "Refus")
    else:
        portal(6, False, "Conserve(Reprise)")
    return dict(annonces=image[5:9], resolution=image[9], commun=commun, observe=observe,
                proposition=proposition, origine=origine, source=ep, mac=mac,
                prises=int(actif), mbits=commun if actif else None)


def transferer(c, famille, pid, soldes, portal, dette):
    sommes = [INITIAL, INITIAL]
    c.exiger("OEM longueur TX refusee avant depot utile=2049")
    for rang in range(1, 2 if dette else 3):
        tx, rx = ((1, 128) if famille == "tgp" else (0x8000, 0x10000))
        n = len(echo_ipv4(rang, False))
        c.exiger(f"OEM pair TX rang={rang} deposes={n} octets_exacts=true")
        soldes[0] += 1
        portal(1)
        portal(2)
        c.exiger(f"OEM IPC envoi pid={pid} rang={rang} rx=false cause={tx} bloque_pret=false")
        soldes[3] += 1
        portal(1, True)
        for i in range(2):
            lecture = bool(i)
            sens = str(lecture).lower()
            if lecture:
                portal(2, True)
                if rang == 1:
                    fil, = c.lire(rf"LIEN attente pid={pid} fil=([1-9]\d*) rx=true")
                    if dette:
                        c.exiger("LIEN stimulus cas=25 epoque=2 courant=0 attente=true")
                        c.exiger("LIEN suivi inc=1 bmsr=0/0/0 valide=true deja_ferme=false")
                        return sommes, fil
                    c.exiger(f"LIEN attente confirmee pid={pid} fil={fil} rx=true")
                c.exiger(f"OEM IPC envoi pid={pid} rang={rang} rx=true cause={rx} "
                         f"bloque_pret={str(rang == 1).lower()}")
            utile = 47 if not lecture and rang == 1 else n
            c.exiger(f"OEM plage rang={rang} rx={sens} utile={utile} observes={n} bords=intacts")
            soldes[3*i+1] += 1
            portal(3, lecture)
            sommes[i] = empreinte(sommes[i], echo_ipv4(rang, lecture))
            c.exiger(f"OEM IPC recolte pid={pid} rang={rang} index={rang-1} rx={sens} "
                     f"empreinte={sommes[i]:016x}")
            soldes[3*i+2] += 1
            portal(4, lecture)
            portal(4, lecture, "Refus")
    return sommes, None


def rupture(c, famille, profil, mode, portal):
    change = profil == "auto-changement"
    perte = mode == 24 and not change
    epoch = 2 if perte or change else 3
    c.exiger(f"LIEN stimulus cas={mode} epoque={epoch} courant={0 if perte else '24'} attente=false")
    # Une première lecture basse ferme le bail, y compris après un retour bref.
    for i, (op, rx) in enumerate(((1, False), (1, False), (1, True), (2, False), (8, False))):
        if perte and i == 1:
            c.exiger("LIEN stimulus cas=24 epoque=3 courant=24 attente=false")
        if mode == 24 and i == int(perte):
            pair, distant = ESSAIS[profil][1][1]
            suivant = meilleur(0x1e1, pair, 0x200, distant)
            resolution = RESOLUTION[famille][suivant]
            c.exiger(f"AUTO variation inc=1 pair={pair:x} distant={distant:x} "
                     f"resolution={resolution:x} mbits={suivant}")
        bmsr = "24/24/24"
        if perte and i == 0:
            bmsr = "0/0/0"
        elif not change and i == int(perte):
            bmsr = "0/24/24"
        c.exiger(f"LIEN suivi inc=1 bmsr={bmsr} valide=true deja_ferme={str(bool(i)).lower()}")
        if op != 8:
            portal(op, rx, "Refus")


def automatique(texte, cas):
    profil, famille = cas.rsplit("-", 1)
    c = Chronologie(texte)
    pages = 258 + int(famille == "alx")
    baux = []
    for inc, (mode, annonces) in enumerate(ESSAIS[profil], 1):
        pid, canal = c.lire(rf"OEM debut famille={famille.upper()} cas={mode} "
                            r"pid=([1-9]\d*) canal=([1-9]\d*) droits=SEND")
        unite, premiere, derniere = c.lire(
            rf"OEM reserve pid={pid} canal={canal} unite=([0-9a-f]+) incarnation={inc} epoque={inc} "
            rf"did=1 index=6 pages={pages} tables=5 premier=([0-9a-f]+) dernier=([0-9a-f]+)")
        verifier(max(int(pid), int(canal)) < 2**64, "Identifiants hors du mot invité")
        adresses = [int(x, 16) for x in (unite, premiere, derniere)]
        verifier(len(set(adresses)) == 3 and all(0 < x < 2**64 and x % 4096 == 0 for x in adresses),
                 "Adresses RAM")
        c.invalidations(False)
        c.exiger(f"OEM publication pid={pid} issue=Publie")
        if mode >= 24:
            c.exiger(f"LIEN reprise prematuree refusee pid={pid}")
        if inc == 2:
            ancien, = baux
            verifier(ancien["unite"] == unite and ancien["rendu"] and ancien["pid"] != pid
                     and ancien["canal"] != canal, "Réattribution du lot")
            c.exiger(f"LIEN succession ancien={ancien['pid']} pid={pid} inc=2 epoque=2 "
                     "avis_perime=refuse reception=vide")
        tiers, = c.lire(r"PROC pid=([1-9]\d*) niveau=Ring3 pc=0x[0-9a-f]+ sortie=0")
        verifier(tiers != pid, "Tiers confondu avec le titulaire")
        c.exiger(f"OEM tiers pid={tiers} titulaire={pid} sans_effet=1")
        for _ in range(inc):
            c.exiger(f"OEM perime pid={pid} avant_effet=1")
        comptes = [0]*6

        def portal(op, rx=False, issue="Maintenu"):
            c.exiger(f"OEM portal pid={pid} op={op} rx={str(rx).lower()} issue={issue} comptes={comptes}")

        ep = 1 if inc == 1 else 2 if profil == "auto-changement" else 3
        lien = lire_lien(c, famille, mode, pid, inc, ep, annonces, portal)
        dette = mode == 25
        rendu = bool(lien["prises"]) and not dette
        sommes, fil = [INITIAL, INITIAL], None
        if lien["prises"]:
            sommes, fil = transferer(c, famille, pid, comptes, portal, dette)
            if mode in (24, 26):
                rupture(c, famille, profil, mode, portal)
        if rendu:
            c.invalidations(True)
            portal(8, False, "Rendu")
        recus = comptes[2] + comptes[5]
        c.exiger(f"OEM IPC purge pid={pid} attente={str(dette).lower()} bits=0 attentes={int(dette)} "
                 f"envois={recus} recus={recus} reveils={int(rendu)} tx={sommes[0]:016x} rx={sommes[1]:016x}")
        if dette:
            c.exiger(f"LIEN annulation pid={pid} fil={fil} pret=true issue=Conserve(Reprise)")
        c.lire(rf"PROC pid={pid} niveau=Ring3 pc=0x[0-9a-f]+ sortie=0")
        masque = (0x18000 if famille == "alx" else 0x81) if lien["prises"] else 0
        w1c = 2*comptes[0] if famille == "alx" else 0
        c.exiger(f"OEM causes RAM pid={pid} tx={comptes[0]} rx={comptes[3]} masque={masque:x} w1c={w1c}")
        c.exiger(f"OEM collecte pid={pid} resultat=Exit(0) comptes={comptes} prises={lien['prises']}")
        retenues = 0 if rendu else pages
        index = "None" if rendu else "Some((6, 86))"
        present = str(not rendu).lower()
        c.exiger(f"OEM bilan pid={pid} unite={unite} pages={retenues} tables={0 if rendu else 5} "
                 f"index={index} contexte={present} route={present} seq={c.rang} voisin=true rendu={str(rendu).lower()}")
        if not rendu:
            c.exiger(f"OEM readmission refusee pid={pid}")
        if mode > 24:
            c.exiger(f"LIEN nouvelle attribution refusee pid={pid}")
        c.exiger(f"OEM fin cas={mode}")
        baux.append(dict(pid=pid, canal=canal, unite=unite, incarnation=inc, epoque=inc,
                         premier=premiere, dernier=derniere, mode=mode, **lien, comptes=comptes,
                         empreintes=[f"{x:016x}" for x in sommes], recus=recus, reveils=int(rendu),
                         rendu=rendu, retenues=retenues, invalidations=c.rang))
    c.exiger("SMP arret motif=normal coordinateur=0 attendus=0x1 en_ligne=0x1 ack=0x1 absents=0x0 muets=0x0")
    verifier(next(c.lignes, None) is None, "Événement supplémentaire")
    return dict(cas=cas, famille=famille, baux=baux, invalidations=c.rang)
