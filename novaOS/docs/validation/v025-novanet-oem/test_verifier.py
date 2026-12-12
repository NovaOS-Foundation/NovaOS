# SPDX-License-Identifier: MIT
"""Régression de la distinction chargeur source / copie par démarrage."""
import hashlib
import unittest

from verifier import chargeur


class Enrolement(unittest.TestCase):
    def test_empreinte_et_bords(self):
        debut = b"demo++CONFIG_B2SUM_SIGNATURE++"
        modele = debut + b"0"*128 + b"fin"
        conf = b"profil de test"
        effectif = debut + hashlib.blake2b(conf).hexdigest().encode("ascii") + b"fin"
        attendu = hashlib.sha256(effectif).hexdigest()
        chargeur(modele, conf, attendu)
        for origine, param, sha in (
            (modele, conf, hashlib.sha256(modele).hexdigest()),
            (modele, conf + b"!", attendu),
            (b"x" + modele[1:], conf, attendu),
            (modele[:-1], conf, attendu),
            (effectif, conf, attendu),
            (modele + modele, conf, attendu),
        ):
            with self.subTest(origine=origine, param=param, sha=sha), self.assertRaises(ValueError):
                chargeur(origine, param, sha)


if __name__ == "__main__":
    unittest.main()
