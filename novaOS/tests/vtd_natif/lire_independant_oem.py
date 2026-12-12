# SPDX-License-Identifier: MIT
"""Réception hors ligne du profil OEM à observations séparées.

Le programme du client ne sert qu'à reconstruire le trafic du test.
Le noyau ne lit ni cette recette, ni le verdict calculé ici.
"""
from functools import lru_cache
import re
from struct import pack
from typing import NamedTuple

from lire_auto_oem import BASE, TOUTES, lire_lien
from lire_autonome_oem import BORNES, ChronologieRx, Trame, paquet, source
from lire_novanet_oem import PREFIXES as HISTORIQUES, descripteur, fil, ouverture
from oem_avis_q35 import INITIAL, empreinte, verifier

PREFIXES = (*HISTORIQUES, "OBS ")


class Profil(NamedTuple):
    fin_tx: int
    offres: int
    incident: str = ""

    @property
    def dette(self):
        return self.offres == 0


ESSAIS = {
    "obs-rx": Profil(0, 1),
    "obs-court": Profil(26, 1),
    "obs-mini": Profil(31, 2),
    "obs-asym": Profil(257, 7),
    "obs-long": Profil(513, 7),
    "obs-due": Profil(0, 0),
    "obs-absent": Profil(0, 1, "origine"),
    "obs-discordant": Profil(0, 1, "position-tx"),
    "obs-etranger": Profil(0, 1, "incarnation"),
    "obs-curseur": Profil(26, 1, "position-rx"),
}


@lru_cache(maxsize=10)
def dialogue(p):
    """Ordre des datagrammes et des réponses. Les réponses absentes ne créent aucun rang RX."""
    flux = []
    rx = 0

    def autonome(numero):
        nonlocal rx
        rx += 1
        flux.append(Trame(1, rx, 0, paquet(numero, True, True), 0, numero))

    if not p.dette:
        autonome(1)
    if p.fin_tx:
        for d, r, src, f, n in fil():
            rx += d
            flux.append(Trame(d, rx if d else r, src, f, n))
        for num in range(2, min(4, p.offres)+1):
            autonome(num)
        for tx in range(27, p.fin_tx+1):
            f = paquet(tx, False, False)
            flux.append(Trame(0, tx, tx, f, len(f)))
            rx += 1
            flux.append(Trame(1, rx, tx, paquet(tx, False, True), 0))
            if tx == 27:
                for num in range(5, p.offres+1):
                    autonome(num)
    return tuple(flux)


def fin(famille, t):
    """Reconstruire le retour, distinct du descripteur émis avant DD en TX."""
    rx, n, j = bool(t.sens), len(t.f), t.index
    alx = famille == "alx"
    mot = bytearray(descripteur(famille, rx, j, n))
    if not rx and not alx:
        mot[12] = 1  # DD
    rfd = 0x200000 + 2048*j if alx and rx else 0
    cons = f"Some({t.rang % 256})" if alx and not rx else "None"
    cause = ((0x8000, 0x10000) if alx else (1, 128))[t.sens]
    ligne = (f"OBS fin incarnation=1 rx={str(rx).lower()} rang={t.rang} index={j} mot={mot.hex()} "
             f"rfd={rfd:016x} cons={cons} n={n} cause={cause:08x}")
    return ligne, cause


@lru_cache(maxsize=20)
def observations(p, famille):
    """Calculer une fois par profil les octets et les marques de la recette."""
    sommes, session = [INITIAL, INITIAL], [INITIAL, INITIAL]
    octets, fragments = [0, 0], [0, 0]
    lignes = []
    for t in dialogue(p):
        d, n = t.sens, len(t.f)
        case = f"{'rx' if d else 'tx'}={t.rang} index={t.index} longueur={n}"
        avant = descripteur(famille, bool(d), t.index, n)
        depot = f"NOVA descripteur {case} mot={avant.hex()}"
        remise = f"NOVA remise {case} octets={t.f.hex()}"
        retour, cause = fin(famille, t)
        sommes[d] = empreinte(sommes[d], t.f)
        session[d] = empreinte(session[d], pack("<H", n) + t.f)
        fragments[d] += (n+95)//96
        octets[d] += n
        lignes.append((t, depot, t.trace, retour, cause, sommes[d], remise))
    return lignes, octets, fragments, session


