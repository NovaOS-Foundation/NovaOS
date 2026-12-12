# SPDX-License-Identifier: MIT
"""Contre-épreuves sur copies en mémoire des traces vérifiées."""
from pathlib import Path
import sys
import unittest

import verifier as v


class Relecture(unittest.TestCase):
    def test_continuite(self):
        for cpu in v.ISA:
            texte = (ARCHIVE / "continuite").read_text().split(f"{cpu} fabriquer E0451\n")[1]
            texte = texte.split("test result:", 1)[0]
            for f in v.FAMILLES:
                v.projection(texte, f)
                for depart, faux in (
                    ("Conforme efi=8", "Conforme efi=7"),
                    ("Prefixe efi=8", "Court efi=8"),
                    ("Carte efi=8", "Conforme efi=8"),
                    ("Historique efi=0", "Historique efi=8"),
                    ("Decision efi=8 reprise=true phase=11", "Decision efi=8 reprise=false phase=0"),
                    ("Rejeu efi=8 reprise=true phase=11 bornes=46",
                     "Rejeu efi=8 reprise=true phase=11 bornes=45"),
                ):
                    with self.subTest(cpu=cpu, famille=f, champ=depart):
                        x = f"Continuité {f} "
                        self.assertEqual(texte.count(x + depart), 1)
                        with self.assertRaises(ValueError):
                            v.projection(texte.replace(x + depart, x + faux), f)
                for marque in ("rendus=0", "depots=0", "titulaire=8", "voisin=intact", "vecteur=56"):
                    lignes = texte.splitlines()
                    i = next(i for i, l in enumerate(lignes) if f"Continuité {f} Conforme " in l)
                    lignes[i] = lignes[i].replace(marque, marque + "0")
                    with self.assertRaises(ValueError):
                        v.projection("\n".join(lignes), f)
                with self.assertRaises(ValueError):
                    v.projection(texte.replace(f"Seconde remise {f}", "autre essai"), f)

    def test_transfert(self):
        for cpu in v.ISA:
            texte = (ARCHIVE / f"parcours-{cpu}").read_text()
            for f in v.FAMILLES:
                v.duree(texte, f)
                ligne = next(l for l in texte.splitlines() if f"Remise-PI {f} Nominal" in l)
                with self.assertRaises(ValueError):
                    v.duree(texte.replace(ligne, ligne.replace("8000", "9000")), f)
                with self.assertRaises(ValueError):
                    v.duree(texte.replace(ligne, ""), f)

    def test_inventaire_efi(self):
        fige = v.paires(ARCHIVE / "efi-fige")
        lignes = (ARCHIVE / "efi-avant-c").read_text().splitlines()
        v.inventaire_efi(fige, lignes, lignes)
        for modifie in (lignes[:-1], lignes + lignes[:1], lignes[:-1] + lignes[:1],
                        lignes[:-1] + [lignes[-1].replace(": OK", ": FAILED")]):
            with self.assertRaises(ValueError):
                v.inventaire_efi(fige, modifie, modifie)
            with self.assertRaises(ValueError):
                v.inventaire_efi(fige, lignes, modifie)


if __name__ == "__main__":
    ARCHIVE = Path(sys.argv.pop(1))
    unittest.main()
