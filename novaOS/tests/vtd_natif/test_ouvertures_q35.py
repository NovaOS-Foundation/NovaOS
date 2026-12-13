# SPDX-License-Identifier: MIT
import unittest

import amont_q35
import ouvertures_q35 as dxe


class Profil(unittest.TestCase):
    def test_usage_distinct(self):
        _, ligne, entree = amont_q35.repere("amont-ok-alx", {})
        self.assertEqual(ligne[26:], bytes(6))
        a, b = amont_q35.demande_dxe(ligne, entree, ouvertures=True)
        self.assertEqual((a, b), (ligne[:26] + b"OUV001",) * 2)
        for x, y in ((a, b), amont_q35.demande_dxe(ligne, entree), (ligne, b), (ligne[:-1], entree[:-1]), (ligne, bytes(32))):
            with self.assertRaises(ValueError):
                amont_q35.demande_dxe(x, y, ouvertures=True)

    def test_produits(self):
        k = b"AMONT bsp NVS bsp NVS limine ENFANT avant ENFANT fin "
        p = b"ENFANT efi NVS amont lecture=1 "
        k4 = k + b"DXE bsp constat= exclusivite=inconnue droit=aucun"
        p4 = p + b" devfn= appareil= racine="
        k5 = k4 + b"OUV bsp motif= observateur="
        p5 = p4 + b" images= controleur= nombres="
        dxe.produits(k5, p5)
        for noyau, pe in ((k, p), (k4, p5), (k5, p4), (k5 + b"OEM armement", p5)):
            with self.assertRaises(ValueError):
                dxe.produits(noyau, pe)

    def test_choix_explicite(self):
        n = "amont-ok-tgp"
        self.assertEqual(dxe.selection([n], 4096), [n])
        for noms, taille in (([], 384), ([n, n], 384), ([n], 64),
                             (["amont-route-tgp"], 384), (["amont-concurrent-alx"], 4096), (["ferme-ok-alx"], 384)):
            with self.assertRaises(ValueError):
                dxe.selection(noms, taille)


if __name__ == "__main__":
    unittest.main()
