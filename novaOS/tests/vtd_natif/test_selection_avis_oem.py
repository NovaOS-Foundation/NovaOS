# SPDX-License-Identifier: MIT
import unittest

from oem_avis_q35 import selection


class SelectionAvisOem(unittest.TestCase):
    def test_defaut_historique(self):
        profils = ("avis", "257", "513", "mort-avis", "ferme-avis", "wait-avis")
        self.assertEqual(selection([]), [f"{p}-{f}" for p in profils for f in ("tgp", "alx")])

    def test_selection_explicite(self):
        profils = ("trames", "capacite", "longueur", "mort-trames")
        cas = [f"{p}-{f}" for p in profils for f in ("tgp", "alx")]
        self.assertEqual(selection(cas), cas)
        for demande in (["trames-inconnu"], ["trames-tgp", "trames-tgp"]):
            with self.assertRaises(ValueError):
                selection(demande)


if __name__ == "__main__":
    unittest.main()
