# SPDX-License-Identifier: MIT
"""Relire le RX autonome de NovaNet sur les anneaux OEM du profil privé Q35."""
from functools import lru_cache
import re
from struct import pack
from typing import NamedTuple

from fil_net2 import a, b, udp
from lire_auto_oem import BASE, TOUTES, RESOLUTION, Chronologie, lire_lien, meilleur
from lire_novanet_oem import PREFIXES, descripteur, fil, ouverture, trace_pair
from oem_avis_q35 import INITIAL, empreinte, verifier


# mode de lien, stimulus cuivre, scénario de session. Le mode résolu vient
# du calcul indépendant de lire_lien sur l'offre effectivement observée.
ESSAIS = {
    "rx-long": ((10, TOUTES, 1),),
    "rx-coupe-tx": ((24, TOUTES, 2), (27, BASE, 5)),
    "rx-coupe-rx": ((24, TOUTES, 3), (27, BASE, 5)),
    "rx-due": ((25, BASE, 4),),
}
AUTONOMES = (1514, 97, 96, 95, 191, 192, 193)
BORNES = (255, 256, 257, 511, 512, 513)


class Trame(NamedTuple):
    sens: int
    rang: int
    source: int
    f: bytes
    reponse: int
    numero: int = 0

    @property
    def index(self):
        return (self.rang - 1) % 256

    @property
    def trace(self):
        return trace_pair(*self[:5])


def paquet(numero, autonome, rx):
    """Trame UDP complète, y compris les sommes IPv4 et UDP du pair de test."""
    taille = AUTONOMES[numero-1] if autonome else (96, 97, 60, 61, 110, 87, 104, 95)[numero % 8]
    debut = (b"NVA1" if autonome else b"NVE1") + numero.to_bytes(8, "little")
    corps = debut + bytes((i*37 + numero) % 256 for i in range(taille - 42 - len(debut)))
    return (udp(b, a, 43000, 42001, corps, True) if rx else udp(a, b, 42001, 43000, corps, False))[1]


@lru_cache(maxsize=5)
def trajet(scenario):
    # Le numéro d'émission spontanée n'est ni un rang TX ni le rang RX.
    def spontanee(numero, rang):
        return Trame(1, rang, 0, paquet(numero, True, True), 0, numero)

    if scenario == 4:
        return ()
    flux = [spontanee(1, 1)]
    flux.extend(Trame(d, rang+d, src, f, n) for d, rang, src, f, n in fil())
    if scenario == 3:
        flux.append(spontanee(2, 22))
    if scenario == 1:
        flux.extend(spontanee(num, 20+num) for num in range(2, 5))
        for tx in range(27, 514):
            f = paquet(tx, False, False)
            flux.append(Trame(0, tx, tx, f, len(f)))
            flux.append(Trame(1, 25 if tx == 27 else tx+1, tx, paquet(tx, False, True), 0))
            if tx == 27:
                flux.extend(spontanee(num, 21+num) for num in range(5, 8))
    return tuple(flux)


def source(t, tx):
    return (f"NOVA source numero={t.numero} tx={tx} rx={t.rang-1} charge={len(t.f)} "
            f"fnv={empreinte(INITIAL, t.f):016x}")


PRESSION = "NOVA pression numero=2 tx=0 rx=0 charge=1514 refuse=1"


@lru_cache(maxsize=5)
def session(scenario):
    """Séparer les fragments du canal des trames complètes visibles du client."""
    flux = trajet(scenario)
    n, tailles, sommes = [0, 0], [0, 0], [INITIAL, INITIAL]
    fragments = [0, 0]
    for t in flux:
        if scenario == 3 and t.rang == 22 and t.sens:
            continue
        d = t.sens
        n[d] += 1
        tailles[d] += len(t.f)
        sommes[d] = empreinte(sommes[d], pack("<H", len(t.f)) + t.f)
        fragments[d] += (len(t.f) + 95) // 96
    # Une seule portion de l'échange interrompu. Ni achèvement client
    # ni retour du slot RX du service quand ce dernier a été ouvert.
    interruption = {2: 1, 3: 2, 4: 3}.get(scenario, 0)
    partiel = int(scenario in (2, 3))
    longueur = {2: 342, 3: 97}.get(scenario, 0)
    fragments[0] += int(scenario == 2)
    fragments[1] += int(scenario == 3)
    marques = [scenario, *fragments, interruption, longueur, partiel, n[1] + int(scenario == 3), n[1], 8, 1]
    return (*n, *tailles, *sommes, 3 if interruption else 2), marques


