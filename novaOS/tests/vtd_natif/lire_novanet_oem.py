# SPDX-License-Identifier: MIT
"""Relire une série NovaNet OEM. Aucune entrée de ce lecteur ne revient à l'invité."""
from functools import lru_cache
import re
from struct import pack

from fil_net2 import dialogue
from lire_auto_oem import BASE, BASSE, TOUTES, RESOLUTION, Chronologie, lire_lien, meilleur
from oem_avis_q35 import INITIAL, empreinte, verifier


# Seules les annonces sont imposées. lire_lien recalcule la résolution de
# famille, le registre relu et le meilleur mode commun à partir des 13 mots.
ESSAIS = {
    "nova-mille": [(10, TOUTES)],
    "nova-cent": [(10, BASE)],
    "nova-dix": [(10, BASSE)],
    "nova-reprise": [(24, TOUTES), (27, BASE)],
    "nova-due": [(25, BASE)],
}
PREFIXES = ("NOVA ", "AUTO ", "OEM ", "LIEN ", "PROC pid=", "SMP arret ")


@lru_cache(maxsize=1)
def fil():
    """Reconstruire les octets hors de Rust, y compris sommes et bourrage.

    Dans ce scénario le pair peut répondre au plus une fois au TX courant.
    Un silence ne consomme aucun rang RX.
    """
    paquets = tuple(dialogue())
    resultat = []
    tx = rx = 0
    silences = []
    for i, (sens, f) in enumerate(paquets):
        prochain = paquets[i + 1] if i + 1 < len(paquets) else (0, b"")
        if sens:
            verifier(tx and not prochain[0], "Réponse orpheline ou multiple")
            rx += 1
        else:
            tx += 1
            if not prochain[0]:
                silences.append(tx)
        n = len(f)
        eth = f[12:14]
        if eth == b"\x08\x06":
            utile = 42
        elif eth == b"\x08\x00":
            utile = 14 + int.from_bytes(f[16:18], "big")
        else:
            verifier(eth == b"\x86\xdd", "EtherType étranger au dialogue")
            utile = 54 + int.from_bytes(f[18:20], "big")
        verifier(n == max(60, utile) and not any(f[utile:]), "Longueur ou bourrage")
        resultat.append((sens, rx if sens else tx, tx, f, len(prochain[1]) if prochain[0] else 0))
    verifier((tx, rx) == (26, 20) and silences == [6, 8, 12, 18, 20, 24],
             "UDP perdu, premier SYN perdu et dernier ACK par famille IP")
    return tuple(resultat)


def descripteur(famille, rx, index, taille):
    """Octets mémoire avant DD pour TX, après le retour de la carte RAM pour RX."""
    verifier(famille in ("alx", "tgp") and 0 <= index < 256 and 60 <= taille <= 1514,
             "Limites de la case")
    if rx:
        if famille == "alx":
            # RRD 16 octets, un RFD (pas de 8), compte avec FCS, bit Updated.
            return pack("<IIII", (16*index + 1) << 16, 0, 0, 0x80000000 | (taille + 4))
        return pack("<QQ", 0, 3 | (taille << 32))  # TGP sans FCS, DD + EOP.
    adresse = 0x100000 + 2048*index
    if famille == "alx":
        return pack("<QQ", 1 << 63 | taille, adresse)
    return pack("<QQ", adresse, 11 << 24 | taille)


def trace_pair(sens, rang, source, f, reponse):
    identite = f"rx={rang} source={source}" if sens else f"tx={rang}"
    suite = "" if sens else f" reponse={reponse}"
    return (f"NOVA pair {identite} charge={len(f)} fnv={empreinte(INITIAL, f):016x}"
            f"{suite} octets={f.hex()}")


