# SPDX-License-Identifier: MIT
"""Relire P25 hors ligne. Aucune entrée dans un domaine, aucun titre construit.

L'appel au noyau vérifie la forme des relations observées, y compris à titre
diagnostique sur un extrait tronqué. L'admissibilité de la pièce et les usages
non représentables restent des contrôles séparés. Les rapports complets sont
privés comme la transcription P25-2B.
"""
import argparse
import json
from pathlib import Path
import subprocess
import sys

import p25_dynabook
import p25_msi
from plateformes_remise import PIECES, exiger

SOURCES = {nom: sha for nom, (_, sha) in PIECES.items() if nom.startswith("P25-")}
# Dans plateformes_remise, 2B est le résumé. Ici on lit les neuf pages canoniques.
SOURCES["P25-2B-D"] = "01a57a7f1989887c5b8d873bfab34991b5925845f46901e3f83909bf583f038c"
ENFANT, GESTION = 8, 16


def entier(x, limite):
    exiger(type(x) is int and 0 < x <= limite, "Identifiant ou compte hors plage")
    return x


def numero(x):
    return entier(x, 2**64 - 1)


def unique(selection):
    # Garder les doublons jusqu'au contrôle, même en cas d'identité de contenu.
    return selection[0] if len(selection) == 1 else None


def donnees(source, objets, ouvertures, liaisons):
    """Sérialisation interne entre les deux exécutables hôtes, un appel par pièce."""
    exiger(source in SOURCES.values(), "Relevé sans empreinte")
    ligne = [*map(numero, objets), len(ouvertures), len(liaisons)]
    lignes = [ligne]
    for h, a, c, t, n, _ in ouvertures:
        lignes.append([numero(h), numero(a), numero(c), numero(t), entier(n, 2**32 - 1)])
    for b, d, i, r in liaisons:
        exiger(type(r) is bool, "Portée des rappels")
        lignes.append([numero(b), numero(d), numero(i), int(r)])
    return "".join(source + " " + " ".join(map(str, l)) + "\n" for l in lignes).encode("ascii")


def appeler(executable, entree):
    p = subprocess.run([executable], input=entree, capture_output=True, check=True)
    exiger(not p.stderr and p.stdout in (b"true\n", b"false\n"), "Réponse de la sonde")
    return p.stdout == b"true\n"


