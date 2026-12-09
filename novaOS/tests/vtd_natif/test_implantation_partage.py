# SPDX-License-Identifier: MIT
"""Relire les deux implantations sans lancer de VM ni ouvrir de magasin."""
from pathlib import Path
import sys
import unittest

from observer_retrait import verifier_implantation


class Partage(unittest.TestCase):
    def test_deux_profils_stricts(self):
        for racine, nom, autre in ((avant, "retrait-oem", "partage-vtd"),
                                   (apres, "partage-vtd", "retrait-oem")):
            noyau = (racine / "products/q35").read_bytes()
            pilote, = racine.glob("cargo/x86_64-unknown-none/release/build/novaos-*/out/82574-natif.elf")
            image = pilote.read_bytes()
            verifier_implantation(nom, image, noyau)
            for profil, donnees, elf in ((autre, image, noyau), (nom, image, b""),
                                          (nom, image, noyau + image),
                                          (nom, image[:-1], image[:-1])):
                with self.assertRaises(ValueError):
                    verifier_implantation(profil, donnees, elf)


if __name__ == "__main__":
    avant, apres = map(Path, sys.argv[1:])
    unittest.main(argv=[__file__], verbosity=2)