def transfert(c, famille, pid, comptes, portal, dette):
    sommes = [INITIAL, INITIAL]  # octets récoltés dans le courtier
    fonctions = [INITIAL, INITIAL]  # longueur LE puis octets, vus par la session
    octets = [0, 0]
    fil_attente = None
    c.exiger("OEM longueur TX refusee avant depot utile=2049")
    c.exiger("NOVA filtre TX refuse rang=1 avant_effet=1")
    for sens, rang, source, f, reponse in fil():
        rx = bool(sens)
        direction = "rx" if rx else "tx"
        drapeau = str(rx).lower()
        n, index = len(f), rang - 1
        mot = descripteur(famille, rx, index, n)
        case = f"{direction}={rang} index={index} longueur={n}"
        desc = f"NOVA descripteur {case} mot={mot.hex()}"
        pair = trace_pair(sens, rang, source, f, reponse)
        # En TX la carte lit le descripteur avant de passer les octets au
        # serveur. En RX les octets sont fournis avant le retour de la case.
        for evenement in ((pair, desc) if rx else (desc, pair)):
            c.exiger(evenement)
        comptes[3*sens] += 1
        portal(1, rx)
        portal(2, rx)
        bloque = rx and rang == 1
        if bloque:
            fil_attente, = c.lire(rf"LIEN attente pid={pid} fil=([1-9]\d*) rx=true")
            if dette:
                c.exiger("LIEN stimulus cas=25 epoque=2 courant=0 attente=true")
                c.exiger("LIEN suivi inc=1 bmsr=0/0/0 valide=true deja_ferme=false")
                # La carte a produit la réponse. Aucune livraison au client.
                break
            c.exiger(f"LIEN attente confirmee pid={pid} fil={fil_attente} rx=true")
        cause = ((0x8000, 0x10000) if famille == "alx" else (1, 128))[sens]
        c.exiger(f"OEM IPC envoi pid={pid} rang={rang} rx={drapeau} cause={cause} "
                 f"bloque_pret={str(bloque).lower()}")
        c.exiger(f"OEM plage rang={rang} rx={drapeau} utile={n} observes={n} bords=intacts")
        comptes[3*sens+1] += 1
        portal(3, rx)
        sommes[sens] = empreinte(sommes[sens], f)
        c.exiger(f"OEM IPC recolte pid={pid} rang={rang} index={index} rx={drapeau} "
                 f"empreinte={sommes[sens]:016x}")
        c.exiger(f"NOVA remise {case} octets={f.hex()}")
        comptes[3*sens+2] += 1
        portal(4, rx)
        portal(4, rx, "Refus")
        if not dette:
            octets[sens] += n
            fonctions[sens] = empreinte(fonctions[sens], pack("<H", n) + f)
    attendus = [1, 1, 1, 1, 0, 0] if dette else [26, 26, 26, 20, 20, 20]
    verifier(fil_attente and comptes == attendus, "Soldes indépendants et attente")
    return sommes, fonctions, octets, fil_attente


def coupure(c, famille, portal):
    """Le dernier TX est soldé. Les nouveaux gestes sont sans effet."""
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
    c.exiger("NOVA RX refuse rang=21 reponse=0")
    c.exiger("LIEN suivi inc=1 bmsr=24/24/24 valide=true deja_ferme=true")
    portal(2, False, "Refus")
    c.exiger("LIEN suivi inc=1 bmsr=24/24/24 valide=true deja_ferme=true")


def ouverture(c, famille, mode, inc, pages, baux):
    pid, canal = c.lire(rf"OEM debut famille={famille.upper()} cas={mode} "
                        r"pid=([1-9]\d*) canal=([1-9]\d*) droits=SEND")
    unite, premier, dernier = c.lire(
        rf"OEM reserve pid={pid} canal={canal} unite=([0-9a-f]+) incarnation={inc} epoque={inc} "
        rf"did=1 index=6 pages={pages} tables=5 premier=([0-9a-f]+) dernier=([0-9a-f]+)")
    adresses = [int(x, 16) for x in (unite, premier, dernier)]
    verifier(len(set(adresses)) == 3 and all(0 < x < 2**64 and x % 4096 == 0 for x in adresses),
             "Adresse RAM du lot")
    c.invalidations(False)
    c.exiger(f"OEM publication pid={pid} issue=Publie")
    if mode >= 24:
        c.exiger(f"LIEN reprise prematuree refusee pid={pid}")
    anciens = set()
    if baux:
        ancien, = baux
        anciens = {ancien["pid"], ancien["client"], ancien["tiers"]}
        verifier(ancien["unite"] == unite and ancien["rendu"] and ancien["canal"] != canal,
                 "Nouvelle admission avant restitution ou ancien titre")
        c.exiger(f"LIEN succession ancien={ancien['pid']} pid={pid} inc=2 epoque=2 "
                 "avis_perime=refuse reception=vide")
    tiers, = c.lire(r"PROC pid=([1-9]\d*) niveau=Ring3 pc=0x[0-9a-f]+ sortie=0")
    c.exiger(f"OEM tiers pid={tiers} titulaire={pid} sans_effet=1")
    client, = c.lire(rf"NOVA liaison pilote={pid} client=([1-9]\d*) inc={inc} epoque={inc} port=71")
    acteurs = {pid, tiers, client}
    verifier(len(acteurs) == 3 and not acteurs & anciens and max(map(int, (*acteurs, canal))) < 2**64,
             "Identités des processus et titre")
    for _ in range(inc):
        c.exiger(f"OEM perime pid={pid} avant_effet=1")
    return dict(pid=pid, client=client, tiers=tiers, canal=canal, unite=unite, incarnation=inc,
                epoque=inc, premier=premier, dernier=dernier, mode=mode)


