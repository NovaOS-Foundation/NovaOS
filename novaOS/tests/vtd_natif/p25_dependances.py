# SPDX-License-Identifier: MIT
"""Relire séparément les dépendances EFI des cinq pièces P25.

Chaque appel à la sonde de dépendances garde l'espace des identifiants du
fichier d'origine. Les détails et les agrégats se recouvrent. La projection
ne produit ni preuve de complétude, ni clôture d'un usage, ni autorisation.
Le rapport --prive contient des données de travail à conserver hors dépôt.
"""
import argparse
import json
from pathlib import Path
import subprocess
import sys

import p25_independant as temoin
import p25_remise as remise
from plateformes_remise import exiger

DRAPEAUX = ("invalide", "forme", "consultation", "gestion", "descendant", "parents_multiples",
            "image_partagee", "stockage", "demarrage", "sans_cible", "limite", "incomplet")


def _marques(nom, f):
    """Les marques 2B incluent des voisins, les dépendances MSI des protocoles.

    Le nombre de marqueurs dans le relevé tronqué ne donne aucun identifiant
    de stockage à transmettre. Conserver H72 comme démarrage identifié.
    """
    stockage, boot = set(), {f["boot"]}
    if nom == "P25-2B-D":
        exiger(len(f["marques"]) == len(f["ouvertures"]), "Marques manquantes")
        for (h, _, c, *_), (mh, mc) in zip(f["ouvertures"], f["marques"]):
            for ident, marque in ((h, mh), (c, mc)):
                exiger(marque in ("", "S", "B", "SB") and (not marque or ident is not None),
                       "Marque sans handle")
                if "S" in marque:
                    stockage.add(ident)
                if "B" in marque:
                    boot.add(ident)
    elif nom == "P25-2-M":
        for ident, bloc, disque, fs, demarrage in f["dependances"]:
            if bloc or disque or fs:
                stockage.add(ident)
            if demarrage:
                boot.add(ident)
    return sorted(stockage), sorted(boot)


def _codes(noms):
    # Conserver la distinction entre deux protocoles auxiliaires du même
    # hôte. Les indices G de 2B ne sont comparables que dans cette pièce.
    codes = {"ROOT": 1, "PCI": 2, "PATH": 3}
    codes.update((nom, i) for i, nom in enumerate(sorted(set(noms) - codes.keys()), 4))
    return codes


def projection(nom, f, controle):
    """Adapter la pièce recoupée sans retirer d'usage, y compris au-delà du trio."""
    exiger(nom in remise.SOURCES and f["sha256"] == remise.SOURCES[nom], "Source")
    exiger(f["tronque"] is (nom == "P25-2-D"), "Troncature")
    if nom.startswith("P25-1-"):
        exiger(f["nic"] is None and not f["ouvertures"] and not f["liaisons"],
               "Aucun identifiant en P25-1")
        return None
    # Réutiliser uniquement les identités locales extraites des ouvertures
    # et des liaisons, indépendamment de la réponse de la première sonde.
    exiger(f["nic"] == controle["nic"], "Fonction discordante")
    roles = [controle["racine"], f["nic"], controle["enfant"]]
    for cle in ("bus", "pilote"):
        couple = controle[cle]
        exiger(type(couple) is list and len(couple) == 2, "Identités absentes")
        roles.extend(couple)
    for role in roles:
        remise.entier(role, remise.numero(f["handles"]))
    codes = _codes(o[5] for o in f["ouvertures"])
    usages = [[h, a, 0 if c is None else c, codes[p], t, n] for h, a, c, t, n, p in f["ouvertures"]]
    liaisons = []
    for b, d, i, dans_image in f["liaisons"]:
        exiger(b == d and dans_image is True, "Liaison non représentable")
        liaisons.append([b, i])
    stockage, boot = _marques(nom, f)
    groupes = []
    for a, z, t, lignes, compte, _, _ in f.get("comptes", []):
        exiger(z in ("X", "Z"), "Zone inconnue")
        groupes.append([a, int(z == "X"), t, lignes, compte])
    # Zéro hors 2B signifie « sans objet », faute de comptes par agent.
    # Cela ne signifie jamais que l'inventaire est couvert.
    hors = f["lignes_hors_comptes"] if nom == "P25-2B-D" else 0
    return dict(source=f["sha256"], roles=roles, usages=usages, protocoles=codes,
                liaisons=liaisons, stockage=stockage, boot=boot, groupes=groupes,
                lignes_hors_comptes=hors, tronque=int(f["tronque"]))


