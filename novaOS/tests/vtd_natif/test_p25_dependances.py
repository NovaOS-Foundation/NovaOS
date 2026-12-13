# SPDX-License-Identifier: MIT
"""Contre-épreuves P25 sur copies privées, sans aucune entrée de remise."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

import p25_dependances as d


class Agregats(unittest.TestCase):
    def test_sans_identifiants_pas_de_sonde(self):
        for nom, faits in (("P25-1-D", d.remise.p25_dynabook._passif()),
                           ("P25-1-M", d.remise.p25_msi.releves()["P25-1-M"])):
            controle = d.remise.examiner(nom, faits, None)
            self.assertIsNone(d.projection(nom, faits, controle))
            with self.assertRaises(ValueError):
                d.projection(nom, dict(faits, nic=1), controle)


class Dependances(unittest.TestCase):
    pages = sonde = relations = None

    @classmethod
    def setUpClass(cls):
        if None in (cls.pages, cls.sonde, cls.relations):
            raise unittest.SkipTest("Fournir --pages --sonde --relations pour la réception P25")
        cls.rapport = d.produire(cls.pages, cls.sonde, cls.relations)
        cls.bilan = d.bilan(cls.rapport)
        cls.compact = cls.rapport["P25-2B-D"]["projection"]

    def test_historique_et_portee_des_faits(self):
        f = d.temoin.DOC / "v025-rapprochement-p25/resultats.json"
        avant = json.loads(f.read_text(encoding="utf-8"))
        self.assertEqual(self.bilan.keys(), avant.keys())
        for nom, s in self.bilan.items():
            self.assertEqual({k: s[k] for k in avant[nom]}, avant[nom])
            self.assertIsNone(s["couverture_independante"])
            self.assertIsNone(s["fin_usage"])
            self.assertIs(s["detachement"], False)
            if nom.startswith("P25-1-"):
                self.assertIsNone(s["dependances"])
                self.assertIsNone(s["hors_trio"])
            else:
                self.assertIs(s["dependances"]["incomplet"], True)
                self.assertEqual(s["hors_trio"], s["detail"]["enregistrements"] - 3)

    def test_anciens_verdicts_ne_pilotent_pas_les_entrees(self):
        ancien = {}
        attendus = []
        for nom, r in self.rapport.items():
            inverse = dict(r["controle"])
            if inverse["commun"] is not None:
                inverse["commun"] = not inverse["commun"]
            p = d.projection(nom, r["faits"], inverse)
            self.assertEqual(p, r["projection"])
            if p is not None:
                attendus.append(d.donnees(r["projection"]))
            ancien[nom] = dict(faits=r["faits"], controle=inverse)
        # Rejeter le rapport altéré au recoupement final, après avoir
        # transmis les mêmes trois inventaires à la sonde des dépendances.
        with patch.object(d.remise, "produire", return_value=ancien), patch.object(
                d, "appeler", wraps=d.appeler) as appels, self.assertRaises(ValueError):
            d.produire(self.pages, self.sonde, self.relations)
        self.assertEqual([a.args[1] for a in appels.call_args_list], attendus)

    def test_provenance_numerique_de_tous_les_usages(self):
        for nom, r in self.rapport.items():
            p, f = r["projection"], r["faits"]
            if p is None:
                continue
            self.assertEqual(p["source"], d.remise.SOURCES[nom])
            self.assertEqual(len(p["protocoles"]), len(set(p["protocoles"].values())))
            self.assertEqual(set(p["protocoles"]), {u[-1] for u in f["ouvertures"]})
            noms = {v: k for k, v in p["protocoles"].items()}
            self.assertEqual([noms[i] for i in (1, 2, 3)], ["ROOT", "PCI", "PATH"])
            self.assertEqual([[h, a, c or None, t, n, noms[g]] for h, a, c, g, t, n in p["usages"]],
                             f["ouvertures"])
            self.assertEqual(p["liaisons"], [[b, i] for b, _, i, _ in f["liaisons"]])
            self.assertEqual(p["groupes"], [[a, int(z == "X"), t, n, s]
                                             for a, z, t, n, s, _, _ in f.get("comptes", [])])

    def test_stop_ne_recoit_pas_les_marques_du_complement(self):
        p = self.rapport["P25-2-D"]["projection"]
        self.assertEqual((p["tronque"], p["stockage"], p["boot"], p["groupes"]), (1, [], [72], []))
        self.assertEqual(len(p["usages"]), 49)
        self.assertFalse(any(h == 61 for h, *_ in p["usages"]))
        self.assertNotEqual(p["source"], self.compact["source"])
        self.assertEqual((len(self.compact["stockage"]), len(self.compact["boot"])), (10, 4))
        self.assertTrue({72, 406} <= set(self.compact["boot"]) <= set(self.compact["stockage"]))
        with self.assertRaises(ValueError):
            r = self.rapport["P25-2-D"]
            d.projection("P25-2B-D", r["faits"], r["controle"])

    def test_get_localise_et_agregat_exterieur_separes(self):
        p = self.compact
        lignes = [u for u in p["usages"] if u[1] == 117 and u[4] == 2]
        self.assertEqual(lignes, [[61, 117, 61, p["protocoles"]["G18"], 2, 6]])
        self.assertEqual([g for g in p["groupes"] if g[0] == 117 and g[2] == 2],
                         [[117, 1, 2, 1, 1], [117, 0, 2, 1, 6]])
        self.assertEqual((len(p["usages"]), len(p["groupes"]), p["lignes_hors_comptes"]), (179, 94, 129))
        self.assertEqual(sum(r[3] for r in p["groupes"]), 1153)
        self.assertEqual(sum(r[4] for r in p["groupes"]), 263877)
        self.assertEqual(sum(h == 61 and t == 8 for h, _, _, _, t, _ in p["usages"]), 7)
        self.assertIs(self.bilan["P25-2B-D"]["dependances"]["sans_cible"], True)

    def test_msi_ouvertures_et_demarrage(self):
        p = self.rapport["P25-2-M"]["projection"]
        self.assertEqual((p["stockage"], p["boot"]), (list(range(7, 18)) + [23, 24], [23]))
        self.assertIn([32, 234, 32, 2, 2, 1], p["usages"])
        self.assertIn([32, 335, 0, 2, 1, 12], p["usages"])
        self.assertIn([234, 227], p["liaisons"])
        self.assertNotIn(335, [a for a, _ in p["liaisons"]])
        self.assertEqual([u for u in p["usages"] if u[0] == 23], [[23, 51, 23, 3, 4, 3]])
        self.assertIs(self.bilan["P25-2-M"]["dependances"]["sans_cible"], False)

    def test_permutation_sur_les_deux_sondes(self):
        for nom, r in self.rapport.items():
            if r["projection"] is None:
                continue
            f = deepcopy(r["faits"])
            for k in ("ouvertures", "origines", "marques", "numeros_ouvertures", "liaisons",
                      "origines_liaisons", "versions", "versions_liaisons", "numeros_liaisons",
                      "images", "numeros_images", "fichiers_fv", "comptes", "origines_comptes",
                      "dependances", "offres"):
                if k in f:
                    f[k].reverse()
            d.temoin.comparer(d.temoin.normaliser(r["faits"], nom), d.temoin.normaliser(f, nom), nom)
            controle = d.remise.examiner(nom, f, self.relations)
            p = d.projection(nom, f, controle)
            p["stockage"].reverse()
            p["boot"].reverse()
            self.assertEqual(controle, r["controle"])
            self.assertNotEqual(d.donnees(p), d.donnees(r["projection"]))
            self.assertEqual(d.appeler(self.sonde, d.donnees(p)), r["dependances"])

    def test_rejet_source_melangee_dans_chaque_section(self):
        p = self.compact
        lignes = d.donnees(p).splitlines(keepends=True)
        i = 0
        for section in ("roles", "usages", "liaisons", "stockage", "boot", "groupes"):
            autre = lignes.copy()
            autre[i] = d.remise.SOURCES["P25-2-M"].encode() + lignes[i][64:]
            with self.subTest(section=section), self.assertRaises(subprocess.CalledProcessError):
                d.appeler(self.sonde, b"".join(autre))
            i += 1 if section == "roles" else len(p[section])
        self.assertEqual(i, len(lignes))

    def test_protocole_ambigu(self):
        for valeur in ("3", True, 2, 0):
            p = deepcopy(self.compact)
            p["protocoles"]["PATH"] = valeur
            with self.assertRaisesRegex(ValueError, "Dictionnaire"):
                d.donnees(p)
        p = deepcopy(self.compact)
        p["usages"][0][3] = 1000
        with self.assertRaisesRegex(ValueError, "Protocole sans nom"):
            d.donnees(p)

    def test_refus_grammaire_et_bornes(self):
        b = d.donnees(self.compact)
        lignes = b.splitlines(keepends=True)
        for faux in (b"", b[:-1], b + lignes[-1], b[1:], b.upper(),
                     b[:65] + b"0" + b[65:], b[:65] + b"9"*21 + b[68:]):
            with self.assertRaises(subprocess.CalledProcessError):
                d.appeler(self.sonde, faux)
        for champ, indice, valeur in (("roles", 0, 0), ("usages", 5, 2**32),
                                      ("groupes", 1, 2), ("groupes", 3, 0), ("groupes", 4, 0)):
            p = deepcopy(self.compact)
            (p[champ] if champ == "roles" else p[champ][0])[indice] = valeur
            with self.assertRaises(subprocess.CalledProcessError):
                d.appeler(self.sonde, d.donnees(p))
        for valeur in (False, None, -1, 1.0, 2**64):
            p = deepcopy(self.compact)
            p["usages"][0][-1] = valeur
            with self.assertRaises(ValueError):
                d.donnees(p)

    def test_absence_de_ligne_ne_prouve_pas_la_fin(self):
        for nom, r in self.rapport.items():
            p = deepcopy(r["projection"])
            if p is None:
                continue
            p["usages"] = [u for u in p["usages"] if u[3] <= 2 and u[4] in (8, 16)]
            p.update(groupes=[], lignes_hors_comptes=0)
            reponse = d.appeler(self.sonde, d.donnees(p))
            self.assertTrue(reponse["incomplet"])
            self.assertNotEqual(reponse["motif"], "ok")

    def test_reponse_malformee(self):
        initial = self.rapport["P25-2-M"]["dependances"]
        texte = json.dumps(initial)
        for sortie in (texte[:-1], texte[:-1] + ',"forme":false}', texte * 2,
                       json.dumps(dict(initial, motif="ok")), json.dumps(dict(initial, incomplet=1))):
            proc = subprocess.CompletedProcess(args=[], returncode=0, stdout=sortie.encode(), stderr=b"")
            with patch.object(subprocess, "run", return_value=proc), self.assertRaises(ValueError):
                d.appeler(None, b"")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    for option in ("pages", "sonde", "relations"):
        p.add_argument("--" + option, type=Path, required=True)
    args, reste = p.parse_known_args()
    Dependances.pages = args.pages
    Dependances.sonde = args.sonde.resolve(strict=True)
    Dependances.relations = args.relations.resolve(strict=True)
    unittest.main(argv=[__file__, *reste])