def observer_clients(c, pid, client, bps, dette, comptes, octets, fonctions, purge):
    # La réponse annulée ne fait pas une paire de service achevée. Dans ce cas
    # les comptes OEM montrent séparément le TX soldé et le prêt RX encore dû.
    tx, rx = (0, 0) if dette else (comptes[2], comptes[5])
    for role, acteur in (("client", client), ("service", pid)):
        c.exiger(f"NOVA bilan role={role} pid={acteur} bps={bps} tx={tx} rx={rx} "
                 f"octets_tx={octets[0]} octets_rx={octets[1]} fnv_tx={fonctions[0]:016x} "
                 f"fnv_rx={fonctions[1]:016x} etat={3 if dette else 2}")
    # Les deux sorties Ring 3 après déblocage peuvent s'entrelacer. Le join du
    # client doit suivre sa sortie et précéder la collecte finale du pilote.
    sorties = set()
    collecte = False
    # Une perte pendant RECEIVE a déjà purgé l'attente. Au nominal,
    # fermer_livraison intervient au décès du pilote, avant sa trace PROC.
    purge_faite = dette
    for _ in range(3 if dette else 4):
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
    verifier(collecte and sorties == {client, pid}, "Processus observés")
    return dict(bps=bps, tx=tx, rx=rx, octets=octets, etat="annule" if dette else "ferme",
                empreintes=[f"{v:016x}" for v in fonctions])


def relire(texte, cas):
    profil, famille = cas.rsplit("-", 1)
    verifier(profil in ESSAIS and famille in ("tgp", "alx"), "Profil NovaNet OEM")
    c = Chronologie("")
    c.lignes = (l for l in texte.splitlines() if l.startswith(PREFIXES))
    pages = 258 + int(famille == "alx")
    baux = []
    for inc, (mode, annonces) in enumerate(ESSAIS[profil], 1):
        bail = ouverture(c, famille, mode, inc, pages, baux)
        pid, client, unite = bail["pid"], bail["client"], bail["unite"]
        comptes = [0]*6

        def portal(op, rx=False, issue="Maintenu"):
            c.exiger(f"OEM portal pid={pid} op={op} rx={str(rx).lower()} issue={issue} comptes={comptes}")

        # Le témoin de lien prend trois valeurs en cas de coupure, tandis que
        # l'incarnation du nouveau bail n'avance qu'après le premier rendu.
        lien = lire_lien(c, famille, mode, pid, inc, 1 if inc == 1 else 3, annonces, portal)
        dette = mode == 25
        sommes, fonctions, octets, attente = transfert(c, famille, pid, comptes, portal, dette)
        if mode == 24:
            coupure(c, famille, portal)
        if not dette:
            c.invalidations(True)
            portal(8, False, "Rendu")
        recus = comptes[2] + comptes[5]
        purge = (f"OEM IPC purge pid={pid} attente={str(dette).lower()} bits=0 attentes={int(dette)} "
                 f"envois={recus} recus={recus} reveils={int(not dette)} tx={sommes[0]:016x} rx={sommes[1]:016x}")
        if dette:
            c.exiger(purge)
            c.exiger(f"LIEN annulation pid={pid} fil={attente} pret=true issue=Conserve(Reprise)")
        service = observer_clients(c, pid, client, lien["mbits"]*1_000_000, dette, comptes, octets, fonctions, purge)
        masque = 0x18000 if famille == "alx" else 0x81
        w1c = comptes[0] + comptes[3] if famille == "alx" else 0
        c.exiger(f"OEM causes RAM pid={pid} tx={comptes[0]} rx={comptes[3]} masque={masque:x} w1c={w1c}")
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
                         empreintes=[f"{x:016x}" for x in sommes], recus=recus, reveils=int(not dette),
                         rendu=not dette, retenues=retenues, invalidations=c.rang))
    c.exiger("SMP arret motif=normal coordinateur=0 attendus=0x1 en_ligne=0x1 ack=0x1 absents=0x0 muets=0x0")
    verifier(next(c.lignes, None) is None, "Événement supplémentaire")
    return dict(cas=cas, famille=famille, baux=baux, invalidations=c.rang)