def transfert(c, famille, pid, p, comptes, portal):
    sommes = [INITIAL, INITIAL]
    spontanees, indices = [], []
    attente = None
    if p.dette:
        # Prêt ouvert sans écriture de descripteur de fin et sans avis.
        comptes[3] += 1
        portal(1, True)
        attente, = c.lire(rf"LIEN attente pid={pid} fil=([1-9]\d*) rx=true")
        c.exiger("LIEN stimulus cas=25 epoque=2 courant=0 attente=true")
        c.exiger("LIEN suivi inc=1 bmsr=0/0/0 valide=true deja_ferme=false")
    lignes, octets, fragments, session = observations(p, famille)
    for t, depot, pair, retour, cause, cumul, remise in lignes:
        d, rang, n = t.sens, t.rang, len(t.f)
        rx, drapeau = bool(d), str(bool(d)).lower()
        verifier(comptes[3*d] + 1 == rang, "Rang absolu sans saut")
        if not rx and rang == 1:
            c.exiger("OEM longueur TX refusee avant depot utile=2049")
            c.exiger("NOVA filtre TX refuse rang=1 avant_effet=1")
        differe = t.numero == 2
        if differe:
            comptes[3] += 1
            portal(1, True)
            attente, = c.lire(rf"LIEN attente pid={pid} fil=([1-9]\d*) rx=true")
            c.exiger("NOVA attente rx=22 tx=26 bloque=1")
        if t.numero:
            if t.numero > 1:
                c.exiger(source(t, comptes[0]))
            spontanees.append([rang, comptes[0], n])
        for ligne in ((pair, depot) if rx else (depot, pair)):
            c.exiger(ligne)
        if differe:
            c.exiger(retour)
            c.exiger("NOVA signal rx=22 issue=Maintenu")
            c.exiger(f"LIEN attente confirmee pid={pid} fil={attente} rx=true")
        else:
            comptes[3*d] += 1
            portal(1, rx)
            if rang in (257, 513):
                portal(2, rx, "Refus")
                c.exiger(f"NOVA perime rx={d} rang={rang} ancien={rang-256} refuse=1")
            c.exiger(retour)
            portal(2, rx)
        c.exiger(f"OEM IPC envoi pid={pid} rang={rang} rx={drapeau} cause={cause} "
                 f"bloque_pret={str(differe).lower()}")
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
    tx, rx = comptes[2], comptes[5]
    verifier(tx == p.fin_tx and rx == tx - (6 if tx else 0) + p.offres, "Silences, offres et soldes")
    verifier(comptes == [tx]*3 + [rx + int(p.dette), rx, rx], "Encours par sens")
    return sommes, attente, spontanees, indices, octets, fragments, session


def processus(c, pid, client, bps, p, tx, rx, octets, fragments, session, purge):
    marques = [4 if p.dette else 1, *fragments, 3 if p.dette else 0, 0, 0, rx, rx, 8, 1]
    for role, acteur in (("client", client), ("service", pid)):
        c.exiger(f"NOVA bilan role={role} pid={acteur} bps={bps} tx={tx} rx={rx} "
                 f"octets_tx={octets[0]} octets_rx={octets[1]} fnv_tx={session[0]:016x} "
                 f"fnv_rx={session[1]:016x} etat={3 if p.dette else 2}")
        c.exiger(f"NOVA fragments role={role} pid={acteur} valeurs={marques}")
    # Le témoin de sortie du client doit précéder son join. L'ordre des
    # deux sorties est libre, avec purge avant la disparition du titulaire.
    restants = {client: 0, pid: 12 if p.incident else 0}
    collecte, purge_faite = False, p.dette
    for _ in range(3 if p.dette else 4):
        ligne = next(c.lignes, "")
        if ligne == purge:
            verifier(not purge_faite and pid in restants, "Purge tardive ou répétée")
            purge_faite = True
        elif ligne == f"NOVA client pid={client} resultat=Exit(0)":
            verifier(client not in restants and not collecte, "Collecte du client")
            collecte = True
        else:
            m = re.fullmatch(r"PROC pid=([1-9]\d*) niveau=Ring3 pc=0x[0-9a-f]+ sortie=(\d+)", ligne)
            verifier(m and restants.pop(m[1], None) == int(m[2]), ("Sortie Ring 3", ligne))
    verifier(collecte and not restants and purge_faite, "Processus observés")
    return dict(bps=bps, tx=tx, rx=rx, octets=octets, etat="annule" if p.dette else "ferme",
                empreintes=[f"{x:016x}" for x in session], fragments=marques)