@lru_cache(maxsize=10)
def traces(famille, scenario):
    """Mot mémoire exact et empreinte cumulée par sens, uniquement à la récolte."""
    sommes = [INITIAL, INITIAL]
    lignes = []
    for t in trajet(scenario):
        n = len(t.f)
        case = f"{'rx' if t.sens else 'tx'}={t.rang} index={t.index} longueur={n}"
        desc = descripteur(famille, bool(t.sens), t.index, n)
        remise = f"NOVA remise {case} octets={t.f.hex()}"
        sommes[t.sens] = empreinte(sommes[t.sens], t.f)
        lignes.append((t, f"NOVA descripteur {case} mot={desc.hex()}", t.trace, remise, sommes[t.sens]))
    return tuple(lignes)


def transfert(c, famille, pid, comptes, portal, scenario):
    sommes = [INITIAL, INITIAL]
    spontanees, indices = [], []
    attente = None
    reveils = 0
    if scenario == 4:
        # Prêt ouvert sans arrivée du pair, sans DD ni sollicitation d'avis.
        comptes[3] += 1
        portal(1, True)
        attente, = c.lire(rf"LIEN attente pid={pid} fil=([1-9]\d*) rx=true")
        c.exiger("LIEN stimulus cas=25 epoque=2 courant=0 attente=true")
        c.exiger("LIEN suivi inc=1 bmsr=0/0/0 valide=true deja_ferme=false")
    for t, desc, pair, remise, cumul in traces(famille, scenario):
        d, rang, n = t.sens, t.rang, len(t.f)
        rx = bool(d)
        drapeau = str(rx).lower()
        verifier(comptes[3*d] + 1 == rang, "Rang absolu sans saut")
        if not rx and rang == 1:
            c.exiger("OEM longueur TX refusee avant depot utile=2049")
            c.exiger("NOVA filtre TX refuse rang=1 avant_effet=1")
        differe = rx and rang == 22 and scenario == 1
        if differe:
            comptes[3] += 1
            portal(1, True)
            attente, = c.lire(rf"LIEN attente pid={pid} fil=([1-9]\d*) rx=true")
            c.exiger("NOVA attente rx=22 tx=26 bloque=1")
        if t.numero:
            if t.numero > 1:
                c.exiger(source(t, comptes[0]))
            spontanees.append([rang, comptes[0], n])
        for ligne in ((pair, desc) if rx else (desc, pair)):
            c.exiger(ligne)
        if not differe:
            comptes[3*d] += 1
            portal(1, rx)
            if rang in (257, 513):
                portal(2, rx, "Refus")
                c.exiger(f"NOVA perime rx={d} rang={rang} ancien={rang-256} refuse=1")
            portal(2, rx)
        else:
            c.exiger("NOVA signal rx=22 issue=Maintenu")
            c.exiger(f"LIEN attente confirmee pid={pid} fil={attente} rx=true")
        cause = ((0x8000, 0x10000) if famille == "alx" else (1, 128))[d]
        c.exiger(f"OEM IPC envoi pid={pid} rang={rang} rx={drapeau} cause={cause} "
                 f"bloque_pret={str(differe).lower()}")
        reveils += int(differe)
        if differe:
            c.exiger("NOVA reveil rx=22 pret=1")
        c.exiger(f"OEM plage rang={rang} rx={drapeau} utile={n} observes={n} bords=intacts")
        comptes[3*d + 1] += 1
        portal(3, rx)
        sommes[d] = cumul
        c.exiger(f"OEM IPC recolte pid={pid} rang={rang} index={t.index} rx={drapeau} empreinte={cumul:016x}")
        c.exiger(remise)
        comptes[3*d + 2] += 1
        portal(4, rx)
        portal(4, rx, "Refus")
        if rang in BORNES:
            indices.append([d, rang, t.index, n])
    attendus = {1: [513]*3 + [514]*3, 3: [26]*3 + [22]*3, 4: [0, 0, 0, 1, 0, 0]}
    verifier(comptes == attendus.get(scenario, [26]*3 + [21]*3), "Soldes DMA par sens")
    return sommes, attente, reveils, spontanees, indices


