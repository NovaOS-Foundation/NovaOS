# SPDX-License-Identifier: MIT
"""Relire les journaux hôtes de la passe PCI et la sortie distincte du lecteur R05."""

import argparse
from pathlib import Path
import re


def exiger(condition, message):
    if not condition:
        raise ValueError(message)


# Bus 0 de l'épreuve Rust. Chaque fonction zéro présente et monofonction
# écarte ses sept sœurs. Sinon, les huit adresses du slot sont visitées.
FONCTIONS = (0, 8, 16, 24)
ABSENTES = (32 - len(FONCTIONS)) * 8
BUS = (len(FONCTIONS), ABSENTES, 0, 0)
# Vérifications lors de la construction du pont puis aux deux bornes du parcours.
COMPLET = sum(BUS) + 3
AVANT_32 = 2 + len(FONCTIONS)
TEST = "passe_froide::inventaire_indivisible"
ISA = ("aarch64", "x86_64")


def attendre(motif, *, cible="Presence", visites=BUS, lectures=COMPLET, perte=False,
             refus=False, veto=False, retabli=False, rappels=0, consommations=0, emprunts=0):
    presents, absents, incertains, erreurs = visites
    bornes = [int(motif == "Accord")] * 4
    # Une insertion dont le retrait a échoué garde la fenêtre occupée.
    # Un refus PCI entraîne le veto, le veto final peut aussi agir seul.
    return (f"presents={presents} absents={absents} incertains={incertains} erreurs={erreurs} "
            f"cible={cible} lectures={lectures} retraits={lectures - int(perte)} "
            f"presente={str(perte).lower()} doute={str(perte).lower()} "
            f"refus={str(refus).lower()} veto={str(refus or veto).lower()} "
            f"retabli={str(retabli).lower()} reprise=0 rappels={rappels} "
            f"consommations={consommations} emprunts={emprunts} bornes={bornes} motif={motif}")


CAS = {
    "Conforme": attendre("Accord", rappels=1, consommations=1, emprunts=4),
    "SansStockage": attendre("Stockage", rappels=1, consommations=1, emprunts=1),
    # La clé et le relevé divergent. Le banc compte seulement la première passe.
    "Etrangere": attendre("PasseEtrangere", rappels=1, consommations=1, emprunts=1),
    "Abandon": attendre("Abandon", rappels=1),
    # Mutation après le retrait à l'adresse 255, détectée à la relecture du pont.
    "Tardif": attendre("Parcours", refus=True, retabli=True),
    "Retrait": attendre("Retrait", visites=(4, 0, 0, 1), lectures=AVANT_32 + 1, refus=True, perte=True),
    "Incertain": attendre("Incertitude", cible="Incertitude", visites=(3, ABSENTES, 1, 0)),
    "Epuise": attendre("Epuisement", visites=(4, 0, 0, 0), lectures=AVANT_32, refus=True),
    "Veto": attendre("Veto", veto=True),
    # Adresse 32 lue absente, adresse 25 écartée par le caractère monofonction de 24.
    "Absente": attendre("Absence", cible="Absence"),
    "Manquante": attendre("Manque", cible="Manque"),
    # Trois fonctions à la racine, une en aval du pont.
    "Aval": attendre("Stockage", visites=(4, (64 - 4) * 8, 0, 0), lectures=COMPLET + 256,
                     rappels=1, consommations=1, emprunts=1),
    # L'inventaire témoin utilise la même vérification initiale du pont.
    "Instable": attendre("Instable", lectures=2 * COMPLET - 1, refus=True),
    "Reentree": attendre("Reentree", rappels=1, consommations=1, emprunts=1),
}
LIGNES = {cas: f"passe NVMe cas={cas} {faits}" for cas, faits in CAS.items()}


def verifier(journal):
    # Le lanceur écrit l'architecture et l'empreinte de l'exécutable avant
    # chaque série. --test-threads=1 garde toutes les traces dans le même test.
    sections = re.split(r"^(aarch64|x86_64) ([a-f0-9]{64})$", journal, flags=re.M)
    exiger(tuple(sections[1::3]) == ISA and len(set(sections[2::3])) == 2, "Séries Darwin")
    exiger(journal.count(TEST) == len(ISA) and journal.count("passe NVMe ") == len(ISA) * len(CAS),
           "Nombre de tests ou de traces")
    for isa, bloc in zip(ISA, sections[3::3]):
        debut = re.search(r"^test (?:\w+::)*" + TEST + r" \.\.\. ", bloc, re.M)
        exiger(debut is not None, f"{isa} test absent")
        corps, ok, suite = bloc[debut.end():].partition("\nok\n")
        exiger(ok and bloc.count("test result:") == 1
               and re.search(r"^test result: ok\. [1-9]\d* passed; 0 failed;", suite, re.M),
               f"{isa} fin de test ou bilan absent")
        lignes = corps.splitlines()
        exiger(len(lignes) == len(CAS), f"{isa} cardinalité de la passe")
        for ligne, attendu in zip(lignes, LIGNES.values()):
            exiger(ligne == attendu, f"{isa} obtenu {ligne!r}, attendu {attendu!r}")


