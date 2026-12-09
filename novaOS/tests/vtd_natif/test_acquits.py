# SPDX-License-Identifier: MIT
"""Contre-épreuves en mémoire sur une campagne privée déjà vérifiée."""
import copy
from pathlib import Path
import sys
import unittest

from relire_acquits import (MARQUE, campagne, cycle, file_qi, instant, lire, prefixes,
                            TRACES, verifier)


class Acquits(unittest.TestCase):
    def test_trace(self):
        for mode in ("multi-msi", "multi-msix"):
            run = racine / mode
            trace = (run / "qemu.log").read_bytes()
            lignes = trace.splitlines(keepends=True)
            i = next(i for i, x in enumerate(lignes) if x.startswith(b"vtd_inv_desc_wait_sw "))
            for copie in (lignes[:i] + lignes[i+1:], lignes[:i+1] + lignes[i:],
                          lignes[:i] + [b"vtd_inv_desc_wait_write_fail\n"],
                          lignes[:i] + [lignes[i].rstrip()+b"0\n"] + lignes[i+1:]):
                with self.assertRaises(ValueError):
                    file_qi(b"".join(copie))

    def test_bornes(self):
        for cas in campagne(racine)["cas"][:2]:
            run = racine / cas["profil"]
            o = lire(run / "controle.json")["ovmf"]
            vues = list(prefixes(o["ordre"], {n: (run / n).read_bytes() for n in TRACES}))
            tables = [j["tables"] for j in o["jalons"][1:5]]
            t = cas["cycles"][0]
            lignes = vues[5]["serie.log"][len(vues[4]["serie.log"]):]
            self.assertIn(MARQUE, lignes)
            cycle(t, tables, lignes)
            for autre in (b"", lignes + lignes, lignes.replace(b"alias=1", b"alias=2"),
                          lignes.replace(b"sid=56", b"sid=64")):
                with self.assertRaises(ValueError):
                    cycle(t, tables, autre)
            with self.assertRaises(ValueError):
                cycle(cas["cycles"][1], tables, lignes)
            for i, bit in ((-1, 32), (-2, 6), (-3, 32), (-4, 32), (-7, 32)):
                copie = copy.deepcopy(tables)
                mots = copie[-1]["descripteurs"]
                mots[i] = hex(int(mots[i], 16) ^ (1 << bit))
                with self.assertRaises(ValueError):
                    cycle(t, copie, lignes)
            copie = copy.deepcopy(tables)
            copie[2]["domaines"]["64"]["did"] += 1
            with self.assertRaises(ValueError):
                cycle(t, copie, lignes)
            trace = vues[4]["qemu.log"]
            _, _, page = file_qi(trace)
            with self.assertRaises(ValueError):
                instant(tables[2], trace, page + 4096)
            with self.assertRaises(ValueError):
                instant(tables[2], vues[5]["qemu.log"], page)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("test_acquits.py DOSSIER_DES_CINQ_PROFILS")
    racine = Path(sys.argv.pop())
    verifier(racine)
    unittest.main(verbosity=2)
