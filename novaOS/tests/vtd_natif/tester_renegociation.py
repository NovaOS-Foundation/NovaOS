# SPDX-License-Identifier: MIT
"""Contre-épreuves du lecteur REN sur copies en mémoire d'une série acquise."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from isolation_q35 import relire
from lire_net2 import exiger
from lire_renegociation import bornes, formats, parcours, verifier
from tester_vitesses import changer_champ, refuser


def bornes_formats():
    # Calcul de référence du lecteur, distinct de l'exécution du service.
    for mbits, bps, etroit in (
        (1, 1_000_000, 0), (2_500, 2_500_000_000, 0), (65_535, 65_535_000_000, 0),
        (65_536, 65_536_000_000, 12), (100_000, 100_000_000_000, 12),
        (18_446_744_073_709, 18_446_744_073_709_000_000, 12),
    ):
        exiger(formats(mbits) == (bps, etroit), "Conversion Mbit/s, bit/s ou refus étroit")
    for mbits in (-1, 0, 18_446_744_073_710, 2**64 - 1):
        refuser("débordement ou vitesse absente", formats, mbits)


def chronologie(texte, cycles):
    # Rejouer uniquement les bornes rapprochées, dans leur ordre d'origine.
    # Les mutations des messages et des soldes complets sont vérifiées plus bas.
    lignes = list(bornes(texte.splitlines()))
    parcours(lignes, cycles)
    refus = 0
    evenements = 0
    for i, ligne in enumerate(lignes):
        if not ligne.startswith("REN "):
            continue
        evenements += 1
        for cas, modif in (
            ("absence", [lignes[i+1]]),
            ("doublon", [ligne, ligne, lignes[i+1]]),
            ("inversion", [lignes[i+1], ligne]),
        ):
            refuser(f"{cas} {ligne}", parcours, lignes[:i] + modif + lignes[i+2:], cycles)
            refus += 1
        for champ in ligne.split()[2:]:
            cle, sep, valeur = champ.partition("=")
            if not sep or not valeur.isascii() or not valeur.isdecimal():
                continue
            autre = changer_champ(ligne, champ, f"{cle}={int(valeur)+1}")
            refuser(f"champ {ligne} {cle}", parcours, lignes[:i] + [autre] + lignes[i+1:], cycles)
            refus += 1
    exiger(evenements == 2 * (2 + 3 * 2 + 16), "Nombre d'événements REN")
    return refus


def mutations(texte, niveau):
    lignes = texte.splitlines()
    resultats = []

    def rejet(nom, copie):
        exiger(lignes != copie, f"Contre-épreuve sans effet {nom}")
        refuser(nom, verifier, "\n".join(copie).encode(), niveau)
        resultats.append(nom)

    def modifier(nom, prefixe, conditions, ancien, nouveau):
        indices = [i for i, x in enumerate(lignes)
                   if x.startswith(prefixe) and set(conditions.split()) <= set(x.split())]
        exiger(len(indices) == 1, f"Champ ambigu {nom}")
        i = indices[0]
        copie = lignes.copy()
        copie[i] = changer_champ(lignes[i], ancien, nouveau)
        rejet(nom, copie)

    rejet("sans REN", [x for x in lignes if not x.startswith("REN")])
    rejet("sans le second port", [x for x in lignes if not x.startswith("REN") or "g=11" not in x.split()])
    rejet("après le rendu", lignes + [next(x for x in lignes if x.startswith("REN client "))])
    for g in (10, 11):
        pilote = next(x for x in lignes if x.startswith(f"VIT pilote g={g} ")).split()[3]
        client = next(x for x in lignes if x.startswith(f"REN client g={g} ")).split()[3]
        profil = f"g={g}"
        cc = "REN client " + profil + " "
        modifier(profil+" client confondu avec le pilote", cc, "s=1", client, pilote)
        modifier(profil+" troncature u16", cc, "s=1", "mbits=100000", "mbits=34464")
        modifier(profil+" mauvaise unité", cc, "s=2", "bps=100000000000", "bps=100000")
        modifier(profil+" refus étroit perdu", cc, "s=3", "etroit=12", "etroit=0")
        modifier(profil+" vitesse d'ouverture", cc, "s=5", "mbits=2500", "mbits=100000")
        modifier(profil+" ancien client refusé à tort", cc, "s=6", "etroit=0", "etroit=12")
        modifier(profil+" RX créé sans réponse", cc, "s=8", "rx=6", "rx=8")
        modifier(profil+" oubli de retour", cc, "s=9", "retour=7", "retour=6")
        modifier(profil+" génération inchangée à même vitesse", cc, "s=13", "cfg=4", "cfg=3")
        modifier(profil+" annonce sans accord", "REN suspension ", profil+" cfg=2", "pair=15", "pair=0")
        modifier(profil+" confirmation ancienne", "REN reprise ", profil+" cfg=3", "ancien=1", "ancien=0")
        modifier(profil+" double confirmation", "REN reprise ", profil+" cfg=4", "double=1", "double=0")
        modifier(profil+" double crédit", "NTF double ", profil+" arret=0", "credit=0", "credit=1")
        modifier(profil+" rendu manquant", "LOT fin ", profil, "rendre=true", "rendre=false")
        # Premier TX puis premier RX vus par le destinataire de chacun des paliers.
        debut = next(x for x in lignes if x.startswith(f"NET2 debut g={g} "))
        station, _, pair = debut.split(" pid=")[1].split()[0].split(",")
        for sens, pid, rangs in ((0, pair, (1, 5, 9, 13)), (1, station, (1, 5, 7, 10))):
            dest = f"NET2 trame g={g} pid={pid} sens={sens} "
            indices = [i for i, x in enumerate(lignes) if x.startswith(dest)]
            for cfg, rang in enumerate(rangs, 1):
                copie = lignes.copy()
                i = indices[rang-1]
                copie[i] = copie[i][:-2] + f"{int(copie[i][-2:], 16) ^ 1:02x}"
                rejet(f"{profil} cfg={cfg} sens={sens} octet chez le destinataire", copie)
    return resultats


def tester(brut, niveau, historique):
    bornes_formats()
    texte = brut.decode()
    base = relire(texte, niveau)
    bilan = dict(sha256=sha256(brut).hexdigest(), niveau=niveau, historique=historique)
    if historique:
        exiger("vitesses" in base and "renegociation" not in base, "Trace multidébit antérieure attendue")
        refuser("historique sans preuve de renégociation", verifier, brut, niveau)
        refuser("marqueur ajouté", relire, texte + "\nREN\n", niveau)
    else:
        lecture = verifier(brut, niveau)
        # Deux fois quatre TX et deux RX du préfixe ont changé de vitesse.
        attendus = {10: (410, 404), 100: (820, 808), 1_000: (410, 404),
                    2_500: (418, 408), 5_000: (410, 404), 10_000: (410, 404),
                    100_000: (1_222, 1_208)}
        exiger({v: (c["tx"], c["rx"]) for v, c in lecture["soldes_par_mbits"].items()}
               == attendus, "Ventilation des soldes entre les configurations")
        bilan["refus_chronologie"] = chronologie(texte, base["net4"])
        bilan["refus_serie"] = mutations(texte, niveau)
    return bilan


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("serie", type=Path)
    p.add_argument("niveau", choices=("Ring3", "EL0"))
    p.add_argument("--historique", action="store_true")
    args = p.parse_args()
    print(json.dumps(tester(args.serie.read_bytes(), args.niveau, args.historique),
                     indent=2, ensure_ascii=False))
