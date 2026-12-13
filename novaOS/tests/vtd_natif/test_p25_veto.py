# SPDX-License-Identifier: MIT
"""Relire hors ligne le rapport privé de dépendances P25, sans exécuter la sonde.

Les résultats de forme de l'édition précédente sont vérifiés séparément.
Pour les seuls extraits détaillés, on reconstruit les liens depuis les pièces
et on compare l'effet des dépendances sur les trois dossiers. Les agrégats
de P25-1 ne peuvent pas déclencher une analyse de handles.
"""

import argparse
from collections import Counter, defaultdict
from copy import deepcopy
import json
from pathlib import Path
import unittest

import p25_independant as historique
from p25_independant import comparer, exiger, texte_json


D, M, B = "P25-2-D", "P25-2-M", "P25-2B-D"
# Verdicts sur le corpus exact. La troncature est un veto antérieur,
# distinct du diagnostic sur les usages encore visibles dans le préfixe.
MOTIFS = ("invalide", "forme", "consultation", "gestion", "descendant", "parents_multiples",
          "image_partagee", "stockage", "demarrage", "sans_cible", "limite", "incomplet")


def marques(f):
    stockage, boot = set(), {f["boot"]}
    for h, bloc, disque, fs, demarrage in f.get("dependances", []):
        if bloc or disque or fs:
            stockage.add(h)
        if demarrage:
            boot.add(h)
    for (h, _, c, *_), (mh, mc) in zip(f["ouvertures"], f.get("marques", [])):
        for id_, marque in ((h, mh), (c, mc)):
            if "S" in marque:
                stockage.add(id_)
            if "B" in marque:
                boot.add(id_)
    return stockage, boot


def multiensemble(lignes):
    exiger(type(lignes) is list, "Inventaire non dénombrable")
    return Counter(map(texte_json, lignes))


def recouper(f, c, p):
    """Décoder les lignes projetées et retrouver toutes les relations originales."""
    stockage, boot = marques(f)
    codes = {"ROOT": 1, "PCI": 2, "PATH": 3}
    autres = sorted({x[-1] for x in f["ouvertures"]} - codes.keys())
    codes.update(zip(autres, range(4, 4 + len(autres))))
    champs = dict(source=f["sha256"], roles=[c["racine"], c["nic"], c["enfant"],
                                            *c["bus"], *c["pilote"]],
                  protocoles=codes, tronque=int(f["tronque"]),
                  lignes_hors_comptes=f.get("lignes_hors_comptes") or 0)
    listes = {"usages", "liaisons", "boot", "stockage", "groupes"}
    exiger(type(p) is dict and p.keys() == champs.keys() | listes, "Champs de la projection")
    comparer(champs, {k: p[k] for k in champs}, "Projection")
    noms = {code: proto for proto, code in codes.items()}
    retrouves = []
    exiger(type(p["usages"]) is list, "Usages absents")
    for ligne in p["usages"]:
        exiger(type(ligne) is list and len(ligne) == 6 and all(type(v) is int for v in ligne),
               "Enregistrement de projection")
        h, a, dest, code, attr, compte = ligne
        exiger(code in noms, "Étiquette de protocole")
        retrouves.append([h, a, dest or None, attr, compte, noms[code]])
    exiger(multiensemble(retrouves) == multiensemble(f["ouvertures"]), "Usage omis ou altéré")
    attendus = dict(stockage=list(stockage), boot=list(boot),
                    liaisons=[[b, i] for b, _, i, _ in f["liaisons"]],
                    groupes=[[a, int(z == "X"), t, n, s] for a, z, t, n, s, *_ in f.get("comptes", [])])
    for cle, valeurs in attendus.items():
        exiger(multiensemble(p[cle]) == multiensemble(valeurs), cle)


