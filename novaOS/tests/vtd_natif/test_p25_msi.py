# SPDX-License-Identifier: MIT
"""MSI P25. Contre-épreuves sur copies en mémoire des deux textes uniquement."""
from pathlib import Path
import unittest
from unittest.mock import patch

import p25_msi as m


class Msi(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        releves = m.releves()
        cls.un = releves["P25-1-M"]
        cls.deux = releves["P25-2-M"]
        cls.texte = m.piece("P25-2-M")

    def test_collectes_sans_heritage(self):
        for x in (self.un, self.deux):
            self.assertEqual((x["bdf"], x["pci_io"]), ("0000:03:00.0", 15))
            self.assertIs(x["tronque"], False)
        self.assertNotEqual(self.un["sha256"], self.deux["sha256"])
        for champ in ("nic", "boot", "handles", "lignes_globales"):
            self.assertIsNone(self.un[champ])
        for champ in ("ouvertures", "liaisons"):
            self.assertEqual(self.un[champ], [])
        self.assertEqual(self.un["agregats"], dict(driver=1, enfant=1, autres=13,
                                                  racine_lignes=1, racine_ouvertures=1))
        self.assertEqual((self.un["bar0"], self.un["nic_04"], self.un["commande"]),
                         (0xdf100000, 0x00100007, 7))
        self.assertIs(self.un["intx_masque"], False)
        for champ in ("commande", "nic_04", "intx_masque", "bar0", "agregats"):
            self.assertNotIn(champ, self.deux)

    def test_selection_publiee_et_multiplicites(self):
        d = self.deux
        self.assertEqual((d["nic"], d["boot"], d["handles"], d["lignes_globales"]), (32, 23, 335, 584))
        self.assertEqual(d["lignes"], 133)
        self.assertEqual(d["numeros_ouvertures"], [6, 7, 8, 9] + list(range(37, 86)))
        self.assertEqual(d["reserves"], ["AUTRES OUVERTURES", "STOCKAGE OU BOOT"])
        lignes, _ = m._corps(self.texte)
        self.assertEqual(len(d["ouvertures"]), 53)
        self.assertEqual(sum(r[4] for r in d["ouvertures"]), 164)
        for rang, (h, a, c, attr, n, protocole) in zip(d["numeros_ouvertures"], d["ouvertures"]):
            corps = f"{h} A{a} C{c if c is not None else '-'} {attr:02X} N{n}"
            attendu = f"{protocole} {corps}" if rang < 10 else f"{corps} {protocole}"
            self.assertEqual(lignes[rang - 1], attendu)

    def test_agents_enfant_et_consultations(self):
        d = self.deux
        self.assertEqual([o for o in d["ouvertures"] if o[5] != "PATH"], [
            [219, 72, 32, 8, 1, "ROOT"], [219, 72, 219, 16, 1, "ROOT"],
            [32, 51, 32, 16, 1, "PCI"], [32, 51, 6, 8, 1, "PCI"],
            [32, 234, 32, 2, 1, "PCI"], [32, 335, None, 1, 12, "PCI"]])
        self.assertEqual(d["offres"], [[6, "1ACED566-76ED-4218-BC81-767F1F977A89"], [6, "PATH"]])
        self.assertEqual([o for o in d["ouvertures"] if o[5] == "PATH" and o[0] in (6, 32)], [
            [6, 50, 6, 4, 1, "PATH"], [6, 51, 6, 4, 1, "PATH"], [6, 335, None, 1, 15, "PATH"],
            [32, 50, 32, 4, 1, "PATH"], [32, 51, 32, 4, 1, "PATH"],
            [32, 51, 32, 16, 1, "PATH"], [32, 335, None, 1, 57, "PATH"]])

    def test_images_et_absence_de_binding_pour_a335(self):
        d = self.deux
        self.assertEqual(d["numeros_liaisons"], [10, 11, 101, 102])
        self.assertEqual(d["liaisons"], [[51, 51, 51, True], [72, 72, 73, True],
                                         [50, 50, 50, True], [234, 234, 227, True]])
        self.assertEqual(d["versions_liaisons"], [10, 0xa50108, 10, 1])
        self.assertEqual(d["numeros_images"], [12, 22, 103, 113, 123])
        self.assertEqual(d["images"], [[51, 335, 330, 42400, True], [73, 335, 330, 61216, True],
                                       [50, 335, 330, 40544, True], [227, 335, 330, 20832, True],
                                       [335, None, 330, 126976, False]])
        self.assertEqual(d["fichiers_fv"][-2][:2], [227, "634E8DB5-C432-43BE-A653-9CA2922CC458"])
        self.assertEqual(d["fichiers_fv"][-1][:2], [335, "D6A2CB7F-6A18-4E2F-B43B-9920A733700A"])

    def test_porte_du_test_path_sur_les_marqueurs_stockage(self):
        d = self.deux
        self.assertEqual((d["racine"], d["autres_enfants_racine"], d["stockage_dessous"],
                          d["boot_dessous"]), (219, 15, 13, 1))
        self.assertEqual(d["dependances"], [[h, True, True, h in (7, 9, 10, 11, 13, 14, 23), h == 23]
                                            for h in list(range(7, 18)) + [23, 24]])
        for h, *_ in d["dependances"]:
            n = {23: 3, 24: 4}.get(h, 2)
            self.assertEqual([o for o in d["ouvertures"] if o[0] == h], [[h, 51, h, 4, n, "PATH"]])

    def test_empreinte_et_ordre_des_photos(self):
        for cle in ("P25-1-M", "P25-2-M"):
            with patch.object(Path, "read_bytes", return_value=m.piece(cle).encode("ascii") + b"\n"):
                with self.assertRaisesRegex(ValueError, "Pièce différente"):
                    m.piece(cle)
        for ancien, nouveau in [("A234 C32", "A233 C32"), ("PHOTO 7/9", "PHOTO 6/9"),
                                ("A335 C- 01 N12 PCI", "A335 C32 01 N12 PCI")]:
            with self.subTest(ancien=ancien), self.assertRaises(ValueError):
                m._second(self.texte.replace(ancien, nouveau))

    def test_refus_semantiques_apres_controle_des_empreintes(self):
        lignes, somme = m._corps(self.texte)
        for rang, valeur in [(6, "ROOT 219 A336 C32 08 N1"), (62, "32 A234 C32 02 N0 PCI"),
                             (63, "32 A234 C32 02 N12 PCI"), (97, lignes[96].replace("BOOT=1", "BOOT=0"))]:
            copie = lignes[:]
            copie[rang - 1] = valeur
            with self.subTest(rang=rang), patch.object(m, "_corps", return_value=(copie, somme)):
                with self.assertRaises(ValueError):
                    m._second(self.texte)


if __name__ == "__main__":
    unittest.main()
