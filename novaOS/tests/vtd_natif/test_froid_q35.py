# SPDX-License-Identifier: MIT
"""Sélections hermétiques des deux profils fermés, sans aucun lancement."""
import unittest

import amont_q35 as ancien
import froid_q35 as banc


class TestFroid(unittest.TestCase):
    def refus(self, fonction, *args, **kw):
        with self.assertRaises(ValueError):
            fonction(*args, **kw)

    def test_selection(self):
        for nom in ("froid-ok-alx", "froid-ok-tgp"):
            self.assertEqual(banc.selection([nom], 4096), [nom])
            self.refus(ancien.repere, nom, {})
            self.refus(banc.selection, [nom, nom], 384)
        for cas, mio in (([], 384), (["amont-ok-alx"], 384), (["froid-sans-tgp"], 4096),
                         (["froid-ok-alx"], 1024)):
            self.refus(banc.selection, cas, mio)
        self.refus(ancien.repere, "amont-ok-tgp", {}, froid=True)
        for profil in ("dxe", "ouvertures", "agents"):
            self.refus(ancien.preparer, None, 384, froid=True, **{profil: True})

    def test_transport(self):
        faits = {}
        for cas in banc.froid.CAS:
            g, ligne, entree = ancien.repere(cas, faits, froid=True)
            self.assertEqual(entree, ligne)
            self.assertEqual(len(entree), 32)
            self.assertEqual(int.from_bytes(entree[16:24], "little"), g)
            self.assertEqual(entree[24:], bytes([2 if cas.endswith("alx") else 1]) + bytes(7))
            self.refus(ancien.repere, cas, faits, froid=True)
        self.assertEqual(len(faits), len(banc.froid.CAS))

    def test_produits(self):
        a = b"\x7fELF-test"
        pe = b"NVS amont lecture=1 ENFANT efi "
        n = (b"AMONT bsp NVS bsp NVS limine ENFANT avant ENFANT fin ENFANT gestion "
             b"FROID origine FROID domaine FROID suivi FROID bilan FROID decision FERME tiers " + a)
        banc.produits(n, pe, a)
        for autre in (n + a, n + b"OEM reserve ", n + b"FERME depot ", n + b"AMONT attache ",
                      n + b"OEM armement", n.replace(b"FROID decision ", b"")):
            self.refus(banc.produits, autre, pe, a)


if __name__ == "__main__":
    unittest.main()
