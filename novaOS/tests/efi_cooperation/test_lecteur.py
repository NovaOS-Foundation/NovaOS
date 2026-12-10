# SPDX-License-Identifier: MIT
"""Régression de la collision entre modules de relecture, sans démarrage."""
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import patch
import laboratoire


class Lecture(unittest.TestCase):
    def test_homonyme(self):
        with patch.dict(sys.modules, {"relire": types.ModuleType("relire")}):
            verifier = laboratoire.lecteur()
            self.assertEqual(Path(verifier.__code__.co_filename).resolve(),
                             Path(__file__).resolve().with_name("relire.py"))


if __name__ == "__main__":
    unittest.main()