def diagnostic(f, c):
    """Fermeture de la composante par incidence, indépendamment de l'ordre EFI.

    Une connexion par un agent, un contrôleur ou une image peut révéler un
    usage. Elle ne devient pas pour autant un arc parent → enfant.
    """
    pont, nic, enfant = c["racine"], c["nic"], c["enfant"]
    bus, pilote = c["bus"][0], c["pilote"][0]
    prevus = {(pont, bus, nic, 8, 1, "ROOT"), (pont, bus, pont, 16, 1, "ROOT"),
              (nic, pilote, nic, 16, 1, "PCI"), (nic, pilote, enfant, 8, 1, "PCI")}
    autres = [x for x in f["ouvertures"] if tuple(x) not in prevus]
    voisins, parents, images = (defaultdict(set) for _ in range(3))
    # Les fonctions de contrôleur, d'agent et d'image sont distinctes.
    # Une étiquette numérique partagée n'est pas une déclaration de liaison.
    for h, a, dest, *_ in autres:
        ids = {("H", h), ("A", a)}
        if dest is not None:
            ids.add(("H", dest))
        for handle in ids:
            voisins[handle].update(ids)
    for liaison, _, image, _ in f["liaisons"]:
        for a in (liaison, image):
            voisins["A", a].add(("I", image))
            voisins["I", image].add(("A", a))
        images[image].add(liaison)
    for h, _, dest, attr, *_ in f["ouvertures"]:
        if attr == 8:
            parents[dest].add(h)
    atteints = {("H", nic), ("H", enfant), ("A", pilote), ("I", c["pilote"][1])}
    a_voir = list(atteints)
    while a_voir:
        nouveaux = voisins[a_voir.pop()] - atteints
        atteints.update(nouveaux)
        a_voir.extend(nouveaux)
    lies = [x for x in autres if ("H", x[0]) in atteints]
    etiquettes = {h for _, h in atteints}
    stockage, boot = marques(f)
    multiples = sum(len(hotes) > 1 and ("H", k) in atteints for k, hotes in parents.items())
    partages = sum(len(bindings) > 1 and ("I", i) in atteints for i, bindings in images.items())
    descendants = {k for h, _, k, t, *_ in lies if h == enfant and t == 8}
    # Sur 2B le GET agrégé de l'agent du pilote hors zone n'a aucune cible
    # connue. La ligne BY_HANDLE à contrôleur nul n'indique pas cette lacune.
    sans_cible = any(groupe[1] == "X" for groupe in f.get("comptes", []))
    drapeaux = dict.fromkeys(MOTIFS, False)
    drapeaux.update(
        incomplet=True,
        consultation=any(x[3] in (1, 2, 4) for x in lies),
        gestion=any(x[3] in (8, 16, 32, 48) for x in lies),
        descendant=bool(descendants),
        parents_multiples=bool(multiples),
        image_partagee=bool(partages),
        stockage=bool(etiquettes & stockage),
        demarrage=bool(etiquettes & boot),
        sans_cible=sans_cible,
    )
    drapeaux["motif"] = next(k for k in MOTIFS if drapeaux[k])
    return drapeaux, dict(enfants_directs=len(descendants), parents_multiples=multiples,
                          images_partagees=partages, enregistrements=len(f["ouvertures"]),
                          comptes=sum(x[4] for x in f["ouvertures"]))


def verifier(pages, rapport):
    """Vérifier l'édition historique, puis le transport entier et chaque indicateur."""
    exiger(type(rapport) is dict and rapport.keys() == historique.SOMMES.keys(), "Périmètre")
    avant = {}
    for nom, r in rapport.items():
        exiger(type(r) is dict and r.keys() == {"source", "faits", "controle", "projection", "dependances"}
               and r["source"] == historique.SOMMES[nom], "Pièce " + nom)
        avant[nom] = {"faits": r["faits"], "controle": r["controle"]}
    historique.verifier(pages, avant)
    bilan = {}
    for nom, r in rapport.items():
        f, c = r["faits"], r["controle"]
        if c["commun"] is None:
            exiger(r["dependances"] is None and r["projection"] is None, "Agrégat présenté")
            continue
        recouper(f, c, r["projection"])
        attendu, bilan[nom] = diagnostic(f, c)
        comparer(attendu, r["dependances"], nom + " dépendances")
    return bilan


