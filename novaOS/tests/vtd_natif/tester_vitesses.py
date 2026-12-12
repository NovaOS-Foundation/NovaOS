# SPDX-License-Identifier: MIT
"""Contre-épreuves en mémoire sur une série intacte. Aucune commande à la VM."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from isolation_q35 import relire
from lire_net2 import exiger
from lire_vitesses import MODES, bornes, meilleur, transitions, verifier


def refuser(nom, fonction, *args):
    try:
        fonction(*args)
    except ValueError:
        return
    raise ValueError(f"Altération acceptée : {nom}")


def masques():
    for bit, mode in enumerate(MODES):
        m = 1 << bit
        for offre in ((m, 127, 127), (127, m, 127), (127, 127, 2*m-1)):
            exiger(meilleur(*offre) == mode, "Priorité ou masquage")
    exiger(meilleur(127, 127, 127) == 100_000, "Troncature à 16 bits")
    for offre in ((1, 2, 3), (3, 5, 6), (0, 127, 127), (127, 127, 129), (-1, 1, 1)):
        refuser("offre sans mode commun ou inconnue", meilleur, *offre)


def chronologie(texte, cycles):
    lignes = list(bornes(texte.splitlines()))
    transitions(lignes, cycles)
    compte = 0
    for i, ligne in enumerate(lignes):
        if not ligne.startswith("VIT "):
            continue
        # Chacune des cinq bornes est obligatoire et ne peut franchir la suivante.
        for cas, remplacement in (
            ("absence", [lignes[i+1]]),
            ("double", [ligne, ligne, lignes[i+1]]),
            ("inversion", [lignes[i+1], ligne]),
        ):
            essai = lignes[:i] + remplacement + lignes[i+2:]
            refuser(f"{cas} {ligne}", transitions, essai, cycles)
        compte += 1
    exiger(compte == 50, "Nombre de bornes")
    refuser("événement étranger", transitions, lignes + ["VIT g=20"], cycles)
    i = next(i for i, x in enumerate(lignes) if x.startswith("VIT pilote g=10 "))
    premier = lignes.pop(i+2)
    exiger(premier.startswith("ANX case g=10 op=21 rang=1 "), "Premier dépôt TX")
    lignes.insert(i, premier)
    refuser("dépôt avant accord pilote", transitions, lignes, cycles)
    return 3 * compte + 2


def changer_champ(ligne, ancien, nouveau):
    # Ne jamais confondre « port=1 » avec la fin de « support=127 ».
    champs = ligne.split(" ")
    cle = ancien.partition("=")[0] + "="
    indices = [i for i, champ in enumerate(champs) if champ.startswith(cle)]
    exiger(len(indices) == 1, f"Champ absent ou dupliqué {cle}")
    i = indices[0]
    exiger(champs[i] == ancien or (ancien == "pid=" and champs[i][4:].isdigit()),
           f"Valeur initiale {ancien}")
    champs[i] = nouveau
    return " ".join(champs)


def altérations(texte, niveau):
    lignes = texte.splitlines()
    résultats = []

    def rejet(nom, essai):
        refuser(nom, verifier, essai.encode(), niveau)
        résultats.append(nom)

    for préfixe, ancien, nouveau in (
        ("VIT offre g=10 ", "port=1", "port=2"),
        ("VIT offre g=11 ", "capacites=127", "capacites=255"),
        ("VIT offre g=12 ", "pair=3", "pair=7"),
        ("VIT offre g=13 ", "support=127", "support=3"),
        ("VIT offre g=14 ", "observe=10000", "observe=1000"),
        ("VIT offre g=15 ", "duplex=1", "duplex=0"),
        ("VIT refus g=16 ", "sans_commun=1", "sans_commun=0"),
        ("VIT refus g=17 ", "arme=0", "arme=1"),
        ("VIT regle g=18 ", "relu=2500", "relu=100"),
        ("VIT regle g=19 ", "copie=128", "copie=127"),
        ("VIT actif g=12 ", "g=12", "g=10"),
        ("VIT actif g=13 ", "seconde=refusee", "seconde=acceptee"),
        ("VIT pilote g=14 ", "pid=", "pid=0"),
        ("VIT pilote g=15 ", "mbits=100000", "mbits=34464"),
        ("NET3 courtier g=16 ", "lien=auto", "lien=coupe_refus_reprise"),
        ("LOT distinct g=10 ", "rx_du=1", "rx_du=0"),
        ("NET4 rupture g=12 ", "rx=1", "rx=0"),
        ("NET4 tardif g=13 ", "apres_mort=refus_tx_rx", "apres_mort=refus_tx"),
        ("NTF refus g=14 ", "ancien=12", "ancien=14"),
        ("NTF double g=15 ", "credit=0", "credit=1"),
        ("LOT revoke g=16 ", "avant_mort=1", "avant_mort=0"),
        ("LOT fin g=17 ", "rendre=false", "rendre=true"),
        ("NTF fin g=18 ", "purge=1", "purge=0"),
        ("PAG rendu g=19 ", "n=259", "n=258"),
    ):
        (ligne,) = [x for x in lignes if x.startswith(préfixe)]
        modifiée = changer_champ(ligne, ancien, nouveau)
        rejet(préfixe + ancien, texte.replace(ligne, modifiée, 1))
    # Changer un octet à destination, séparément dans les deux sens.
    for sens, acteur in ((0, 2), (1, 0)):
        (début,) = [x for x in lignes if x.startswith("NET2 debut g=10 ")]
        cible = début.split(" pid=")[1].split()[0].split(",")[acteur]
        préfixe = f"NET2 trame g=10 pid={cible} sens={sens} "
        ligne = next(x for x in lignes if x.startswith(préfixe))
        changé = ligne[:-2] + f"{int(ligne[-2:], 16) ^ 1:02x}"
        rejet(préfixe, texte.replace(ligne, changé, 1))
    sans = "\n".join(x for x in lignes if not x.startswith("VIT"))
    rejet("profil sans événements", sans)
    refuser("profil mixte", relire, sans, niveau)
    return résultats


def tester(brut, niveau, historique):
    masques()
    exiger(changer_champ("port=1 support=127", "port=1", "port=2") == "port=2 support=127",
           "Ciblage du port")
    for ligne in ("support=127", "port=10", "port=1 port=1"):
        refuser("port non unique ou inexact", changer_champ, ligne, "port=1", "port=2")
    texte = brut.decode()
    base = relire(texte, niveau)
    exiger("net4" in base, "Trace NET4 requise")
    bilan = dict(sha256=sha256(brut).hexdigest(), niveau=niveau, historique=historique)
    autre = "EL0" if niveau == "Ring3" else "Ring3"
    refuser("autre ISA", relire, texte, autre)
    if historique:
        exiger("vitesses" not in base, "Trace historique requise")
        refuser("aucune preuve multidébit", verifier, brut, niveau)
        refuser("événement isolé", relire, texte + "\nVIT pilote g=10\n", niveau)
        auto = texte.replace("lien=coupe_refus_reprise", "lien=auto")
        refuser("ancien protocole avec synthèse auto", relire, auto, niveau)
        refuser("synthèse auto sans chronologie", relire, auto + "\nVIT\n", niveau)
        bilan["cycles_historiques"] = len(base["net4"])
    else:
        verifier(brut, niveau)
        bilan["refus_chronologie"] = chronologie(texte, base["net4"])
        bilan["refus_série"] = altérations(texte, niveau)
    return bilan


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("série", type=Path)
    p.add_argument("niveau", choices=("Ring3", "EL0"))
    p.add_argument("--historique", action="store_true")
    args = p.parse_args()
    print(json.dumps(tester(args.série.read_bytes(), args.niveau, args.historique),
                     indent=2, ensure_ascii=False))