class ChronologieObservation(ChronologieRx):
    """Le profil doit annoncer ses entrées même en l'absence de toute fin."""

    def __init__(self, texte, profil):
        super().__init__("")
        self.profil = profil
        # À l'armement de ce profil, première offre avec pression ou dette.
        self.scenario = 4 if profil.dette else 1
        self.lignes = (l for l in texte.splitlines() if l.startswith(PREFIXES))

    def lire(self, motif):
        groupes = super().lire(motif)
        if motif.startswith("NOVA liaison "):
            self.exiger(f"OBS programme inc=1 tx={self.profil.fin_tx} offres={self.profil.offres}")
        return groupes


def relire(texte, cas):
    profil, famille = cas.rsplit("-", 1)
    verifier(profil in ESSAIS and famille in ("tgp", "alx"), "Profil OEM observé")
    p = ESSAIS[profil]
    c = ChronologieObservation(texte, p)
    pages = 258 + int(famille == "alx")
    mode, annonces = (25, BASE) if p.dette else (10, TOUTES)
    bail = ouverture(c, famille, mode, 1, pages, [])
    pid, client, unite = bail["pid"], bail["client"], bail["unite"]
    comptes = [0]*6

    def portal(op, rx=False, issue="Maintenu"):
        c.exiger(f"OEM portal pid={pid} op={op} rx={str(rx).lower()} issue={issue} comptes={comptes}")

    lien = lire_lien(c, famille, mode, pid, 1, 1, annonces, portal)
    sommes, attente, spontanees, indices, octets, fragments, session = transfert(
        c, famille, pid, p, comptes, portal)
    tx, rx = comptes[2], comptes[5]
    rendu = not (p.dette or p.incident)
    if not p.dette:
        c.exiger(f"OBS controle inc=1 files={comptes} recoltes={[tx, tx, rx, rx]}")
        if p.incident:
            c.exiger(f"OBS injection={p.incident}")
            portal(8, False, "Conserve(Reprise)")
        else:
            c.invalidations(True)
            c.exiger(f"OBS retrait inc=1 tx={tx} rx={rx} purges=2")
            portal(8, False, "Rendu")
    recus, reveils = tx + rx, int(attente is not None and not p.dette)
    purge = (f"OEM IPC purge pid={pid} attente={str(p.dette).lower()} bits=0 attentes={int(p.dette)} "
             f"envois={recus} recus={recus} reveils={reveils} tx={sommes[0]:016x} rx={sommes[1]:016x}")
    if p.dette:
        c.exiger(purge)
        c.exiger(f"LIEN annulation pid={pid} fil={attente} pret=true issue=Conserve(Reprise)")
    service = processus(c, pid, client, lien["mbits"]*1_000_000, p, tx, rx, octets, fragments, session, purge)
    masque = 0 if p.dette else (0x18000 if famille == "alx" else 0x81)
    w1c = tx + rx if famille == "alx" else 0
    c.exiger(f"OEM causes RAM pid={pid} tx={tx} rx={rx} masque={masque:x} w1c={w1c}")
    c.exiger(f"OEM collecte pid={pid} resultat=Exit({12 if p.incident else 0}) comptes={comptes} prises=1")
    retenues = 0 if rendu else pages
    index = "None" if rendu else "Some((6, 86))"
    present = str(not rendu).lower()
    c.exiger(f"OEM bilan pid={pid} unite={unite} pages={retenues} tables={0 if rendu else 5} "
             f"index={index} contexte={present} route={present} seq={c.rang} voisin=true rendu={str(rendu).lower()}")
    if not rendu:
        c.exiger(f"OEM readmission refusee pid={pid}")
    if p.dette:
        c.exiger(f"LIEN nouvelle attribution refusee pid={pid}")
    c.exiger(f"OEM fin cas={mode}")
    c.exiger("SMP arret motif=normal coordinateur=0 attendus=0x1 en_ligne=0x1 ack=0x1 absents=0x0 muets=0x0")
    verifier(next(c.lignes, None) is None, "Événement supplémentaire")
    resultat = dict(**bail, **lien, comptes=comptes, service=service,
                    empreintes=[f"{x:016x}" for x in sommes], recus=recus, reveils=reveils,
                    spontanees=spontanees, indices=indices, attente=attente,
                    incident=p.incident, rendu=rendu, retenues=retenues, invalidations=c.rang)
    return dict(cas=cas, famille=famille, baux=[resultat], invalidations=c.rang)
