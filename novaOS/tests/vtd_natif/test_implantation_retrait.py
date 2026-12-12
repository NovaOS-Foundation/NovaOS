# SPDX-License-Identifier: MIT
"""Vérifier deux éditions identifiées avant toute campagne Q35."""
from pathlib import Path
import sys
import unittest

from observer_retrait import verifier_implantation


class Implantation(unittest.TestCase):
    def controler(self, profil, autre, elf, fichier=None):
        noyau = elf.read_bytes()
        if fichier is None:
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
        if profil == "irq82574-observation":
            import observer_retrait as obs
            recu = dict(revision=obs.REV_OBSERVEE, recu=obs.RECU_OBSERVE,
                        elf=obs.NOYAU_OBSERVE, pilote=obs.PROFILS[obs.OBSERVE])
            obs.verifier_entrees_observees(recu)
            for cle in recu:
                with self.assertRaises(ValueError):
                    obs.verifier_entrees_observees({**recu, cle: "0" * len(recu[cle])})
            with self.assertRaises(ValueError):
                verifier_implantation(profil, image, noyau + b"x")

    def test_historique(self):
        if irq:
            self.controler(depart, arrivee, ancien, precedent)
        else:
            self.controler("historique", "retrait-oem", ancien)

    def test_retrait(self):
        if irq:
            self.controler(arrivee, depart, nouveau, candidat)
        else:
            self.controler("retrait-oem", "historique", nouveau)


if __name__ == "__main__":
    vitesses = sys.argv[1:2] == ["--vitesses"]
    renegociation = sys.argv[1:2] == ["--renegociation"]
    observation = sys.argv[1:2] == ["--observation"]
    irq = observation or renegociation or vitesses or sys.argv[1:2] == ["--irq"]
    if irq:
        depart, arrivee = (("irq82574-prise", "irq82574-vitesses") if vitesses
                           else ("irq82574", "irq82574-prise"))
        if renegociation:
            depart, arrivee = "irq82574-vitesses", "irq82574-renegociation"
        if observation:
            depart, arrivee = "irq82574-renegociation", "irq82574-observation"
        ancien, precedent, nouveau, candidat = map(Path, sys.argv[2:])
    else:
        ancien, nouveau = map(Path, sys.argv[1:])
    unittest.main(argv=[__file__], verbosity=2)
