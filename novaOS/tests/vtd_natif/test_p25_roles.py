# SPDX-License-Identifier: MIT
"""Éprouver le transport hôte et recouper les cinq pièces P25 séparément."""
import argparse
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch

import p25_roles as r

D, M, B = "P25-2-D", "P25-2-M", "P25-2B-D"


class Pieces(unittest.TestCase):
    pages = sonde = None

    @classmethod
    def setUpClass(cls):
        if cls.pages is None or cls.sonde is None:
            raise unittest.SkipTest("Fournir --pages et --sonde")
        with patch.object(r, "appeler", wraps=r.appeler) as appels:
            cls.rapport = r.produire(cls.pages, cls.sonde)
        cls.flux = [args[1] for args, _ in appels.call_args_list]
        cls.resume = r.bilan(cls.pages, cls.rapport)

    def setUp(self):
        self.r = deepcopy(self.rapport)

    def refus(self):
        with self.assertRaises(ValueError):
            r.bilan(self.pages, self.r)

    def test_trois_flux_pour_cinq_pieces(self):
        attendus = {r.temoin.SOMMES[n] for n in (D, M, B)}
        self.assertEqual(len(self.flux), 3)
        for flux in self.flux:
            lignes = flux.decode("ascii").splitlines()
            sha, _, _ = lignes[0].split()
            attendus.remove(sha)
            self.assertTrue(all(l.startswith(sha + " ") for l in lignes))
        self.assertFalse(attendus)
        for nom, n in (("P25-1-D", 43), ("P25-1-M", 15)):
            s = self.resume[nom]
            self.assertIsNone(s["transport"])
            self.assertEqual(s["pci"], [n, 1, 1])
            self.assertEqual(s["racine"], [1, 1])
            self.r[nom]["transport"] = self.r[D]["transport"]
            self.refus()
            self.r[nom]["transport"] = None

    def test_perimetres(self):
        for nom, lignes, n, hors, cumul in ((D, 2, 2, 45, 94), (M, 4, 15, 47, 147),
                                           (B, 5, 43, 172, 598)):
            s = self.resume[nom]
            t = s["transport"]
            self.assertEqual(s["detail"]["racine"], dict(enregistrements=2, ouvertures=2))
            self.assertEqual(s["detail"]["pci"], dict(enregistrements=lignes, ouvertures=n))
            self.assertEqual(s["detail"]["hors"], dict(enregistrements=hors, ouvertures=cumul))
            self.assertEqual(t["racine"], [1, 1])
            self.assertEqual(t["pci"], [n, 1, 1])
            self.assertIs(t["agent_commun"], True)
            self.assertEqual(t["consultations"], lignes - 2)
            self.assertEqual(t["veto"], "couverture_absente" if nom == D else "usages")
            self.assertEqual(t["sans_controleur"], int(nom != D))
            self.assertEqual((t["listes"], t["liberations"]), (2, 2))
            self.assertIs(s["tronque"], nom == D)
            self.assertIs(t["couverture"], False)
            self.assertIs(t["remise"], False)

    def test_agregats_et_marques_separes(self):
        self.assertEqual(self.resume[B]["agregats"], dict(groupes=94, lignes_agregees=1153,
                         somme_agregee=263877, hors_comptes=129))
        self.assertEqual(self.resume[B]["marques"], {"S": 12, "B": 6})
        self.assertEqual(self.resume[M]["dependances"], 13)
        for cle in ("marques", "comptes", "origines"):
            lignes = self.r[B]["faits"][cle]
            derniere = lignes.pop()
            self.refus()
            lignes.append(derniere)

    def test_invariance_du_verdict(self):
        for nom in (D, M, B):
            f = self.r[nom]["faits"]
            roles = list(reversed(r.selection(f)))
            entree = r.donnees(f["sha256"], f["nic"], f["tronque"], roles)
            t = r.appeler(self.sonde, entree)
            r.verifier_transport(f["sha256"], f["nic"], f["tronque"], roles, t,
                                 self.r[nom]["transport"]["veto"])

    def test_origine_et_extrait(self):
        p = self.r[D]
        # Le pont et la cible ont les mêmes numéros dans deux relevés distincts.
        for cle in ("faits", "transport"):
            original, p[cle] = p[cle], self.r[B][cle]
            self.refus()
            p[cle] = original
        p["transport"]["source"] = r.temoin.SOMMES[B]
        self.refus()
        p["transport"]["source"] = r.temoin.SOMMES[D]
        p["transport"]["tronque"] = False
        self.refus()
        p["faits"]["tronque"] = False
        self.refus()

    def test_ordre_et_omission(self):
        t = self.r[M]["transport"]
        t["roles"].reverse()
        self.assertEqual(r.bilan(self.pages, self.r), self.resume)
        ligne = t["roles"].pop()
        self.refus()
        t["roles"].append(t["roles"][0])
        self.refus()
        t["roles"][-1] = ligne
        ligne[-1] += 1
        self.refus()

    def test_verdicts_et_types(self):
        t = self.r[B]["transport"]
        for cle, valeur in (("veto", "ok"), ("veto", "couverture_absente"), ("veto", "incoherent"),
                            ("listes", 1), ("liberations", 1), ("remise", True),
                            ("couverture", True), ("agent_commun", 1), ("consultations", 41),
                            ("pci", [43, 1, 2]), ("racine", [2, 2]), ("sans_agent", False)):
            with self.subTest(champ=cle):
                original, t[cle] = t[cle], valeur
                self.refus()
                t[cle] = original
        t["roles"][0][1] += 1
        self.refus()

    def test_jeu_incomplet(self):
        self.r.pop(B)
        self.refus()
        with self.assertRaises(ValueError):
            r.bilan(self.pages.parent, self.rapport)

    def test_non_confusion_path_et_pci(self):
        f = self.r[M]["faits"]
        pci = next(x for x in f["ouvertures"] if x[5] == "PCI" and x[3] == 16)
        self.assertTrue(any(x[:5] == pci[:5] and x[5] == "PATH" for x in f["ouvertures"]))
        pci[5] = "PATH"
        self.refus()