class Veto(unittest.TestCase):
    pages = rapport = None

    @classmethod
    def setUpClass(cls):
        if cls.pages is None or cls.rapport is None:
            raise unittest.SkipTest("Fournir --pages et --rapport")
        cls.bilan = verifier(cls.pages, cls.rapport)

    def setUp(self):
        self.r = deepcopy(self.rapport)
        self.d, self.m, self.b = (self.r[n] for n in (D, M, B))

    def refus(self):
        with self.assertRaises(ValueError):
            verifier(self.pages, self.r)

    def test_premier_veto_et_dependances(self):
        for nom in ("P25-1-M", "P25-1-D"):
            self.assertEqual(self.r[nom]["controle"]["premier"], "identifiants")
            self.assertIsNone(self.r[nom]["dependances"])
        for nom in (D, M, B):
            r = self.r[nom]
            self.assertIs(r["controle"]["commun"], True)
            self.assertIs(r["controle"]["transfert"], False)
            self.assertEqual(r["controle"]["premier"], "tronque" if nom == D else "autres")
            self.assertEqual(r["dependances"]["motif"], "consultation")
            for cle in ("consultation", "gestion", "incomplet"):
                self.assertIs(r["dependances"][cle], True)
        self.d["controle"]["premier"] = "consultation"
        self.refus()

    def test_chaque_indicateur_est_independant(self):
        for entree in (self.d, self.m, self.b):
            r = entree["dependances"]
            for cle in MOTIFS:
                with self.subTest(drapeau=cle):
                    r[cle] = not r[cle]
                    self.refus()
                    r[cle] = not r[cle]
            r["motif"] = "incomplet"
            self.refus()
            r["motif"] = "consultation"

    def test_ordre(self):
        self.r = dict(reversed(self.r.items()))
        for nom in (B, D, M):
            r = self.r[nom]
            for cle in ("usages", "liaisons", "boot", "stockage", "groupes"):
                r["projection"][cle].reverse()
            for cle in ("ouvertures", "origines", "marques", "numeros_ouvertures", "liaisons",
                        "origines_liaisons", "versions", "versions_liaisons", "numeros_liaisons"):
                if cle in r["faits"]:
                    r["faits"][cle].reverse()
        self.assertEqual(verifier(self.pages, self.r), self.bilan)
        self.b["projection"]["roles"].reverse()
        self.refus()

    def test_espaces_non_fusionnables(self):
        self.assertEqual(self.b["projection"]["roles"], self.d["projection"]["roles"])
        for cle in ("source", "faits", "projection", "dependances"):
            ancien, self.d[cle] = self.d[cle], self.b[cle]
            self.refus()
            self.d[cle] = ancien
        self.d["projection"]["source"] = self.b["source"]
        self.refus()

    def test_agregat_sans_analyse(self):
        for cle in ("dependances", "projection"):
            self.r["P25-1-M"][cle] = self.m[cle]
            self.refus()
            self.r["P25-1-M"][cle] = None

    def test_portee_des_marques(self):
        self.assertEqual(self.d["projection"]["stockage"], [])
        self.assertEqual(self.d["projection"]["boot"], [72])
        self.assertEqual(len(self.m["projection"]["stockage"]), 13)
        self.assertEqual(self.m["projection"]["boot"], [23])
        for nom, marque in ((D, "stockage"), (B, "boot"), (M, "stockage")):
            p = self.r[nom]["projection"]
            p[marque].append(406)
            self.refus()
            p[marque].pop()

    def test_enfants_et_partages(self):
        for nom, mesures in ((D, (0, 6, 0)), (B, (7, 14, 4)), (M, (0, 0, 0))):
            self.assertEqual(mesures, tuple(self.bilan[nom][k] for k in (
                "enfants_directs", "parents_multiples", "images_partagees")))
        self.b["projection"]["liaisons"].remove([137, 162])
        self.refus()

    def test_volumes(self):
        for nom, n, comptes in ((D, 49, 98), (B, 179, 643), (M, 53, 164)):
            p = self.r[nom]["projection"]
            self.assertEqual((len(p["usages"]), sum(x[-1] for x in p["usages"])), (n, comptes))
        for cle in ("usages", "liaisons", "groupes"):
            lignes = self.b["projection"][cle]
            derniere = lignes.pop()
            self.refus()
            lignes.append(lignes[0])
            self.refus()
            lignes[-1] = derniere
        self.b["projection"]["usages"] = self.b["projection"]["usages"][:64]
        self.refus()

    def test_agent_homonyme_ne_devient_pas_un_controleur(self):
        # Structure locale minimale. Une liaison ne crée ni arc BY_CHILD,
        # ni autorisation de rattacher un contrôleur de même numéro.
        f = deepcopy(self.m["faits"])
        c = self.m["controle"]
        f["ouvertures"] = [[c["pilote"][0], 91, None, 1, 1, "PATH"]]
        self.assertFalse(diagnostic(f, c)[0]["consultation"])
        f["ouvertures"][0][1] = c["pilote"][0]
        self.assertTrue(diagnostic(f, c)[0]["consultation"])

    def test_groupes_ne_sont_pas_des_ouvertures(self):
        p = self.b["projection"]
        self.assertEqual(len(p["groupes"]), 94)
        self.assertEqual(sum(g[3] for g in p["groupes"]), 1153)
        self.assertEqual(sum(g[4] for g in p["groupes"]), 263877)
        self.assertEqual(p["lignes_hors_comptes"], 129)
        self.assertTrue([117, 1, 2, 1, 1] in p["groupes"])
        self.assertIs(self.b["dependances"]["sans_cible"], True)
        self.assertIs(self.m["dependances"]["sans_cible"], False)
        p["usages"].append([61, 117, 61, 2, 2, 1])
        self.refus()

    def test_roles_et_protocole(self):
        p = self.m["projection"]
        for cle, valeur in (("tronque", False), ("roles", self.b["projection"]["roles"]),
                            ("protocoles", self.b["projection"]["protocoles"])):
            ancien, p[cle] = p[cle], valeur
            self.refus()
            p[cle] = ancien
        gestion = next(x for x in p["usages"] if x[:5] == [32, 51, 32, 2, 16])
        gestion[3] = 3  # Un autre protocole déclare aussi la gestion sur les mêmes handles.
        self.refus()


def unique(paires):
    resultat = dict(paires)
    exiger(len(resultat) == len(paires), "Champ JSON répété")
    return resultat


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--pages", type=Path, required=True)
    cli.add_argument("--rapport", type=Path, required=True)
    args = cli.parse_args()
    Veto.pages = args.pages
    Veto.rapport = json.loads(args.rapport.read_text(encoding="utf-8"), object_pairs_hook=unique)
    unittest.main(argv=[__file__], verbosity=2)