def examiner(nom, f, executable):
    """Ne pas créer de fausse racine ni d'agent fictif pour les agrégats P25-1."""
    exiger(nom in SOURCES and f["sha256"] == SOURCES[nom], "Mauvaise pièce")
    exiger(f["tronque"] is (nom == "P25-2-D"), "Portée du relevé")
    resultat = dict(portee="absente", premier="identifiants", commun=None, racine=None,
                    nic=f["nic"], enfant=None, bus=None, pilote=None, lignes=0, liaisons=0,
                    autres_pci=0, comptes_pci=0, transfert=False)
    if f["nic"] is None:
        exiger(nom.startswith("P25-1-") and f["handles"] is None and not f["ouvertures"]
               and not f["liaisons"], "Identifiants absents")
        return resultat
    exiger(not nom.startswith("P25-1-"), "Substitution à des agrégats")
    limite = numero(f["handles"])
    nic = entier(f["nic"], limite)
    boot = entier(f["boot"], limite)
    exiger(boot != nic, "Substitution du démarrage")
    for h, a, c, t, n, proto in f["ouvertures"]:
        entier(h, limite)
        entier(a, limite)
        if c is not None:
            entier(c, limite)
        entier(t, 2**32 - 1)
        entier(n, 2**32 - 1)
        exiger(type(proto) is str and proto, "Protocole manquant")
    for b, d, i, rappels in f["liaisons"]:
        for v in (b, d, i):
            entier(v, limite)
        exiger(type(rappels) is bool, "Rappels")
    images = [entier(i[0], limite) for i in f["images"]]
    # Seules les deux interfaces de la cible ont le sens du contrôle commun.
    # Les usages PATH et les autres protocoles sont conservés sans reclassement.
    pont = [x for x in f["ouvertures"] if x[5] == "ROOT"]
    pci = [x for x in f["ouvertures"] if x[5] == "PCI" and x[0] == nic]
    resultat.update(portee="extrait" if f["tronque"] else "relations",
                    comptes_pci=sum(x[4] for x in pci),
                    autres_pci=sum(x[3] not in (ENFANT, GESTION) for x in pci))

    def veto(motif):
        resultat["premier"] = "tronque" if f["tronque"] else motif
        return resultat

    vers_nic = unique([x for x in pont if x[3] == ENFANT and x[2] == nic])
    if not vers_nic:
        return veto("bus")
    racine, bus = vers_nic[:2]
    resultat["racine"] = racine
    gestion_bus = unique([x for x in pont if x[0] == racine and x[3] == GESTION])
    if not gestion_bus or list(gestion_bus[1:5]) != [bus, racine, GESTION, 1]:
        return veto("gestion_bus")
    gestion = unique([x for x in pci if x[3] == GESTION])
    if not gestion or gestion[2] != nic:
        return veto("pilote")
    pilote = gestion[1]
    suite = unique([x for x in pci if x[3] == ENFANT])
    if (not suite or suite[2] is None or suite[2] == boot
            or any(x[3] == ENFANT and x[2] == suite[2] for x in pont)):
        return veto("enfant")
    enfant = resultat["enfant"] = suite[2]
    lignes = [vers_nic, gestion, suite]
    resultat["lignes"] = len(lignes)
    liaisons = []
    for role, agent in (("bus", bus), ("pilote", pilote)):
        lien = unique([x for x in f["liaisons"] if x[0] == agent])
        if (not lien or lien[0] != lien[1] or not lien[3] or images.count(lien[2]) != 1):
            return veto("liaisons")
        resultat[role] = [lien[0], lien[2]]
        liaisons.append(lien)
    resultat["liaisons"] = len(liaisons)
    # Le noyau reçoit les hôtes, les agents, les cibles et les vrais comptes
    # des trois lignes. En particulier, ne pas déduire l'agent de l'enfant du pilote.
    objets = [racine, nic, enfant, *resultat["bus"], *resultat["pilote"]]
    brut = donnees(f["sha256"], objets, lignes, liaisons)
    resultat["commun"] = appeler(executable, brut)
    if not resultat["commun"]:
        return veto("graphe")
    if resultat["autres_pci"] or any(
        x != vers_nic and (x[2] in (nic, enfant) or x[1] == pilote) for x in pont
    ):
        return veto("autres")
    # Même sans usage annexe visible, P25 n'apporte aucune mesure authentifiée.
    return veto("provenance")


def produire(pages, executable):
    import p25_independant as temoin
    faits = p25_dynabook.releves(pages) | p25_msi.releves()
    exiger(faits.keys() == SOURCES.keys(), "Périmètre des pièces")
    # Recouper toutes les origines avant d'estampiller les lignes. Une même
    # valeur numérique recopiée dans deux dossiers ne donne pas une liaison.
    # Le résultat attendu du lecteur ne participe pas à cet appel.
    for nom, f in faits.items():
        initial = temoin.source(nom, pages)
        temoin.comparer(temoin.normaliser(initial, nom), temoin.normaliser(f, nom), nom)
    return {nom: dict(faits=f, controle=examiner(nom, f, executable))
            for nom, f in faits.items()}


def correspondance(f, agent):
    # Le rapport peut montrer une correspondance numérique avec une image
    # directe sans inventer la déclaration d'un Driver Binding.
    bindings = [x for x in f["liaisons"] if x[0] == agent]
    return dict(agent=agent, declarations=sorted(bindings),
                image_meme_numero=any(i[0] == agent for i in f["images"]))


