# SPDX-License-Identifier: MIT
"""Contre-épreuves sans matériel. --pages indique la transcription privée P25-2B-D."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import sys
import unittest
from unittest.mock import patch

import p25_dynabook as d


class Public(unittest.TestCase):
    def test_comptes_sans_identite(self):
        r = d._passif()
        self.assertEqual((r["pci_ouvertures"], r["gestions"], r["enfants_pci"]), (43, 1, 1))
        self.assertEqual((r["racine_lignes"], r["racine_ouvertures"]), (1, 1))
        self.assertTrue(all(r[k] is None for k in ("nic", "boot", "handles", "lignes_globales")))
        self.assertFalse(any(r[k] for k in ("ouvertures", "liaisons", "images", "comptes")))

    def test_stop_et_prefixe_seuls(self):
        r = d._tronque()
        self.assertTrue(r["tronque"])
        self.assertEqual((r["nic"], r["boot"], r["handles"], r["lignes_globales"]),
                         (82, 72, 578, 1282))
        self.assertEqual((len(r["offres"]), len({h for h, _ in r["offres"]})), (80, 45))
        self.assertEqual((len(r["ouvertures"]), sum(x[4] for x in r["ouvertures"])), (49, 98))
        self.assertEqual(r["ouvertures"][-1], [34, 141, 34, 4, 1, "PATH"])
        self.assertEqual(r["origines"][-1], [10, 15, 1])
        self.assertEqual(r["liaisons"], [[117, 117, 117, True], [172, 172, 175, True]])
        self.assertEqual((r["racine"], r["autres_enfants"], r["stockage"]), (406, 20, 7))
        self.assertEqual(r["parents_multiples"]["16"], [17, 30])
        self.assertEqual(len(r["parents_multiples"]), 6)
        self.assertIsNone(r["pci_ouvertures"])
        self.assertFalse(r["comptes"])
        self.assertFalse(any(a == 117 and t == 2 for _, a, _, t, _, _ in r["ouvertures"]))

    def test_rejet_melange_et_suppression_du_stop(self):
        donnees = d.piece("P25-2-D")
        with patch.object(d, "piece", return_value=donnees.replace("STOP TRONQUE", "")):
            with self.assertRaises(ValueError):
                d._tronque()
        for code in ("P25-1-D", "P25-2-D"):
            with patch.object(Path, "read_bytes", return_value=d.piece(code[:-1]+"M").encode("ascii")):
                with self.assertRaises(ValueError):
                    d.piece(code)


class Prive(unittest.TestCase):
    pages = None

    @classmethod
    def setUpClass(cls):
        if cls.pages is None:
            raise unittest.SkipTest("transcription privée non fournie")
        cls.releves = d.releves(cls.pages)
        cls.r = cls.releves["P25-2B-D"]

    def test_sources_independantes(self):
        self.assertEqual(self.releves["P25-2-D"], d._tronque())
        self.assertEqual(self.releves["P25-1-D"], d._passif())
        self.assertEqual(len({r["sha256"] for r in self.releves.values()}), 3)
        self.assertEqual(json.loads(json.dumps(self.releves)), self.releves)
        self.assertEqual(self.r["sha256"], sha256(self.pages.read_bytes()).hexdigest())
        self.assertFalse(self.r["tronque"])
        self.assertTrue(all(r["nvme"] is None for r in self.releves.values()))

    def test_origines_et_multiplicites(self):
        r = self.r
        lignes = d._lecteur("v025-p25-2b")["verifier"](self.pages.read_text("ascii"))[0]

        def jetons(k):
            self.assertEqual(len(set(map(tuple, r[k]))), len(r[k]))
            for p, l, c in r[k]:
                yield lignes[(p-1)*19 + l-1][c-1:].split()[0]

        ouverture = []
        for (h, a, t, attr, n, protocole), (mh, mt) in zip(r["ouvertures"], r["marques"]):
            t = "-" if t is None else t
            ouverture.append(f"{h}{mh}>A{a}>{t}{mt}/{attr:02X}/{n}/{protocole}")
        self.assertEqual(len(ouverture), 179)
        self.assertEqual(ouverture, list(jetons("origines")))
        liaisons = [f"B{b}=D{x}=I{i}.{v:08X}.R{int(dans)}"
                    for (b, x, i, dans), v in zip(r["liaisons"], r["versions"])]
        self.assertEqual(len(liaisons), 25)
        self.assertEqual(liaisons, list(jetons("origines_liaisons")))
        comptes = [f"A{a}/{z}{t:02X}/{l}/{n}/{s}/{b}" for a, z, t, l, n, s, b in r["comptes"]]
        self.assertEqual(comptes, list(jetons("origines_comptes")))
        self.assertEqual(sum(x[4] for x in r["ouvertures"]), 643)
        pci = [x for x in r["ouvertures"] if x[5] == "PCI"]
        self.assertEqual((len(pci), sum(x[4] for x in pci)), (5, 43))
        self.assertIn([82, 578, None, 1, 39, "PCI"], pci)

    def test_groupes_ne_creent_pas_d_ouvertures(self):
        r = self.r
        totaux = [sum(x[3] for x in r["comptes"] if x[1] == zone) for zone in ("Z", "X")]
        self.assertEqual(totaux, [203, 950])
        self.assertEqual(sum(totaux) + r["lignes_hors_comptes"], 1282)
        self.assertEqual([x for x in r["comptes"] if x[0] == 117 and x[2] == 2],
                         [[117, "X", 2, 1, 1, 0, 0], [117, "Z", 2, 1, 6, 0, 0]])
        self.assertEqual([x for x in r["ouvertures"] if x[1] == 117 and x[3] == 2],
                         [[61, 117, 61, 2, 6, "G18"]])
        self.assertEqual(r["stockage"], 7)
        tests = [n for (h, a, _, t, n, p), (m, _) in zip(r["ouvertures"], r["marques"])
                 if "S" in m and a == 139 and t == 4 and p == "PATH"]
        self.assertEqual((len(tests), sum(tests)), (10, 25))

    def test_enfant_pci_non_terminal_du_graphe(self):
        r = self.r
        self.assertIn([82, 117, 61, 8, 1, "PCI"], r["ouvertures"])
        self.assertTrue(any(x[0] == 61 and x[3] == 8 for x in r["ouvertures"]))
        self.assertEqual((len(r["parents_multiples"]), len(r["images_partagees"])), (14, 4))
        self.assertEqual(r["images_partagees"]["162"], [137, 162])
        self.assertEqual(r["protocoles"]["G6"], "A19832B9-AC25-11D3-9A2D-0090273FC14D")
        self.assertEqual([(h, a) for h, a, _, t, _, p in r["ouvertures"] if p == "G6" and t == 0x30],
                         [(19, 137), (36, 162)])
        self.assertEqual(len(r["images"]), 22)
        self.assertFalse(any(b == 578 for b, *_ in r["liaisons"]))

    def test_refus_texte_ou_projection_alteres(self):
        brut = self.pages.read_bytes()
        mutation = re.sub(rb"/01/[0-9]+/PCI", b"/01/1/PCI", brut, count=1)
        self.assertNotEqual(brut, mutation)
        for faux in (mutation, brut[:-1], brut*2):
            with patch.object(Path, "open", return_value=BytesIO(faux)):
                with self.assertRaisesRegex(ValueError, "Pages privées"):
                    d._compact(self.pages)
        recoupe = d.piece("P25-2B-D")
        recoupe["pci"] -= 1
        with patch.object(d, "piece", return_value=recoupe):
            with self.assertRaisesRegex(ValueError, "observations.json"):
                d._compact(self.pages)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--pages", type=Path)
    args, autres = cli.parse_known_args()
    Prive.pages = args.pages
    unittest.main(argv=[sys.argv[0], *autres])
