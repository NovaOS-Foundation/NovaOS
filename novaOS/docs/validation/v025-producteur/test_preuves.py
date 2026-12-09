# SPDX-License-Identifier: MIT
"""Contre-épreuves en mémoire du lecteur. Aucun démarrage ni accès firmware."""
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import verifier


class Lecture(unittest.TestCase):
    def test_cycles(self):
        journal = evidence / "controle-cycles-aarch64"
        raw = journal.read_text()
        verifier.cases(journal)
        for old, new in (("flux=4", "flux=3"), ("tables_retenues=5", "tables_retenues=0"),
                         ("MiB SansIrq", "MiB Aucune"), ("retenues=258", "retenues=0"),
                         ("phases=[44,", "phases=[43,")):
            self.assertIn(old, raw)
            with self.subTest(field=old), patch.object(Path, "read_text", return_value=raw.replace(old, new, 1)):
                with self.assertRaises(ValueError):
                    verifier.cases(journal)

    def test_provenance(self):
        path = evidence / "observations"
        result = json.loads((evidence / "relecture-retrait").read_bytes())
        elf = {"raw": [None, result["elf"]], "stripped": [None, result["noyau"]]}
        verifier.guest(evidence, elf)
        original = Path.read_bytes
        cases = [
            ("provenance.json", ("revision",), "0" * 40),
            ("retrait.json", ("copie_supprimee",), False),
            ("multi-msix/controle.json", ("ovmf", "avant", "fichier"), "0" * 64),
            ("multi-msix/controle.json", ("ovmf", "apres", "bases", "dbx"), "inconnu"),
            ("multi-msix/controle.json", ("ovmf", "apres", "exceptions"), {}),
        ]
        for name, keys, change in cases:
            target = path / name
            data = json.loads(original(target))
            field = data
            for key in keys[:-1]:
                field = field[key]
            self.assertNotEqual(field[keys[-1]], change)
            field[keys[-1]] = change

            def read(p):
                return json.dumps(data).encode() if p == target else original(p)

            with self.subTest(field=keys), patch.object(Path, "read_bytes", read):
                with self.assertRaises(ValueError):
                    verifier.guest(evidence, elf)


if __name__ == "__main__":
    evidence = Path(sys.argv.pop(1))
    unittest.main(verbosity=2)