def bilan(rapport, mesures):
    """Faits de revue. Les listes et les transcriptions privées restent locales."""
    sortie = {}
    for nom, entree in rapport.items():
        f, c = entree["faits"], entree["controle"]
        ouvertures = f["ouvertures"]
        s = dict(source=f["sha256"], controle=c, lignes_globales=f["lignes_globales"],
                 detail=mesures[nom], total_pci=f.get("pci_io", f.get("pci_ouvertures")),
                 relations=[], usages_pci=[], fin_usage=None, origine_authentifiee=None)
        if nom.startswith("P25-1-"):
            # Les zéros du diagnostic dénombrent uniquement les lignes transmises.
            # Le nombre de consultations visible est un agrégat sans identités.
            s["agregats"] = f.get("agregats") or dict(
                driver=f["gestions"], enfant=f["enfants_pci"],
                racine_lignes=f["racine_lignes"], racine_ouvertures=f["racine_ouvertures"],
                autres=s["total_pci"] - f["gestions"] - f["enfants_pci"])
        if c["commun"] is not None:
            s["get_pilote_visibles"] = [
                dict(hote=h, controleur=k, protocole=p, compte=n)
                for h, a, k, t, n, p in sorted(ouvertures, key=lambda x: (
                    x[0], x[1], x[2] or 0, x[3], x[4], x[5]))
                if a == c["pilote"][0] and t == 2]
            for h, a, k, t, n, p in sorted(
                    ouvertures, key=lambda x: (x[5], x[0], x[3], x[1], x[2] or 0, x[4])):
                if p == "ROOT" and k == c["nic"] and t == ENFANT:
                    role = "pont_vers_fonction"
                elif p == "PCI" and h == c["nic"]:
                    role = {GESTION: "gestion_fonction", ENFANT: "fonction_vers_enfant"}.get(t)
                else:
                    continue
                ligne = dict(hote=h, controleur=k, attribut=t, compte=n,
                             **correspondance(f, a))
                if role is None:
                    s["usages_pci"].append(ligne)
                else:
                    s["relations"].append(dict(role=role, **ligne))
            s.update(boot=f["boot"], stockage=f.get("stockage", f.get("stockage_dessous")),
                     arcs_depuis_enfant=sum(h == c["enfant"] and t == ENFANT
                                             for h, _, _, t, _, _ in ouvertures),
                     parents_multiples=len(f["parents_multiples"]) if "parents_multiples" in f else None,
                     images_partagees=len(f["images_partagees"]) if "images_partagees" in f else None)
        if f.get("comptes"):
            # Ne jamais ajouter ces groupes aux enregistrements déjà détaillés.
            s["get_pilote_hors_zone"] = [
                dict(lignes=l, comptes=n, cible=None, protocole=None)
                for a, z, t, l, n, _, _ in f["comptes"]
                if a == c["pilote"][0] and z == "X" and t == 2]
        if f.get("dependances"):
            marques = {x[0] for x in f["dependances"]}
            tests = [x for x in ouvertures if x[1] == c["pilote"][0]
                     and x[3] == 4 and x[5] == "PATH" and x[0] in marques]
            s["tests_path_stockage"] = dict(lignes=len(tests), comptes=sum(x[4] for x in tests),
                                             boot=sum(x[4] for x in tests if x[0] == f["boot"]))
        sortie[nom] = s
    return sortie


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pages", type=Path, required=True, help="transcription privée P25-2B")
    parser.add_argument("--sonde", type=Path, required=True, help="p25_relations compilé sur hôte")
    parser.add_argument("--prive", action="store_true", help="rapport intégral en sortie privée")
    args = parser.parse_args()
    from p25_independant import verifier
    rapport = produire(args.pages, args.sonde.resolve(strict=True))
    mesures = verifier(args.pages, rapport)
    json.dump(rapport if args.prive else bilan(rapport, mesures), sys.stdout, indent=2, sort_keys=True)
    print()


if __name__ == "__main__":
    main()
