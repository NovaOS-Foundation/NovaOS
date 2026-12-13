# SPDX-License-Identifier: MIT
"""Contre-épreuves sur copies. La sonde de l'assemblage est réellement appelée."""
import argparse
from copy import deepcopy
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch

import p25_independant as temoin
import p25_remise as r


class Decouverte(unittest.TestCase):
    def test_decouverte_sans_entrees_privees(self):
        class SansEntrees(Raccord):
            pages = sonde = None

        with patch.object(r, "produire", side_effect=AssertionError), self.assertRaises(unittest.SkipTest):
            SansEntrees.setUpClass()

    def test_agregats_ne_demandent_aucun_executable(self):
        for nom, f in (("P25-1-D", r.p25_dynabook._passif()),
                       ("P25-1-M", r.p25_msi.releves()["P25-1-M"])):
            self.assertIsNone(r.examiner(nom, f, None)["commun"])


class Raccord(unittest.TestCase):
    pages = sonde = None

    @classmethod
    def setUpClass(cls):
        if cls.pages is None or cls.sonde is None:
            raise unittest.SkipTest("Fournir --pages et --sonde pour le contrôle P25 intégré")
        cls.rapport = r.produire(cls.pages, cls.sonde)
        cls.mesures = temoin.verifier(cls.pages, cls.rapport)

    def test_premiere_borne(self):
        for nom, motif in (("P25-1-D", "identifiants"), ("P25-1-M", "identifiants"),
                           ("P25-2-D", "tronque"), ("P25-2B-D", "autres"), ("P25-2-M", "autres")):
            c = self.rapport[nom]["controle"]
            self.assertEqual(c["premier"], motif)
            self.assertIs(c["commun"], None if motif == "identifiants" else True)
            self.assertIs(c["transfert"], False)
        with patch.object(r, "appeler", side_effect=AssertionError):
            for nom in ("P25-1-D", "P25-1-M"):
                r.examiner(nom, self.rapport[nom]["faits"], self.sonde)

    def test_invariance_ordre_et_tous_les_comptes(self):
        for nom, entree in self.rapport.items():
            f = deepcopy(entree["faits"])
            for liste in ("ouvertures", "liaisons", "images"):
                if liste in f:
                    f[liste].reverse()
            self.assertEqual(r.examiner(nom, f, self.sonde), entree["controle"])
        for nom in ("P25-2B-D", "P25-2-M", "P25-2-D"):
            for protocole, attribut in (("ROOT", 8), ("PCI", 8), ("PCI", 16)):
                f = deepcopy(self.rapport[nom]["faits"])
                ligne, = [l for l in f["ouvertures"] if l[5] == protocole and l[3] == attribut]
                ligne[4] += 1
                c = r.examiner(nom, f, self.sonde)
                self.assertIs(c["commun"], False)
                self.assertEqual(c["premier"], "tronque" if f["tronque"] else "graphe")

    def test_lien_entre_enfant_et_gestionnaire(self):
        for nom in ("P25-2B-D", "P25-2-M"):
            f = deepcopy(self.rapport[nom]["faits"])
            ligne, = [l for l in f["ouvertures"] if l[5] == "PCI" and l[3] == 8]
            ligne[1] = self.rapport[nom]["controle"]["bus"][0]
            self.assertIs(r.examiner(nom, f, self.sonde)["commun"], False)

    def test_ambiguite_non_reduite_et_image_etrangere(self):
        for nom in ("P25-2B-D", "P25-2-M"):
            c = self.rapport[nom]["controle"]
            for champ in ("ouvertures", "liaisons", "images"):
                f = deepcopy(self.rapport[nom]["faits"])
                if champ == "ouvertures":
                    x, = [l for l in f[champ] if l[5] == "PCI" and l[3] == 8]
                else:
                    x, = [l for l in f[champ] if l[0] == c["pilote"][0]]
                f[champ].append(x)
                self.assertIsNone(r.examiner(nom, f, self.sonde)["commun"])
            f = deepcopy(self.rapport[nom]["faits"])
            lien, = [l for l in f["liaisons"] if l[0] == c["pilote"][0]]
            lien[2] = c["bus"][1]
            self.assertIs(r.examiner(nom, f, self.sonde)["commun"], False)
            lien[1] = c["bus"][0]
            self.assertEqual(r.examiner(nom, f, self.sonde)["premier"], "liaisons")

    def test_impossible_de_completer_un_stop(self):
        f = r.p25_dynabook.releves(self.pages)
        f["P25-2-D"]["ouvertures"].extend(f["P25-2B-D"]["ouvertures"][-2:])
        with patch.object(r.p25_dynabook, "releves", return_value=f), \
                patch.object(r, "appeler", side_effect=AssertionError), self.assertRaises(ValueError):
            r.produire(self.pages, self.sonde)

    def test_acteurs_dans_un_autre_espace(self):
        f = self.rapport["P25-2-D"]["faits"]
        with self.assertRaises(ValueError):
            r.examiner("P25-2B-D", f, self.sonde)
        with patch.object(r, "appeler", wraps=r.appeler) as appel:
            r.examiner("P25-2-D", f, self.sonde)
        brut = appel.call_args.args[1]
        l = brut.splitlines(keepends=True)
        for i in range(1, len(l)):
            autre = l.copy()
            autre[i] = autre[i].replace(f["sha256"].encode(), r.SOURCES["P25-2B-D"].encode())
            with self.assertRaises(subprocess.CalledProcessError):
                r.appeler(self.sonde, b"".join(autre))

    def test_bornes_et_rejet_des_suffixes(self):
        f = self.rapport["P25-2-M"]["faits"]
        with patch.object(r, "appeler", wraps=r.appeler) as appel:
            r.examiner("P25-2-M", f, self.sonde)
        brut = appel.call_args.args[1]
        lignes = brut.splitlines(keepends=True)
        self.assertEqual(len(lignes), 6)
        for flux in (brut[:-1], brut + lignes[-1], brut * 10, b"", brut.replace(b" 8 1\n", b" 8 4294967296\n")):
            self.assertNotEqual(brut, flux)
            with self.assertRaises(subprocess.CalledProcessError):
                r.appeler(self.sonde, flux)
        for invalide in (True, 1.0, None, 0, -1, 2**64):
            with self.assertRaises(ValueError):
                r.numero(invalide)

    def test_deux_declarations_distinctes_sur_la_sonde(self):
        f = self.rapport["P25-2-M"]["faits"]
        with patch.object(r, "appeler", wraps=r.appeler) as appel:
            r.examiner("P25-2-M", f, self.sonde)
        lignes = appel.call_args.args[1].splitlines(keepends=True)
        permute = lignes[:1] + lignes[1:4][::-1] + lignes[4:][::-1]
        self.assertIs(r.appeler(self.sonde, b"".join(permute)), True)
        self.assertIs(r.appeler(self.sonde, b"".join(lignes[:5] + lignes[4:5])), False)
        incomplet = b"".join(lignes[:-1]).replace(b" 3 2\n", b" 3 1\n", 1)
        self.assertIs(r.appeler(self.sonde, incomplet), False)

    def test_synthese_par_usage(self):
        s = r.bilan(self.rapport, self.mesures)
        self.assertEqual([x["total_pci"] for x in (s["P25-1-D"], s["P25-1-M"])], [43, 15])
        self.assertEqual([s[n]["agregats"]["autres"] for n in ("P25-1-D", "P25-1-M")], [41, 13])
        self.assertIsNone(s["P25-2-D"]["total_pci"])
        d, m = s["P25-2B-D"], s["P25-2-M"]
        self.assertEqual((len(d["relations"]), len(m["relations"])), (3, 3))
        self.assertEqual((d["parents_multiples"], d["images_partagees"]), (14, 4))
        self.assertEqual(d["get_pilote_visibles"],
                         [dict(hote=61, controleur=61, protocole="G18", compte=6)])
        self.assertEqual(d["get_pilote_hors_zone"],
                         [dict(lignes=1, comptes=1, cible=None, protocole=None)])
        self.assertGreater(d["arcs_depuis_enfant"], 0)
        self.assertEqual(m["tests_path_stockage"], dict(lignes=13, comptes=29, boot=3))
        usages = {u["agent"]: u for u in m["usages_pci"]}
        self.assertEqual(usages[234]["declarations"], [[234, 234, 227, True]])
        self.assertFalse(usages[335]["declarations"])
        self.assertTrue(usages[335]["image_meme_numero"])
        self.assertEqual(usages[335]["compte"], 12)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--pages", type=Path, required=True)
    p.add_argument("--sonde", type=Path, required=True)
    args, reste = p.parse_known_args()
    Raccord.pages = args.pages
    Raccord.sonde = args.sonde.resolve(strict=True)
    unittest.main(argv=[__file__, *reste])
