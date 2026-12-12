# SPDX-License-Identifier: MIT
"""Contre-épreuves du rapprochement des journaux, sans modifier l'archive."""
import copy
from pathlib import Path
import sys
import unittest

import verifier as v


ARCHIVE = None


class Baux(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if ARCHIVE is None:
            raise unittest.SkipTest("Fournir le chemin de la campagne privée")
        racine = ARCHIVE / "autonome-1"
        cls.cas = {x: {"bilan": v.lire(racine / x / "controle.json")["ovmf"]["resultat"]}
                   for x in v.RX}
        v.rapprochement(cls.cas)

    def test_identites_de_session(self):
        for f in v.FAMILLES:
            for k in ("incarnation", "epoque", "client", "pid", "canal"):
                with self.subTest(f=f, k=k):
                    c = copy.deepcopy(self.cas)
                    a, b = c["rx-coupe-tx-" + f]["bilan"]["baux"]
                    b[k] = a[k]
                    with self.assertRaises(ValueError):
                        v.rapprochement(c)

    def test_livraison_incomplete(self):
        for f in v.FAMILLES:
            c = copy.deepcopy(self.cas)
            a, _ = c["rx-coupe-rx-" + f]["bilan"]["baux"]
            a["service"]["rx"] += 1
            with self.assertRaises(ValueError):
                v.rapprochement(c)

    def test_restitution_indue(self):
        for f in v.FAMILLES:
            c = copy.deepcopy(self.cas)
            d, = c["rx-due-" + f]["bilan"]["baux"]
            d["rendu"] = True
            with self.assertRaises(ValueError):
                v.rapprochement(c)

    def test_ancien_tour_ou_tx_intercale(self):
        for f in v.FAMILLES:
            for k in ("indices", "spontanees"):
                with self.subTest(f=f, k=k):
                    c = copy.deepcopy(self.cas)
                    long, = c["rx-long-" + f]["bilan"]["baux"]
                    long[k][2][1] += -256 if k == "indices" else 1
                    with self.assertRaises(ValueError):
                        v.rapprochement(c)


if __name__ == "__main__":
    ARCHIVE = Path(sys.argv.pop(1))
    unittest.main()