def coupure(c, famille, portal, rx):
    """Aucun nouvel engagement sur le bail d'origine après la perte."""
    c.exiger("LIEN stimulus cas=24 epoque=2 courant=0 attente=false")
    c.exiger("LIEN suivi inc=1 bmsr=0/0/0 valide=true deja_ferme=false")
    portal(1, False, "Refus")
    c.exiger("LIEN stimulus cas=24 epoque=3 courant=24 attente=false")
    pair, distant = BASE
    suivant = meilleur(0x1e1, pair, 0x200, distant)
    resolution = RESOLUTION[famille][suivant]
    c.exiger(f"AUTO variation inc=1 pair={pair:x} distant={distant:x} "
             f"resolution={resolution:x} mbits={suivant}")
    c.exiger("LIEN suivi inc=1 bmsr=0/24/24 valide=true deja_ferme=true")
    portal(1, False, "Refus")
    c.exiger("LIEN suivi inc=1 bmsr=24/24/24 valide=true deja_ferme=true")
    portal(1, True, "Refus")
    c.exiger("LIEN suivi inc=1 bmsr=24/24/24 valide=true deja_ferme=true")
    portal(2, False, "Refus")
    c.exiger("LIEN suivi inc=1 bmsr=24/24/24 valide=true deja_ferme=true")


def clients(c, pid, client, bps, scenario, purge):
    (tx, rx, ntx, nrx, htx, hrx, etat), marques = session(scenario)
    for role, acteur in (("client", client), ("service", pid)):
        c.exiger(f"NOVA bilan role={role} pid={acteur} bps={bps} tx={tx} rx={rx} "
                 f"octets_tx={ntx} octets_rx={nrx} fnv_tx={htx:016x} fnv_rx={hrx:016x} etat={etat}")
        c.exiger(f"NOVA fragments role={role} pid={acteur} valeurs={marques}")
    # Deux sorties Ring 3 dans un ordre libre. Collecte du client après sa
    # sortie. Hors dette, la sortie du pilote est précédée de la purge IPC.
    sorties = set()
    collecte = False
    purge_faite = scenario == 4
    for _ in range(3 if purge_faite else 4):
        ligne = next(c.lignes, "")
        if ligne == purge:
            verifier(not purge_faite and pid not in sorties, "Purge tardive ou répétée")
            purge_faite = True
        elif ligne == f"NOVA client pid={client} resultat=Exit(0)":
            verifier(client in sorties and not collecte, "Collecte du client")
            collecte = True
        else:
            m = re.fullmatch(r"PROC pid=([1-9]\d*) niveau=Ring3 pc=0x[0-9a-f]+ sortie=0", ligne)
            verifier(m and m[1] in (pid, client) and m[1] not in sorties, ("Sortie Ring 3", ligne))
            sorties.add(m[1])
    verifier(collecte and sorties == {client, pid} and purge_faite, "Processus observés")
    return dict(bps=bps, tx=tx, rx=rx, octets=[ntx, nrx], etat="annule" if etat == 3 else "ferme",
                empreintes=[f"{htx:016x}", f"{hrx:016x}"], fragments=marques)


