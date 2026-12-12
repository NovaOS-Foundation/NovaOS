# SPDX-License-Identifier: MIT
"""Contre-épreuves locales des bilans, sans mutation des preuves."""
import copy
from pathlib import Path
import sys
import unittest

import verifier as v


class Baux(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        racine = ARCHIVE / "observe-1"
        cls.cas = {x: {"bilan": v.lire(racine / x / "controle.json")["ovmf"]["resultat"]}
                   for x in v.OBS}
        v.rapprocher(cls.cas)

    def ecarter(self, nom, modifier):
        for f in v.FAMILLES:
            with self.subTest(nom=nom, famille=f):
                c = copy.deepcopy(self.cas)
                b, = c[nom + "-" + f]["bilan"]["baux"]
                modifier(b)
                with self.assertRaises(ValueError):
                    v.rapprocher(c)

    def test_dd_distinct_du_jalon_actif(self):
        d = ARCHIVE / "temoin82574"
        cycles = v.lire(d / "msi.json")["scenarios"]["multi-msix"]["cycles"]
        serie = (d / "preuves/multi-msix/serie.log").read_text()
        for c in cycles:
            bornes = {b["borne"]: b["irq_depuis_admission"] for b in c["bornes"]}
            self.assertEqual((bornes["actif"], bornes["livraison"], v.irq_au_dd(c, serie)), (2, 2, 4))
            with self.assertRaises(ValueError):
                v.irq_au_dd(dict(c, dd=bornes["actif"]), serie)
            with self.assertRaises(ValueError):
                v.irq_au_dd(c, serie.replace("IRQ=4 ICR=", "IRQ=2 ICR="))

    def test_origine(self):
        for cle in ("incarnation", "epoque", "prises"):
            self.ecarter("obs-rx", lambda b: b.update({cle: 2}))
        self.ecarter("obs-rx", lambda b: b.update(client=b["pid"]))

    def test_vitesse_du_bail_et_du_service(self):
        for nom, fausse in (("obs-due", 1000), ("obs-rx", 100)):
            for cle in ("commun", "observe", "proposition", "mbits"):
                self.ecarter(nom, lambda b: b.update({cle: fausse}))
            self.ecarter(nom, lambda b: b["service"].update(bps=fausse * 1_000_000))

    def test_rx_livre_sans_tx(self):
        self.ecarter("obs-rx", lambda b: b.update(comptes=[1]*6))
        self.ecarter("obs-rx", lambda b: b.update(spontanees=[]))
        self.ecarter("obs-rx", lambda b: b["service"].update(rx=0))
        self.ecarter("obs-rx", lambda b: b["service"].update(octets=[0, 1513]))
        self.ecarter("obs-rx", lambda b: b["service"]["fragments"].__setitem__(2, 15))

    def test_retour_de_case(self):
        self.ecarter("obs-long", lambda b: b["indices"][-1].__setitem__(1, 257))
        self.ecarter("obs-long", lambda b: b["indices"][-2].__setitem__(2, 255))

    def test_fin_inconnue(self):
        for nom in ("obs-due", "obs-absent", "obs-etranger", "obs-discordant", "obs-curseur"):
            self.ecarter(nom, lambda b: b.update(rendu=True, retenues=0, invalidations=5))
        self.ecarter("obs-due", lambda b: b.update(comptes=[0]*6))
        self.ecarter("obs-court", lambda b: b.update(invalidations=2))


if __name__ == "__main__":
    ARCHIVE = Path(sys.argv.pop(1))
    unittest.main()