# Numéros et sommes fictifs. Aucun lien avec les pièces, y compris si une
# valeur isolée devait coïncider. Format identique à celui du transport P25.
NIC = 9002
PONT = [[9001, 9010, 9001, 1, 16, 1], [9001, 9010, NIC, 1, 8, 1]]
GESTION = [NIC, 9011, NIC, 2, 16, 1]
ENFANT = [NIC, 9011, 9003, 2, 8, 1]
GET = [NIC, 9012, NIC, 2, 2, 1]
SIMPLE = [NIC, 9013, 0, 2, 1, 9]


def fictif(roles, tronque=False):
    texte = "synthese PCI " + r.temoin.texte_json([NIC, tronque, roles])
    return sha256(texte.encode("ascii")).hexdigest()


class Transport(unittest.TestCase):
    sonde = None

    @classmethod
    def setUpClass(cls):
        if cls.sonde is None:
            raise unittest.SkipTest("Fournir --sonde")

    def mesurer(self, roles, veto, tronque=False):
        sha = fictif(roles, tronque)
        self.assertNotIn(sha, r.temoin.SOMMES.values())
        entree = r.donnees(sha, NIC, tronque, roles)
        obtenu = r.appeler(self.sonde, entree)
        r.verifier_transport(sha, NIC, tronque, roles, obtenu, veto)
        return obtenu

    def test_agregats_egaux_agents_differents(self):
        a = self.mesurer(PONT + [GESTION, ENFANT, GET, SIMPLE], "usages")
        autre = list(ENFANT)
        autre[1] = GET[1]
        b = self.mesurer(PONT + [GESTION, autre, GET, SIMPLE], "incoherent")
        for cle in ("racine", "pci", "consultations"):
            self.assertEqual(a[cle], b[cle])
        self.assertIs(a["agent_commun"], True)
        self.assertIs(b["agent_commun"], False)
        self.assertNotEqual(a["roles"], b["roles"])

    def test_permutation_partage(self):
        partage = [NIC, GESTION[1], ENFANT[2], 2, 2, 6]
        roles = PONT + [GESTION, ENFANT, GET, SIMPLE, partage]
        a = self.mesurer(roles, "usages")
        b = self.mesurer(list(reversed(roles)), "usages")
        self.assertCountEqual(a["roles"], b["roles"])
        self.assertEqual(a["veto"], b["veto"])
        self.assertEqual(a["consultations"], 3)
        self.assertEqual(a["pci"], [18, 1, 1])
        self.assertIs(a["agent_commun"], True)

    def test_parents_et_portee_du_pont(self):
        etranger = [9001, 9010, 9004, 1, 8, 2]
        t = self.mesurer(PONT + [etranger, GESTION, ENFANT], "couverture_absente")
        self.assertEqual(t["racine"], [1, 1])
        self.assertIn(etranger, t["roles"])
        autre = [[9005, 9015, NIC, 1, 8, 1]]
        t = self.mesurer(PONT + autre + [GESTION, ENFANT], "incoherent")
        self.assertEqual(t["racine"], [2, 2])
        self.assertEqual((t["listes"], t["liberations"]), (3, 3))
        self.assertEqual(t["veto"], "incoherent")

    def test_cumul_superieur_a_u32(self):
        cons = [NIC, 9014, 0, 2, 1, 2**32 - 1]
        t = self.mesurer(PONT + [GESTION, ENFANT, cons, GET], "usages")
        self.assertEqual(t["pci"], [2**32 + 2, 1, 1])
        self.assertEqual(t["consultations"], 2)

    def test_nul_et_multiplicite(self):
        for ligne in ([NIC, 0, 9003, 2, 8, 1], [NIC, 9011, 9003, 2, 8, 2]):
            t = self.mesurer(PONT + [GESTION, ligne, SIMPLE], "incoherent")
            self.assertIsNone(t["agent_commun"])
            self.assertEqual(t["sans_controleur"], 1)
            self.assertEqual(t["sans_agent"], int(ligne[1] == 0))

    def test_liste_absente_et_liste_partielle(self):
        for lignes in (PONT, [GESTION], [ENFANT], [GET, SIMPLE]):
            t = self.mesurer(lignes, "incoherent", tronque=True)
            self.assertEqual(t["listes"], 1)
            self.assertIsNone(t["agent_commun"])
        t = self.mesurer(PONT + [GESTION, ENFANT], "couverture_absente", tronque=True)
        self.assertTrue(t["tronque"])
        self.assertIs(t["couverture"], False)

    def test_agent_commun_ne_prouve_pas_la_cible(self):
        manque = [NIC, GESTION[1], 0, 2, 8, 1]
        a = self.mesurer(PONT + [GESTION, ENFANT], "couverture_absente")
        b = self.mesurer(PONT + [GESTION, manque], "incoherent")
        self.assertIs(b["agent_commun"], True)
        self.assertEqual(a["pci"], b["pci"])
        self.assertEqual(b["sans_controleur"], 1)

    def test_ouverture_ciblee_du_pont(self):
        # Une consultation de la cible via le pont n'incrémente pas le
        # compteur de consultations du protocole PCI de la carte.
        ligne = [9001, 9012, NIC, 1, 2, 1]
        t = self.mesurer(PONT + [ligne, GESTION, ENFANT], "usages")
        self.assertEqual(t["consultations"], 0)

    def test_refus_au_transport(self):
        roles = PONT + [GESTION, ENFANT]
        entree = r.donnees(fictif(roles), NIC, False, roles)
        prefixe, derniere = entree.rstrip(b"\n").rsplit(b"\n", 1)
        cote = derniere.split()
        for i, changement in ((0, fictif(PONT).encode("ascii")), (5, b"3"), (6, b"0"),
                              (6, b"4294967296")):
            with self.subTest(champ=i, valeur=changement):
                ligne = list(cote)
                ligne[i] = changement
                modifiee = prefixe + b"\n" + b" ".join(ligne) + b"\n"
                p = subprocess.run([self.sonde], input=modifiee, capture_output=True)
                self.assertGreater(p.returncode, 0)
                self.assertEqual(p.stdout, b"")

    def test_entree_incomplete(self):
        entree = r.donnees(fictif(PONT), NIC, False, PONT)
        for extrait in (b"", entree.splitlines(keepends=True)[0], entree[:-1]):
            p = subprocess.run([self.sonde], input=extrait, capture_output=True)
            self.assertGreater(p.returncode, 0)
            self.assertFalse(p.stdout)

    def test_entiers_et_cible(self):
        for i, v in ((0, 42), (1, -1), (2, None), (3, 3), (4, True), (5, 2**32)):
            ligne = list(GESTION)
            ligne[i] = v
            with self.assertRaises(ValueError):
                r.donnees(fictif(PONT), NIC, False, [ligne])


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--pages", type=Path, required=True)
    cli.add_argument("--sonde", type=Path, required=True)
    args = cli.parse_args()
    Pieces.pages = args.pages
    Pieces.sonde = Transport.sonde = args.sonde.resolve(strict=True)
    unittest.main(argv=[__file__], verbosity=2)