class ChronologieRx(Chronologie):
    """La première offre autonome vient du pair lors de l'armement du modèle."""

    def exiger(self, attendu):
        if attendu.startswith("OEM armement ") and self.scenario != 4:
            super().exiger(source(trajet(self.scenario)[0], 0))
            if self.scenario == 1:
                super().exiger(PRESSION)
        super().exiger(attendu)


def relire(texte, cas):
    profil, famille = cas.rsplit("-", 1)
    verifier(profil in ESSAIS and famille in ("tgp", "alx"), "Profil NovaNet OEM")
    c = ChronologieRx("")
    c.lignes = (l for l in texte.splitlines() if l.startswith(PREFIXES))
    pages = 258 + int(famille == "alx")
    baux = []
    for inc, (mode, annonces, scenario) in enumerate(ESSAIS[profil], 1):
        bail = ouverture(c, famille, mode, inc, pages, baux)
        pid, client, unite = bail["pid"], bail["client"], bail["unite"]
        comptes = [0]*6

        def portal(op, rx=False, issue="Maintenu"):
            c.exiger(f"OEM portal pid={pid} op={op} rx={str(rx).lower()} issue={issue} comptes={comptes}")

        # Le témoin de lien prend trois valeurs en cas de coupure, tandis que
        # l'incarnation du nouveau bail n'avance qu'après le premier rendu.
        c.scenario = scenario
        lien = lire_lien(c, famille, mode, pid, inc, 1 if inc == 1 else 3, annonces, portal)
        dette = mode == 25
        sommes, attente, reveils, spontanees, indices = transfert(c, famille, pid, comptes, portal, scenario)
        if mode == 24:
            coupure(c, famille, portal, comptes[5])
        if not dette:
            c.invalidations(True)
            portal(8, False, "Rendu")
        recus = comptes[2] + comptes[5]
        purge = (f"OEM IPC purge pid={pid} attente={str(dette).lower()} bits=0 attentes={int(dette)} "
                 f"envois={recus} recus={recus} reveils={reveils} tx={sommes[0]:016x} rx={sommes[1]:016x}")
        if dette:
            c.exiger(purge)
            c.exiger(f"LIEN annulation pid={pid} fil={attente} pret=true issue=Conserve(Reprise)")
        service = clients(c, pid, client, lien["mbits"]*1_000_000, scenario, purge)
        masque = 0 if dette else (0x18000 if famille == "alx" else 0x81)
        causes_rx = comptes[3] - int(dette)
        w1c = comptes[0] + causes_rx if famille == "alx" else 0
        c.exiger(f"OEM causes RAM pid={pid} tx={comptes[0]} rx={causes_rx} masque={masque:x} w1c={w1c}")
        c.exiger(f"OEM collecte pid={pid} resultat=Exit(0) comptes={comptes} prises=1")
        retenues = pages if dette else 0
        index = "Some((6, 86))" if dette else "None"
        present = str(dette).lower()
        c.exiger(f"OEM bilan pid={pid} unite={unite} pages={retenues} tables={5 if dette else 0} "
                 f"index={index} contexte={present} route={present} seq={c.rang} voisin=true rendu={str(not dette).lower()}")
        if dette:
            c.exiger(f"OEM readmission refusee pid={pid}")
        if mode > 24:
            c.exiger(f"LIEN nouvelle attribution refusee pid={pid}")
        c.exiger(f"OEM fin cas={mode}")
        baux.append(dict(**bail, **lien, comptes=comptes, service=service,
                         empreintes=[f"{x:016x}" for x in sommes], recus=recus, reveils=reveils,
                         spontanees=spontanees, indices=indices, attente=attente,
                         rendu=not dette, retenues=retenues, invalidations=c.rang))
    c.exiger("SMP arret motif=normal coordinateur=0 attendus=0x1 en_ligne=0x1 ack=0x1 absents=0x0 muets=0x0")
    verifier(next(c.lignes, None) is None, "Événement supplémentaire")
    return dict(cas=cas, famille=famille, baux=baux, invalidations=c.rang)
