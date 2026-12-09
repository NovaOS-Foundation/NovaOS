# SPDX-License-Identifier: MIT
"""Relier les deux différences aux positions source du pilote fixe vérifié."""
from pathlib import Path
import struct
import sys
import unittest

from observer_retrait import verifier_implantation


def lire(racine, profil, autre):
    noyau = (racine / "products/q35").read_bytes()
    pilote, = racine.glob("cargo/x86_64-unknown-none/release/build/novaos-*/out/82574-natif.elf")
    image = pilote.read_bytes()
    verifier_implantation(profil, image, noyau)
    for nom, donnees, elf in ((autre, image, noyau), (profil, image, b""),
                              (profil, image, noyau + image), (profil, image[:-1], image[:-1])):
        with unittest.TestCase().assertRaises(ValueError):
            verifier_implantation(nom, donnees, elf)
    return image


def comparer(avant, apres):
    a = bytearray(lire(avant, "partage-vtd", "isolation"))
    b = lire(apres, "isolation", "partage-vtd")
    t = unittest.TestCase()
    # PT_LOAD en lecture seule, offset 0x9000, adresse virtuelle 0x1008000.
    t.assertEqual(a[0x9234:0x925c], b"/nova/novaOS/user/ethernet-pci/acteur.rs")
    for pos, ligne in [(0xa2a8, 96), (0xa2c0, 97)]:
        t.assertEqual(struct.unpack_from("<QQII", a, pos), (0x1008234, 40, ligne, 15))
        struct.pack_into("<I", a, pos+16, ligne+1)
    t.assertEqual(bytes(a), b)
    print("Deux positions source seules. Deux implantations exactes. Huit refus.")


if __name__ == "__main__":
    comparer(*map(Path, sys.argv[1:]))
