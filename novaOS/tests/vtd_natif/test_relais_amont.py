# SPDX-License-Identifier: MIT
"""Avant toute VM, vérifier la sortie réellement câblée pour le relais et le noyau."""
import inspect
from pathlib import Path
import unittest

import isolation_q35 as q
import amont_q35 as a


class Relais(unittest.TestCase):
    def test_chronologie(self):
        self.assertIn("0xe9u16", (Path(__file__).resolve().parents[1] /
                                  "efi_cooperation/src/commun.rs").read_text())
        self.assertIn("relais_efi=True", inspect.getsource(a.main))
        self.assertIn("consoles(serie, relais_efi)", inspect.getsource(q.demarrer))
        self.assertEqual(q.consoles(Path("serie.log"), False), ["-serial", "file:serie.log"])
        self.assertEqual(q.consoles(Path("serie.log"), True), [
            "-chardev", "file,id=remise,path=serie.log,mux=on",
            "-serial", "chardev:remise", "-device", "isa-debugcon,iobase=0xe9,chardev=remise"])

    def test_produits_de_la_meme_edition(self):
        ancien = b"AMONT bsp "
        actuel = ancien + b"NVS bsp NVS limine "
        emetteur = b"NVS amont lecture=1 "
        a.produits_v2(actuel, emetteur)
        for k, p in ((ancien, emetteur), (actuel, b"AMONT efi "),
                     (ancien, b"AMONT efi "), (actuel + b"OEM armement", emetteur)):
            with self.assertRaises(ValueError):
                a.produits_v2(k, p)

    def test_designation_separee(self):
        v2 = b"AMONT bsp NVS bsp NVS limine "
        efi = b"NVS amont lecture=1 "
        k = v2 + b"ENFANT avant ENFANT fin "
        p = efi + b"ENFANT efi "
        a.produits_v3(k, p)
        for noyau, pe in ((v2, p), (k, efi), (v2, efi), (k + b"OEM armement", p),
                          (k.replace(b"ENFANT fin ", b""), p), (k, b"ENFANT efi ")):
            with self.assertRaises(ValueError):
                a.produits_v3(noyau, pe)

    def test_reperes(self):
        faits = {}
        for cas in a.CAS:
            generation, ligne, entree = a.repere(cas, faits)
            self.assertEqual(len(entree), 32)
            self.assertEqual(len(ligne), 32)
            self.assertNotEqual(ligne[:16], bytes(16))
            self.assertEqual(ligne[16:], entree[16:])
            self.assertEqual(int.from_bytes(ligne[16:24], "little"), generation)
            if cas.startswith("amont-autre-"):
                self.assertEqual(entree[:16], faits["amont-ok-" + cas[-3:]][0])
                self.assertNotEqual(ligne, entree)
            else:
                self.assertEqual(ligne, entree)
        self.assertEqual(len(faits), 78)
        with self.assertRaises(ValueError):
            a.repere("amont-autre-tgp", {})
        with self.assertRaises(ValueError):
            a.repere("amont-ok-tgp", faits)
        with self.assertRaises(ValueError):
            a.repere("amont-ok-autre", {})


if __name__ == "__main__":
    unittest.main()
