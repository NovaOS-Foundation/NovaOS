# SPDX-License-Identifier: MIT
import hashlib
from pathlib import Path
import tempfile
import unittest

from laboratoire import code_verifie, digest, relire


class Banc(unittest.TestCase):
    def test_indirection_limitee_au_code_epingle(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d).resolve()
            copie = root/"version"
            copie.mkdir()
            lien = root/"partage"
            lien.symlink_to(copie, target_is_directory=True)
            p = lien/"code"
            p.write_bytes(b"fictif")
            sha = hashlib.sha256(b"fictif").hexdigest()
            self.assertEqual(code_verifie(p, sha), copie/"code")
            with self.assertRaises(ValueError):
                digest(p)  # une image par le même lien reste interdite
            p.write_bytes(b"different")
            with self.assertRaises(ValueError):
                code_verifie(p, sha)

    def test_refus_attendu_complet(self):
        s = ("NOVAOS P25-1 PASSIF / ARRET DEMANDE APRES 90 S\n"
             "A8 FERME / AUCUNE ADMISSION\nSTOP LPC INCONNU 29188086\nFIN P25-1 / PHOTO\n")
        self.assertEqual(len(relire(s, False)), 4)
        for t in (s+s, s.split("FIN")[0], s.replace("2918", "0000"), s+"STOP ECRAN"):
            with self.assertRaises(ValueError):
                relire(t, False)


if __name__ == "__main__":
    unittest.main(verbosity=2)
