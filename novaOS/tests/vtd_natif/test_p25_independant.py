# SPDX-License-Identifier: MIT
"""Contre-épreuves hors ligne sur des copies en mémoire, sans modifier les pages."""

from argparse import ArgumentParser
from copy import deepcopy
from io import BytesIO
import json
from pathlib import Path
import unittest

import p25_independant as p25


D, M, B = "P25-2-D", "P25-2-M", "P25-2B-D"


def sans_doublons(paires):
    objet = dict(paires)
    if len(objet) != len(paires):
        raise ValueError("Clé JSON répétée")
    return objet


class Copie:
    def __init__(self, contenu):
        self.contenu = contenu

    def open(self, mode):
        if mode != "rb":
            raise ValueError("Lecture seule")
        return BytesIO(self.contenu)


class Relecture(unittest.TestCase):
    pages = rapport = None

    @classmethod
    def setUpClass(cls):
        if cls.pages is None:
            raise unittest.SkipTest("Fournir --pages pour les pièces P25")
        if cls.rapport is None:
            # Essai du seul vérificateur. Le rapport du contrôle Rust est
            # confronté séparément en intégration avec l'option --rapport.
            cls.rapport = {}
            for nom in p25.SOMMES:
                faits = p25.source(nom, cls.pages)
                cls.rapport[nom] = dict(faits=faits, controle=p25.forme(faits))
        cls.bilan = p25.verifier(cls.pages, cls.rapport)

    def setUp(self):
        self.r = deepcopy(self.rapport)
        self.d, self.m, self.b = (self.r[n]["faits"] for n in (D, M, B))

    def refus(self):
        with self.assertRaises(ValueError):
            p25.verifier(self.pages, self.r)

    def test_population(self):
        for nom, chiffres in ((D, (49, 98, 17, 15, 2, 2)), (M, (53, 164, 5, 1, 4, 5)),
                              (B, (179, 643, 26, 1, 25, 22))):
            self.assertEqual(chiffres, tuple(self.bilan[nom][cle] for cle in (
                "enregistrements", "somme_n", "agents_distincts", "agents_sans_liaison_visible",
                "liaisons", "images")))
        self.assertEqual(self.b["agents"], 28)
        self.assertEqual((94, 1153, 263877, 129), tuple(self.bilan[B][cle] for cle in (
            "groupes", "lignes_agregees", "somme_agregee", "hors_comptes")))
        self.assertTrue([117, "X", 2, 1, 1, 0, 0] in self.b["comptes"])
        self.assertFalse(any(h[1] == 117 and h[3] == 2 and h[5] == "PCI"
                             for h in self.b["ouvertures"]))

    def test_veto(self):
        for nom, premier, lignes, autres, comptes in (
                ("P25-1-D", "identifiants", 0, 0, 0), ("P25-1-M", "identifiants", 0, 0, 0),
                (D, "tronque", 3, 0, 2), (M, "autres", 3, 2, 15), (B, "autres", 3, 3, 43)):
            c = self.r[nom]["controle"]
            self.assertEqual((premier, lignes, autres, comptes),
                             (c["premier"], c["lignes"], c["autres_pci"], c["comptes_pci"]))
            self.assertIs(c["commun"], True if lignes else None)
            self.assertIs(c["transfert"], False)
            for k, v in (("transfert", True), ("commun", False), ("premier", "ok"), ("lignes", 4)):
                with self.subTest(nom=nom, cle=k):
                    ancien, c[k] = c[k], v
                    self.refus()
                    c[k] = ancien

    def test_ordre(self):
        for f, cles in ((self.b, ("ouvertures", "origines", "marques", "liaisons", "versions",
                                  "origines_liaisons", "comptes", "origines_comptes")),
                        (self.m, ("ouvertures", "numeros_ouvertures", "liaisons", "numeros_liaisons",
                                  "versions_liaisons", "images", "numeros_images", "fichiers_fv"))):
            for cle in cles:
                f[cle].reverse()
        self.assertEqual(self.bilan, p25.verifier(self.pages, self.r))
        self.b["origines"].reverse()
        self.refus()

    def test_integrite(self):
        original = self.pages.read_bytes()
        for b in (original[:-1], original + b" ", original * 3, original[::-1]):
            with self.assertRaises(ValueError):
                p25.verifier(Copie(b), self.r)
        for nom in p25.SOMMES:
            f = self.r[nom]["faits"]
            for cle in ("sha256", "sha256_corps", "sha256_observations"):
                if f.get(cle):
                    ancien, f[cle] = f[cle], "0" * 64
                    self.refus()
                    f[cle] = ancien
        with self.assertRaises(ValueError):
            json.loads('{"nic":1,"nic":2}', object_pairs_hook=sans_doublons)

    def test_sections(self):
        for nom, champ in (("P25-1-D", "origines"), (M, "numeros_images"), (D, "offres")):
            f = self.r[nom]["faits"]
            valeur = f.pop(champ)
            self.refus()
            f[champ] = valeur
        premier = self.r.pop("P25-1-M")
        self.refus()
        self.r["P25-1-M"] = premier
        premier["controle"]["nic"] = self.m["nic"]
        self.refus()

    def test_troncature_et_confusion(self):
        for cle, remplacement in (("tronque", False), ("pci_ouvertures", 43), ("nvme", True),
                                 ("stockage", 13), ("images", self.b["images"]),
                                 ("comptes", self.b["comptes"]), ("handles", 335)):
            ancien, self.d[cle] = self.d[cle], remplacement
            self.refus()
            self.d[cle] = ancien
        self.r[D], self.r[B] = self.r[B], self.r[D]
        self.refus()

    def test_inconnu(self):
        for f, cle, v in ((self.m, "boot", self.d["boot"]), (self.m, "reserves", []),
                          (self.b, "limites", []), (self.b, "nvme", False),
                          (self.b, "lignes_hors_comptes", 0), (self.b, "parents_multiples", {}),
                          (self.b, "images_partagees", {}), (self.b, "protocoles", {}),
                          (self.d, "offres", []), (self.m, "stockage_dessous", 0)):
            ancien, f[cle] = f[cle], v
            self.refus()
            f[cle] = ancien

    def test_multiplicites(self):
        for cle in ("ouvertures", "origines", "marques", "comptes", "origines_comptes",
                    "liaisons", "origines_liaisons", "images", "versions"):
            liste = self.b[cle]
            dernier = liste.pop()
            self.refus()
            liste.append(dernier)
        pci = [x for x in self.m["ouvertures"] if x[5] == "PCI"]
        by_handle = next(x for x in pci if x[3] == 1)
        get = next(x for x in pci if x[3] == 2)
        by_handle[4] -= 1
        get[4] += 1
        self.refus()  # Même somme, autres comptes par ligne.
        self.m["ouvertures"] = deepcopy(self.rapport[M]["faits"]["ouvertures"])
        self.b["comptes"][0][4] += 1
        self.refus()

    def test_roles(self):
        self.assertIn([234, 234, 227, True], self.m["liaisons"])
        self.assertFalse(any(b[0] == 335 for b in self.m["liaisons"]))
        self.assertEqual([137, 162], self.b["images_partagees"]["162"])
        for champ, v in ((0, 335), (1, 227), (2, 234), (3, 1)):
            ligne = next(b for b in self.m["liaisons"] if b[0] == 234)
            ancien, ligne[champ] = ligne[champ], v
            self.refus()
            ligne[champ] = ancien
        self.r[M]["controle"]["bus"].reverse()
        self.refus()

    def test_trio(self):
        # Sur MSI la même gestion apparaît aussi pour PATH. Elle ne
        # peut remplacer une ouverture PCI en changeant le seul libellé.
        for cle, index, valeur in (("ouvertures", 5, "PATH"), ("ouvertures", 4, 2),
                                   ("liaisons", 1, 73), ("liaisons", 2, 51),
                                   ("liaisons", 3, False)):
            f = deepcopy(self.m)
            ligne = (next(x for x in f[cle] if x[:4] == [32, 51, 32, 16] and x[5] == "PCI")
                     if cle == "ouvertures" else next(x for x in f[cle] if x[0] == 72))
            ligne[index] = valeur
            with self.assertRaises(ValueError):
                p25.forme(f)

    def test_bornes_v6(self):
        for nom, maximum, extra in ((M, 335, 8), (D, 578, 14), (B, 578, 23)):
            self.assertEqual((maximum, extra), (self.bilan[nom]["maximum_local"],
                                                self.bilan[nom]["etiquettes_sup_139"]))
            # Une valeur P25 >235 ne signifie pas que 236 identités sont présentes.
            self.assertGreater(self.bilan[nom]["etiquettes_sup_235"], 0)
            self.assertFalse(self.bilan[nom]["au_dela_235_identifiants"])
        self.assertTrue(self.bilan[B]["au_dela_64"])
        for cle in ("ouvertures", "origines", "marques"):
            self.b[cle] = self.b[cle][:64]
        self.refus()

    def test_limites_v6_ne_sont_pas_des_limites_du_lecteur(self):
        for k in (31, 32, 33, 63, 64, 65, 234, 235, 236):
            # Décompte local seulement, hors rapport et hors contrôle de forme.
            lignes = [[5, i + 1, None, 1, 1, "PCI"] for i in range(k)]
            r = p25.bilan(dict(ouvertures=lignes, liaisons=[]))
            self.assertEqual((k, k > 235), (r["identifiants_distincts"], r["au_dela_235_identifiants"]))
            self.assertEqual((k, k, k > 32, k > 64), (r["enregistrements"], r["agents_distincts"],
                                                       r["au_dela_32_agents"], r["au_dela_64"]))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--pages", type=Path, required=True)
    cli.add_argument("--rapport", type=Path)
    args = cli.parse_args()
    Relecture.pages = args.pages
    if args.rapport:
        Relecture.rapport = json.loads(args.rapport.read_text(encoding="utf-8"),
                                       object_pairs_hook=sans_doublons)
    print("Rapport fourni" if args.rapport else "Contrôle isolé sans appel Rust")
    unittest.main(argv=[__file__], verbosity=2)
