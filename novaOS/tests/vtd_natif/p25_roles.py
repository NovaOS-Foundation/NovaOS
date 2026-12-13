# SPDX-License-Identifier: MIT
"""Relire les rôles ROOT et PCI de P25 avec la sonde hôte de transport.

Une invocation par relevé détaillé. Les étiquettes ne valent que dans leur
pièce, y compris si deux fichiers présentent les mêmes numéros. Le rapport
--prive contient le détail des pages et doit rester hors du dépôt.
"""

import argparse
import json
from pathlib import Path
import re
import subprocess

import p25_dynabook
import p25_independant as temoin
import p25_msi
from p25_independant import comparer, exiger


VETOS = {"indisponible", "epuisement", "incoherent", "usages", "couverture_absente"}


def selection(faits):
    """Sélection du producteur, en conservant toutes les lignes du pont."""
    roles = []
    for h, a, c, t, n, protocole in faits["ouvertures"]:
        if protocole == "ROOT":
            code = 1
        elif protocole == "PCI" and h == faits["nic"]:
            code = 2
        else:
            continue
        roles.append([h, a, 0 if c is None else c, code, t, n])
    return roles


def donnees(source, nic, tronque, roles):
    """Chaque ligne porte le même SHA. Un contrôleur nul est codé par zéro."""
    exiger(type(source) is str and re.fullmatch("[0-9a-f]{64}", source)
           and type(tronque) is bool, "Source")
    exiger(type(nic) is int and 0 < nic < 2**64 and roles, "Cible ou listes absentes")
    lignes = [f"{source} {nic} {int(tronque)}\n"]
    for ligne in roles:
        exiger(len(ligne) == 6 and all(type(x) is int and 0 <= x < 2**64 for x in ligne)
               and ligne[0] and ligne[3] in (1, 2) and (ligne[3] == 2) == (ligne[0] == nic)
               and all(0 < x < 2**32 for x in ligne[4:]), "Ligne de transport")
        lignes.append(source + " " + " ".join(map(str, ligne)) + "\n")
    return "".join(lignes).encode("ascii")


def unique(paires):
    objet = dict(paires)
    exiger(len(objet) == len(paires), "Champ JSON répété")
    return objet


def appeler(sonde, entree):
    p = subprocess.run([sonde], input=entree, capture_output=True, check=True)
    exiger(not p.stderr, "Diagnostic inattendu de la sonde")
    return json.loads(p.stdout.decode("ascii"), object_pairs_hook=unique)


def verifier_transport(source, nic, tronque, roles, resultat, veto):
    """Recalcul extérieur, sans inférer de liste vide à partir d'une omission."""
    exiger(type(resultat) is dict and type(resultat.get("roles")) is list, "Réponse")
    exiger(type(veto) is str and veto in VETOS, "Motif de refus")
    lus = resultat["roles"]
    exiger(len(lus) == len(roles) and all(type(l) is list and len(l) == 6
           and all(type(x) is int for x in l) for l in lus), "Rôles manquants ou invalides")
    rattachements = [r for r in roles if r[3] == 1 and r[2] == nic and r[4] == 8]
    pci = [r for r in roles if r[3] == 2 and r[0] == nic]
    pilotes = [r for r in pci if r[4] == 16]
    enfants = [r for r in pci if r[4] == 8]
    commun = None
    if len(pilotes) == len(enfants) == 1:
        pilote, enfant = pilotes[0], enfants[0]
        if pilote[5] == enfant[5] == 1 and pilote[1] and enfant[1]:
            commun = pilote[1] == enfant[1]
    listes = len({(r[0], r[3]) for r in roles})

    def total(lignes):
        return sum(r[5] for r in lignes)

    attendu = dict(source=source, tronque=tronque, listes=listes, liberations=listes,
                   racine=[len(rattachements), total(rattachements)],
                   pci=[total(pci), total(pilotes), total(enfants)], roles=sorted(roles),
                   couverture=False, remise=False, agent_commun=commun, veto=veto,
                   consultations=sum(r[4] in (1, 2, 4) for r in pci),
                   sans_agent=sum(r[1] == 0 for r in roles),
                   sans_controleur=sum(r[2] == 0 for r in roles))
    # Le tri conserve les répétitions. Vérifier également les types JSON.
    comparer(attendu, dict(resultat, roles=sorted(lus)), "Transport")