def donnees(p):
    """Transport numérique privé. Le zéro de contrôleur désigne le nul explicite."""
    source = p["source"]
    exiger(source in {sha for nom, sha in remise.SOURCES.items() if not nom.startswith("P25-1-")},
           "Source sans détail")
    us, ls, st, bt, gs = (p[k] for k in ("usages", "liaisons", "stockage", "boot", "groupes"))
    codes = p["protocoles"]
    exiger(len(p["roles"]) == 7 and all(type(k) is str and k and type(v) is int for k, v in codes.items())
           and codes == _codes(codes), "Dictionnaire ou rôles")
    entete = [*p["roles"], len(us), len(ls), len(st), len(bt), len(gs),
              p["lignes_hors_comptes"], p["tronque"]]
    trame = [entete]
    for h, a, c, proto, attr, compte in us:
        exiger(proto in codes.values(), "Protocole sans nom")
        trame.append([h, a, c, proto, attr, compte])
    trame.extend([b, i] for b, i in ls)
    trame.extend([h] for h in st)
    trame.extend([h] for h in bt)
    trame.extend([a, x, t, n, s] for a, x, t, n, s in gs)
    exiger(all(type(v) is int and 0 <= v < 2**64 for ligne in trame for v in ligne),
           "Entier non représentable")
    return "".join(source + " " + " ".join(map(str, ligne)) + "\n" for ligne in trame).encode("ascii")


def appeler(sonde, entree):
    def objet(champs):
        exiger(len(champs) == len(dict(champs)), "Champ de réponse répété")
        return dict(champs)

    proc = subprocess.run([sonde], input=entree, capture_output=True, check=True)
    exiger(not proc.stderr, "Diagnostic inattendu de la sonde")
    r = json.loads(proc.stdout.decode("ascii"), object_pairs_hook=objet)
    exiger(type(r) is dict and r.keys() == {"motif", *DRAPEAUX}
           and all(type(r[k]) is bool for k in DRAPEAUX), "Forme de la réponse")
    exiger(r["motif"] == next((k for k in DRAPEAUX if r[k]), "ok"), "Priorité des motifs")
    return r


def produire(pages, sonde, relations):
    historique = remise.produire(pages, relations)
    rapport = {}
    for nom, entree in historique.items():
        f = entree["faits"]
        p = projection(nom, f, entree["controle"])
        reponse = None if p is None else appeler(sonde, donnees(p))
        if reponse is not None:
            exiger(reponse["incomplet"], "Aucune preuve indépendante de complétude en P25")
        rapport[nom] = dict(source=f["sha256"], **entree, projection=p, dependances=reponse)
    # La comparaison des anciens verdicts reste extérieure aux deux sondes.
    temoin.verifier(pages, historique)
    return rapport


def bilan(rapport):
    """Conserver les comptes historiques, distinguer la portée des marques."""
    mesures = {nom: temoin.bilan(r["faits"]) for nom, r in rapport.items()}
    synthese = remise.bilan(rapport, mesures)
    for nom, s in synthese.items():
        r = rapport[nom]
        p = r["projection"]
        origine = {"P25-2-D": "agregat", "P25-2B-D": "voisinage", "P25-2-M": "protocoles"}
        s.update(tronque=r["faits"]["tronque"],
                 hors_trio=len(p["usages"]) - s["controle"]["lignes"] if p else None,
                 couverture_independante=None, detachement=False,
                 marques=dict(origine=origine.get(nom, "non_documente"),
                              stockage=p["stockage"] if p else [], boot=p["boot"] if p else []),
                 protocoles=len(p["protocoles"]) if p else 0, dependances=r["dependances"])
    return synthese


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pages", type=Path, required=True, help="transcription privée P25-2B")
    parser.add_argument("--sonde", type=Path, required=True, help="sonde des dépendances")
    parser.add_argument("--relations", type=Path, required=True, help="sonde historique des relations")
    parser.add_argument("--prive", action="store_true", help="rapport intégral en sortie privée")
    args = parser.parse_args()
    resultat = produire(args.pages, args.sonde.resolve(strict=True), args.relations.resolve(strict=True))
    json.dump(resultat if args.prive else bilan(resultat), sys.stdout, indent=2, sort_keys=True)
    print()
