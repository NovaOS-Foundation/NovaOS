# SPDX-License-Identifier: MIT
"""Relire les paliers NET4 et les observations du client, sans démarrer de VM."""
import json
from pathlib import Path
import re
import sys

from fil_net2 import dialogue
from lire_net2 import exiger
from lire_vitesses import MODES, meilleur, verifier as verifier_vitesses


# Attendus du lecteur. Aucune valeur n'est fournie au pilote ou au courtier.
# Rang du prochain TX, masque du partenaire, meilleur mode à capacités constantes.
PALIERS = ((1, 127, 100_000), (5, 15, 2_500), (9, 95, 100_000), (13, 127, 100_000))
DERNIER_TX_SERVICE = 16


def formats(mbits):
    exiger(0 < mbits <= (2**64 - 1) // 1_000_000, "Vitesse hors du format LINK")
    # Statut de l'ancien PortStatus. REFUSED n'est jamais un statut tronqué.
    return mbits * 1_000_000, 0 if mbits < 2**16 else 12


def echanges():
    """Un TX et zéro ou un RX. Les pertes UDP et TCP n'avancent pas le rang RX."""
    flux = []
    for sens, trame in dialogue():
        if sens == 0:
            flux.append([trame, b""])
        else:
            exiger(flux and not flux[-1][1], "Réponse sans requête")
            flux[-1][1] = trame
    exiger(len(flux) == 26 and sum(bool(r) for _, r in flux) == 20, "Dialogue NET4")
    return flux


def bornes(serie):
    # Conserver *toutes* les lignes REN, y compris celles d'une incarnation tierce.
    for ligne in serie:
        if ligne.startswith("REN") or re.match(
                r"(?:VIT pilote|NET2 trame|LOT distinct|NTF double) g=1[01] "
                r"|ANX case g=1[01] op=21 rang=1 "
                r"|NTF recolte g=1[01] s=[1-5] ", ligne):
            yield ligne


def parcours(serie, cycles):
    """Appelé dans isolation_q35.relire après les contrôles historiques VIT et NET2."""
    it = iter(bornes(serie))

    def prendre(attendu, prefixe=False):
        lu = next(it, "")
        exiger(lu.startswith(attendu) if prefixe else lu == attendu,
               f"Renégociation, attendu {attendu[:145]}, lu {lu[:145]}")

    exiger(len(cycles) == 10, "Nombre de baux NET4")
    flux = echanges()
    resultats = []
    for g, cycle in enumerate(cycles[:2], 10):
        station, pilote, pair = cycle["processus"]
        port = g - 9
        titulaire = f"g={g} pid={pilote} port={port}"
        client = f"g={g} pid={station} port={port}"
        tx_bit, rx_bit, ack = (1, 128, "icr") if g == 10 else (32768, 65536, "w1c")
        prendre(f"VIT pilote g={g} pid={pilote} mbits=100000 duplex=1")
        rx = 0
        paliers = []
        for tx, (envoi, reponse) in enumerate(flux, 1):
            if len(paliers) < len(PALIERS) and tx == PALIERS[len(paliers)][0]:
                _, annonce, mbits = PALIERS[len(paliers)]
                cfg = len(paliers) + 1
                exiger(meilleur(127, 127, annonce) == mbits, "Mode commun du palier")
                bps, etroit = formats(mbits)
                if cfg > 1:
                    prendre(f"REN suspension {titulaire} cfg={cfg} pair={annonce} "
                            f"tx={tx-1} rx={rx} observe={mbits}")
                    prendre(f"REN reprise {titulaire} cfg={cfg} mbits={mbits} duplex=1 "
                            f"relu={mbits} ancien=1 discordant=1 double=1 tardif=1")
                palier = dict(cfg=cfg, pair=annonce, mbits=mbits, bps=bps, etroit=etroit,
                              tx_debut=tx, rx_debut=rx+1, tx=0, rx=0, octets_tx=0,
                              octets_rx=0, consultations=0)
                paliers.append(palier)
            # Le rendez-vous TX du service précède le journal de la station.
            # Même cette première trace exige déjà la nouvelle configuration.
            prendre(f"NET2 trame g={g} pid={station} sens=0 {envoi.hex()}")
            if tx == 1:
                prendre(f"ANX case g={g} op=21 rang=1 ", prefixe=True)
                prendre(f"REN occupe {titulaire} cfg=1 sens=tx refuse")
            for pid in (pilote, pair):
                prendre(f"NET2 trame g={g} pid={pid} sens=0 {envoi.hex()}")
            if tx <= 5:
                prendre(f"NTF recolte g={g} s={tx} cause={tx_bit} ipc={int(tx != 4)} ack={ack} reste=0")
            if tx == 1:
                prendre(f"LOT distinct g={g} tx_solde=1 rx_du=1")
                prendre(f"REN occupe {titulaire} cfg=1 sens=rx refuse")
            if tx == 5:
                prendre(f"NTF double g={g} arret=0 bits={tx_bit} credit=0")
            if reponse:
                rx += 1
                prendre(f"NET2 trame g={g} pid={pair} sens=1 {reponse.hex()}")
                if rx <= 5:
                    prendre(f"NTF recolte g={g} s={rx} cause={rx_bit} ipc=1 ack={ack} reste=0")
                for pid in (pilote, station):
                    prendre(f"NET2 trame g={g} pid={pid} sens=1 {reponse.hex()}")
            if tx <= DERNIER_TX_SERVICE:
                prendre(f"REN client {client} s={tx} cfg={cfg} mbits={mbits} bps={bps} "
                        f"etroit={etroit} tx={tx} rx={rx} retour={rx}")
                palier["consultations"] += 1
                palier["dernier_client"] = dict(tx=tx, rx=rx, retour=rx)
            palier["tx"] += 1
            palier["rx"] += int(bool(reponse))
            palier["octets_tx"] += len(envoi)
            palier["octets_rx"] += len(reponse)
        # Les répétitions UDP qui suivent le dialogue sont vérifiées par l'empreinte
        # dans lire_net2. Les nombres par palier ci-dessus portent sur le dialogue seul.
        exiger(len(paliers) == 4 and all(p["tx"] and p["rx"] and p["consultations"] == 4
                                          for p in paliers), "Palier sans trafic ou consultation")
        resultats.append(dict(g=g, port=port, client=station, pilote=pilote, pair=pair,
                              paliers_dialogue=paliers))
    exiger(next(it, None) is None, "Événement de renégociation supplémentaire")
    return resultats


def consolider(bilan, releves, lots):
    """Rapprocher registre, comptes du bail, modes et retours IPC déjà relus."""
    exiger(len(releves) == 2 and len(lots) == 10, "Lots de la série")
    bilan["profil"] = "NET4 RAM multidébit avec renégociation"
    soldes = {v: dict(tx=0, rx=0) for v in MODES}
    for b in bilan["baux"][2:]:
        for sens in ("tx", "rx"):
            soldes[b["mbits"]][sens] += b[sens + "_soldes"]
    derniers = echanges()[-2:]
    for r, b, lot in zip(releves, bilan["baux"], lots):
        exiger((r["g"], r["port"], r["pilote"]) == (b["g"], b["port"], b["pilote"])
               and lot["rendu"] and not lot["dette_par_sens"], "Identité ou rendu du lot")
        paliers = r["paliers_dialogue"]
        # Trois tours de 64 allers-retours par taille, hors lectures du client.
        repetitions = 3 * 64
        for i, sens in enumerate(("tx", "rx")):
            udp = sum(len(e[i]) for e in derniers) * repetitions
            exiger(sum(p[sens] for p in paliers) + 2 * repetitions == b[sens + "_soldes"]
                   and sum(p["octets_" + sens] for p in paliers) + udp == b[sens + "_octets"],
                   f"Solde {sens} du dialogue et des répétitions")
            for p in paliers:
                soldes[p["mbits"]][sens] += p[sens]
            soldes[paliers[-1]["mbits"]][sens] += 2 * repetitions
        r.update(cle=str(lot["clé"]), registre=lot["registre"], cadre=lot["cadre"],
                 cfg_repetitions=paliers[-1]["cfg"])
    bilan["renegociation"] = releves
    bilan["soldes_par_mbits"] = soldes
    for mbits in MODES:
        ids = {b["g"] for b in bilan["baux"] if b["mbits"] == mbits}
        ids.update(r["g"] for r in releves if any(p["mbits"] == mbits for p in r["paliers_dialogue"]))
        exiger(ids and all(soldes[mbits].values()), f"Mode sans trafic {mbits}")
        bilan["par_mbits"][mbits] = sorted(ids)


def verifier(brut, niveau):
    bilan = verifier_vitesses(brut, niveau)
    exiger("renegociation" in bilan, "Trace du profil de renégociation obligatoire")
    return bilan


if __name__ == "__main__":
    _, fichier, niveau = sys.argv
    print(json.dumps(verifier(Path(fichier).read_bytes(), niveau), indent=2, ensure_ascii=False))