def produire(pages, sonde):
    releves = {**p25_dynabook.releves(pages), **p25_msi.releves()}
    exiger(releves.keys() == temoin.SOMMES.keys(), "Périmètre")
    rapport = {}
    for nom, f in releves.items():
        exiger(f["sha256"] == temoin.SOMMES[nom] and f["tronque"] is (nom == "P25-2-D"),
               "Attribution")
        transport = None
        if nom.startswith("P25-1-"):
            exiger(f["nic"] is None and not f["ouvertures"], "Substitution en P25-1")
        else:
            entree = donnees(f["sha256"], f["nic"], f["tronque"], selection(f))
            transport = appeler(sonde, entree)
        rapport[nom] = dict(faits=f, transport=transport)
    return rapport


def quantites(lignes):
    return dict(enregistrements=len(lignes), ouvertures=sum(l[4] for l in lignes))


def bilan(pages, rapport):
    """Seconde lecture des pièces, avec les ancres et les marques d'origine."""
    exiger(type(rapport) is dict and rapport.keys() == temoin.SOMMES.keys(), "Périmètre")
    synthese = {}
    for nom, entree in rapport.items():
        exiger(type(entree) is dict and entree.keys() == {"faits", "transport"}
               and type(entree["faits"]) is dict, "Sections")
        f = temoin.source(nom, pages)
        exiger(f.keys() == entree["faits"].keys(), "Champs du relevé")
        comparer(temoin.normaliser(f, nom), temoin.normaliser(entree["faits"], nom), nom)
        t = entree["transport"]
        s = synthese[nom] = dict(source=f["sha256"], tronque=f["tronque"],
                                 couverture=False, remise=False)
        if f["nic"] is None:
            exiger(t is None, "Transport sur simple agrégat")
            if nom == "P25-1-M":
                a = f["agregats"]
                pci = [f["pci_io"], a["driver"], a["enfant"]]
            else:
                a = f
                pci = [f["pci_ouvertures"], f["gestions"], f["enfants_pci"]]
            s.update(portee="comptes", transport=None, pci=pci,
                     racine=[a["racine_lignes"], a["racine_ouvertures"]])
            continue

        groupes = {"racine": [], "pci": [], "hors": []}
        for ligne in f["ouvertures"]:
            cle = "hors"
            if ligne[5] == "ROOT":
                cle = "racine"
            if ligne[5] == "PCI" and ligne[0] == f["nic"]:
                cle = "pci"
            groupes[cle].append(ligne)
        roles = [[h, a, c or 0, code, attribut, n]
                 for code, cle in enumerate(("racine", "pci"), 1)
                 for h, a, c, attribut, n, _ in groupes[cle]]
        # Dans les trois extraits, le trio est cohérent. Les seules lignes PCI
        # en plus sont des consultations. Le veto traite les deux protocoles,
        # indépendamment des autres données et de la troncature du relevé.
        structure = temoin.forme(f)
        lectures = sum(l[3] in (1, 2, 4) for l in groupes["pci"])
        exiger(structure["commun"] is True and structure["autres_pci"] == lectures,
               "Rôles hors de la portée P25")
        veto = "usages" if lectures else "couverture_absente"
        verifier_transport(f["sha256"], f["nic"], f["tronque"], roles, t, veto)
        s.update(portee="extrait_tronque" if f["tronque"] else "detail_cible",
                 lignes_globales=f["lignes_globales"],
                 detail={k: quantites(v) for k, v in groupes.items()},
                 transport={k: v for k, v in t.items() if k not in ("roles", "source", "tronque")})
        if nom == temoin.B:
            # Ces comptes recouvrent le détail et ne complètent aucune liste.
            mesures = temoin.bilan(f)
            s["agregats"] = {k: mesures[k] for k in
                             ("groupes", "lignes_agregees", "somme_agregee", "hors_comptes")}
            s["marques"] = {m: sum(m in h or m in c for h, c in f["marques"]) for m in "SB"}
        if nom == "P25-2-M":
            s["dependances"] = len(f["dependances"])
    return synthese


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--pages", type=Path, required=True)
    cli.add_argument("--sonde", type=Path, required=True)
    cli.add_argument("--prive", action="store_true")
    args = cli.parse_args()
    complet = produire(args.pages, args.sonde.resolve(strict=True))
    resume = bilan(args.pages, complet)
    print(json.dumps(complet if args.prive else resume, sort_keys=True, indent=2))
