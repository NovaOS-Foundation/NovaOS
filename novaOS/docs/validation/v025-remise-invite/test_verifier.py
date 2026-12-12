# SPDX-License-Identifier: MIT
"""Tests sur copies en mémoire des pièces vérifiées, sans modifier l'archive."""
import copy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import verifier as v


class Rejets(unittest.TestCase):
    def test_exclusions(self):
        f = A / "exclusions-1-suite"
        texte = f.read_text()
        lignes = texte.splitlines()
        for item in (lignes[:-1], lignes[:7] + [lignes[6]] + lignes[8:],
                     [l.replace("Remise fermée incompatible avec", "erreur") for l in lignes]):
            with patch.object(Path, "read_text", return_value="\n".join(item)):
                with self.assertRaises(ValueError):
                    v.exclusions(A)

    def test_charge(self):
        lecture = v.elf
        for n, dossier in ((1, "ferme"), (2, "oem")):
            def decaler(p):
                entete, brut, sections = lecture(p)
                if p.name == "NOVAOS.ELF":
                    entete["load"][0]["va"] += 4096
                return entete, brut, sections
            with patch.object(v, "elf", decaler), self.assertRaises(ValueError):
                v.charge(A, A / dossier, n)
            with self.assertRaises(ValueError):
                v.charge(A, A / dossier, 3 - n)

    def test_retrait_et_bases(self):
        d = A / "ferme"
        f = d / "retrait.json"
        original = v.lire(f)
        histoires = []
        for cle in ("copie_supprimee", "verrou_libere"):
            histoires.append(dict(original, **{cle: False}))
        for cle in ("bases_verifiees", "avant", "essai"):
            h = copy.deepcopy(original)
            h["controles"][1][cle] = False
            histoires.append(h)
        h = copy.deepcopy(original)
        del h["bases"]["dbx"]
        histoires.append(h)
        for h in histoires:
            with patch.dict(v.source["controle_q35"].__globals__,
                            {"lire": lambda p: h if p == f else v.lire(p)}):
                with self.assertRaises(ValueError):
                    v.source["controle_q35"](d, list(v.CAS))

    def test_declassement_final(self):
        d = A / "ferme"
        for cas in ("ferme-sortie-retour-tgp", "ferme-retrait-retour-alx"):
            texte, _ = v.charger(d, cas)
            self.assertIn("decision=true", texte)
            self.assertIn("eligible=false", texte)
            from lire_remise_invitee import relire
            with self.assertRaises(ValueError):
                relire(texte.replace("eligible=false", "eligible=true"), cas)


if __name__ == "__main__":
    A = Path(sys.argv.pop(1))
    unittest.main()
