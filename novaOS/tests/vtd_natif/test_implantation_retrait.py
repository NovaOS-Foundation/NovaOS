# SPDX-License-Identifier: MIT
"""Revoir les deux implantations réelles avant de lancer une campagne Q35."""
from pathlib import Path
import sys
import unittest

from observer_retrait import verifier_implantation


class Implantation(unittest.TestCase):
    def controler(self, profil, autre, elf):
        noyau = elf.read_bytes()
        fichier, = (elf.parent / "build").glob("novaos-*/out/82574-natif.elf")
        image = fichier.read_bytes()
        verifier_implantation(profil, image, noyau)
        for nom, donnees, contenant in (
            (autre, image, noyau), ("inconnu", image, noyau),
            (profil, image, b""), (profil, image, noyau + image),
            (profil, image[:-1], image[:-1]),
        ):
            with self.assertRaises(ValueError):
                verifier_implantation(nom, donnees, contenant)

    def test_historique(self):
        self.controler("historique", "retrait-oem", ancien)

    def test_retrait(self):
        self.controler("retrait-oem", "historique", nouveau)


if __name__ == "__main__":
    ancien, nouveau = map(Path, sys.argv[1:])
    unittest.main(argv=[__file__], verbosity=2)
