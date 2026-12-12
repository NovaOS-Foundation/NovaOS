# SPDX-License-Identifier: MIT
"""Relire la vitesse du modèle NET4 et le trafic qui a suivi sur chaque bail."""
from hashlib import sha256
import json
from pathlib import Path
import re
import runpy
import sys

from fil_net2 import dialogue
from lire_net2 import exiger


# Attendus privés du scénario. Aucun de ces nombres n'est envoyé à l'invité.
MODES = (10, 100, 1_000, 2_500, 5_000, 10_000, 100_000)
ANNONCES = (127, 31, 3, 7, 63, 127, 1, 3, 15, 31)
VITESSES = (100_000, 5_000, 100, 1_000, 10_000, 100_000, 10, 100, 2_500, 5_000)


def meilleur(port, support, pair):
    exiger(all(0 <= m < 1 << len(MODES) for m in (port, support, pair)), "Mode inconnu")
    commun = port & support & pair
    exiger(commun, "Aucun mode commun")
    return max(v for i, v in enumerate(MODES) if commun & (1 << i))


def bornes(serie):
    # Le contrôle d'octets des trois processus est fait par lire_net2.cycle.
    # Ici on garde les trames à leur place dans la chronologie de l'armement.
    for ligne in serie:
        if ligne.startswith(("VIT", "REN", "LOT arme ", "ANX actif ", "NET2 trame ",
                             "NET2 pilote ", "NET2 fin ")):
            yield ligne
        elif re.match(r"ANX case g=1[0-9] op=21 rang=1 ", ligne):
            yield ligne
        elif re.match(r"LOT copie g=1[0-9] ", ligne):
            # Les copies 30 et 31 appartiennent au test de révocation.
            yield ligne


def transitions(serie, cycles):
    """Appelé aussi par isolation_q35.relire sur les deux ISA, sans VM ici."""
    # Sur la série REN, le second port commence lui aussi à 100 Gbit/s.
    # Son annonce n'est jamais déduite du mode effectivement rapporté.
    renego = any(s.startswith("REN") for s in serie)
    # La projection garde REN pour les contre-épreuves, son ordre détaillé
    # est vérifié séparément par lire_renegociation.parcours.
    it = (s for s in bornes(serie) if not s.startswith("REN"))

    def exact(attendu):
        exiger(next(it, "") == attendu, f"Chronologie, attendu {attendu}")

    trames = 3 * len(list(dialogue()))
    resultats = []
    precedents = {}
    exiger(len(cycles) == len(ANNONCES) == len(VITESSES), "Nombre de baux")
    for g, (b, pair, attendu) in enumerate(zip(cycles, ANNONCES, VITESSES), 10):
        if renego and g == 11:
            pair, attendu = 127, 100_000
        pid = b["processus"][1]
        port = 1 + g % 2
        exiger(b["generation"] == g and b["profil"] == ("TGP" if port == 1 else "ALX"),
               "Incarnation ou géométrie")
        lot = f"g={g} pid={pid}"
        exact(f"LOT copie {lot} programme=1 octets=128")
        m = re.fullmatch(rf"VIT offre {lot} port={port} "
                         r"capacites=([1-9][0-9]{0,2}) support=([1-9][0-9]{0,2}) "
                         r"pair=([1-9][0-9]{0,2}) observe=([1-9][0-9]{0,5}) duplex=1",
                         next(it, ""))
        exiger(m, f"Offre absente ou étrangère, g={g}")
        capacites, support, annonce, observe = map(int, m.groups())
        exiger((capacites, support, annonce) == (127, 127, pair), f"Annonces, g={g}")
        exiger(meilleur(capacites, support, annonce) == attendu == observe,
               f"Résolution, g={g}")
        exact(f"VIT refus {lot} ancien=1 discordant=1 sans_commun=1 relecture=1 arme=0")
        mode = f"mbits={attendu} duplex=1"
        exact(f"VIT regle {lot} {mode} relu={attendu} copie=128")
        exact(f"LOT arme {lot} seconde=refusee")
        exact(f"VIT actif {lot} port={port} {mode} seconde=refusee")
        exact(f"ANX actif {lot} copie=128")
        exact(f"VIT pilote {lot} {mode}")
        for i in range(trames):
            exiger(next(it, "").startswith(f"NET2 trame g={g} "), f"Trafic hors bail, g={g}")
            if i == 0:  # Première trame station puis dépôt TX avant la trace du pilote.
                exiger(next(it, "").startswith(f"ANX case g={g} op=21 rang=1 "),
                       f"Premier dépôt, g={g}")
        exiger(next(it, "").startswith(f"NET2 pilote g={g} "), f"Solde pilote, g={g}")
        exiger(next(it, "").startswith(f"NET2 fin g={g} "), f"Fin du bail, g={g}")
        avant = precedents.get(port)
        if avant:
            exiger(avant["pilote"] != pid and avant["g"] == g - 2, "Ancien titulaire")
            exiger(b["reprise_de"] == (avant["g"] if avant["mort"] else None),
                   "Réattribution après perte du pilote")
        ligne = dict(g=g, port=port, geometrie=b["profil"], pilote=pid, pair=pair,
                     capacites=capacites, support=support,
                     mbits=observe, duplex="integral", mort=b["sortie_imposee"],
                     precedent=avant["g"] if avant else None, reprise_de=b["reprise_de"])
        precedents[port] = ligne
        resultats.append(ligne)
    exiger(next(it, None) is None, "Événement vitesse supplémentaire")
    return resultats