def verifier_r05(journal):
    # Sortie de projection_r05.py à l'édition c0967769. Le total photographié
    # n'atteste aucune visite individuelle de l'emplacement 00:01.0.
    cible = ("R05 projection segment=0 nvme=22528 pont=232 index_pi=0 offset=16 mots=6 octets=16384 "
             "local=accord visite_absente=8 rejeu_global=incomplet periode=absente stockage=absent reference=refus")
    attendu = [
        "R05 source=5725 sha256=52a257efaa4d2d2f01caa119df223ada261858c8585bbb3dbe38238eee3b0d7f "
        "fonctions=21 projection_sha256=07f848fdeb24b4c92b8428ca85fb03957df30ebc64917c2ec7e49502d0594342",
        "R05 bilan_archive fonctions=21 unites=4 retraits=8857 incertain=False",
        "R05 copies_refusees=14 textes_refuses=6",
        *(f"{isa} {cible}" for isa in ISA),
    ]
    exiger(journal.splitlines() == attendu, "Projection R05 5725 discordante")


def refuser(lecture, altere, nom):
    try:
        lecture(altere)
    except ValueError:
        return
    raise ValueError("Mutation acceptée " + nom)


def mutations(journal, r05):
    # Modifier le même fait sur les deux ISA. Leur simple accord serait trompeur.
    changements = (
        ("Conforme", "absents", "0"),
        ("Conforme", "consommations", "2"),
        ("Conforme", "emprunts", "3"),
        ("Conforme", "bornes", "[1, 1, 1, 0]"),
        ("SansStockage", "motif", "Accord"),
        ("SansStockage", "bornes", "[1, 0, 0, 0]"),
        ("Etrangere", "motif", "Abandon"),
        ("Etrangere", "consommations", "0"),
        ("Abandon", "consommations", "1"),
        ("Abandon", "reprise", "1"),
        ("Tardif", "cible", "Manque"),
        ("Tardif", "retabli", "false"),
        ("Tardif", "reprise", "1"),
        ("Tardif", "refus", "false"),
        ("Tardif", "rappels", "1"),
        ("Retrait", "retraits", str(AVANT_32 + 1)),
        ("Retrait", "presente", "false"),
        ("Retrait", "doute", "false"),
        ("Retrait", "erreurs", "0"),
        ("Incertain", "incertains", "0"),
        ("Epuise", "motif", "Parcours"),
        ("Epuise", "lectures", str(AVANT_32 + 1)),
        ("Veto", "veto", "false"),
        ("Veto", "refus", "true"),
        ("Absente", "cible", "Manque"),
        ("Manquante", "cible", "Absence"),
        ("Aval", "absents", str(ABSENTES)),
        ("Aval", "motif", "Accord"),
        ("Instable", "lectures", str(COMPLET)),
        ("Reentree", "bornes", "[1, 0, 0, 0]"),
    )
    for cas, champ, faux in changements:
        ligne = LIGNES[cas]
        autre = re.sub(rf" {champ}=.*?(?= \w+=|$)", f" {champ}={faux}", ligne)
        exiger(autre != ligne, f"Mutation sans cible {cas} {champ}")
        refuser(verifier, journal.replace(ligne, autre), f"{cas} {champ}")
    # Rejet d'une substitution à nombre de lignes inchangé sur une seule ISA.
    refuser(verifier, journal.replace(LIGNES["Absente"], LIGNES["Manquante"], 1), "doublon")
    refuser(verifier, journal.replace(TEST, "autre", 1), "autre test")
    refuser(verifier_r05, r05.replace("visite_absente=8", "visite_absente=0"), "visite")
    refuser(verifier_r05, r05.replace("reference=refus", "reference=accord"), "stockage")
    return len(changements) + 4


def relire(journal, r05):
    verifier(journal)
    verifier_r05(r05)
    nombre = mutations(journal, r05)
    print(f"Darwin ARM64 et Rosetta x86_64, {len(CAS)} cas par ISA, seul Conforme atteint les quatre bornes.")
    print("R05 5725 séparé, visite 00:01.0 non attestée, aucune référence de stockage.")
    print(f"{nombre} mutations de journaux rejetées.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("emprunt", type=Path)
    parser.add_argument("r05", type=Path)
    args = parser.parse_args()
    relire(args.emprunt.read_text(encoding="utf-8"), args.r05.read_text(encoding="utf-8"))