def utile(mesures):
    # Les six tours UDP de NET4 mesurent 64 allers-retours chacun, à 250 Hz.
    # Une charge utile par sens et par aller-retour, sans les en-têtes.
    for taille in (16, 256):
        tours = [m["ticks"] for m in mesures if m["utile"] == taille]
        exiger(len(tours) == 3 and min(tours) > 0, "Mesures UDP")
        bits = 8 * taille * 64 * len(tours)
        yield dict(octets=taille, ticks=tours, bits_utiles_par_sens=bits,
                   bits_par_seconde_par_sens=bits * 250 / sum(tours))


def verifier(brut, niveau):
    from isolation_q35 import relire
    from lire_pages import lire
    from lire_notifications import vérifier

    texte = brut.decode()
    base = relire(texte, niveau)
    exiger("vitesses" in base, "Profil automatique obligatoire")
    baux = lire(texte, niveau, "net4")
    avis = vérifier(texte, baux, "net4")
    # Conserver les règles de propriété, de purge et de restitution de NET4.
    controle = Path(__file__).resolve().parents[2] / "docs/validation/v025-lot-actif/bilan.py"
    chemins = sys.path.copy()
    try:
        lecteur = runpy.run_path(str(controle))
    finally:
        sys.path[:] = chemins  # bilan.py ajoute son chemin pour sa CLI autonome.
    lots = lecteur["rapprocher"](lecteur["bornes"](texte), baux)
    resultats = []
    exiger(len(base["vitesses"]) == len(base["net4"]) == len(lots[8:18]), "Lots incomplets")
    for mode, b, lot in zip(base["vitesses"], base["net4"], lots[8:18]):
        exiger((mode["g"], int(mode["pilote"]), b["tx"], b["rx"], b["tx_du"], b["rx_du"]) ==
               (lot["g"], lot["pilote"], lot["tx"], lot["rx"],
                lot["dette_par_sens"], lot["dette_par_sens"]), "Bail et journal")
        exiger((b["tx"], b["rx"]) == (410, 404) and
               lot["rendu"] == (b["cadre"] == "rendu") == (not mode["mort"]),
               "Trafic ou restitution")
        resultats.append(dict(**mode, tx_soldes=b["tx"], rx_soldes=b["rx"],
                              tx_octets=b["octets_tx"], rx_octets=b["octets_rx"],
                              tx_dus=b["tx_du"], rx_dus=b["rx_du"], rendu=lot["rendu"],
                              motif=lot["motif"], dialogue_sha256=b["dialogue_sha256"],
                              empreinte_avec_repetitions=b["concordance_charge"],
                              udp_invite=list(utile(b["mesures"]))))
    bilan = dict(niveau=niveau, sha256=sha256(brut).hexdigest(),
                 profil="NET4 RAM multidébit", baux=resultats, avis_net4=avis,
                 par_mbits={v: [m["g"] for m in resultats if m["mbits"] == v] for v in MODES})
    if "renegociation" in base:
        from lire_renegociation import consolider
        consolider(bilan, base["renegociation"], lots[8:18])
    return bilan


if __name__ == "__main__":
    _, fichier, niveau = sys.argv
    print(json.dumps(verifier(Path(fichier).read_bytes(), niveau), indent=2, ensure_ascii=False))
