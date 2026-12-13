# SPDX-License-Identifier: MIT
"""Contre-épreuves sur les pièces du lot, sans écriture dans les séries."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import verifier as v


class Rejets(unittest.TestCase):
    def lancement(self, nom, dossier="amont"):
        p = A / dossier / nom
        return v.lire(p / "entrees.json"), (p / "limine.conf").read_bytes(), nom

    def test_acces_et_protections(self):
        for famille in ("tgp", "alx"):
            def importer(nom):
                p = A / "amont" / f"amont-{nom}-{famille}"
                return v.lire(p / "controle.json")["ovmf"]["resultat"]
            ok = importer("ok")
            self.assertTrue(ok["eligible"])
            for index, nom in enumerate(("sortie", "boot", "agents", "memoire", "route")):
                x = importer(nom)
                y = x["enfant"]["gestionnaire"]
                self.assertEqual(y["protections"], (1 << index) - 1)
                self.assertEqual((x["eligible"], y["transferts"], y["poses"], y["lectures"]),
                                 (False, 0, 0, 0))
            perte = importer("rupture")
            self.assertEqual(perte["enfant"]["mots"], ok["enfant"]["mots"])
            self.assertFalse(perte["eligible"])
            self.assertFalse(perte["rendu"])

    def test_campagne_etrangere(self):
        lire = v.lire
        def alterer(p):
            x = lire(p)
            if p == A / "amont-4096/retrait.json":
                x["original"] = "0" * 64
            return x
        with patch.object(v, "lire", alterer), self.assertRaises(ValueError):
            v.rapprochement_firmware(A)

    def test_substitution(self):
        for famille in ("tgp", "alx"):
            e, conf, nom = self.lancement("amont-ok-" + famille)
            v.valider_lancement(e, conf, nom, {}, set())
            for cle, valeur in (("format_nvs", 1), ("format_nvs", 2), ("format_nvs", 3.0), ("config", "0" * 64), ("fichier_efi", "0" * 64),
                                ("generation", True), ("generation", e["generation"] + 1)):
                with self.assertRaises(ValueError):
                    v.valider_lancement(dict(e, **{cle: valeur}), conf, nom, {}, set())
            for brut in (conf + conf, conf[:-1] + b"00\n", conf.replace(b"-ok-", b"-sans-")):
                with self.assertRaises(ValueError):
                    v.valider_lancement(e, brut, nom, {}, set())

    def test_projection(self):
        journal = (A / "interception-2").read_text()
        v.imports(journal)
        for mauvais in ("cas=16 resultat=importe", "cas=17 resultat=importe", "cas=17 resultat=type"):
            with self.assertRaises(ValueError):
                v.imports(journal.replace("cas=17 resultat=attribut", mauvais, 1))

    def test_lectures_successives(self):
        with v.ExitStack() as pile, v.zipfile.ZipFile(A / "produits.zip") as local:
            archives = v.ouvrir(pile, A)
            for n in ("products/arm.stripped", "products/x86.stripped", "products/q35.stripped"):
                fiche = v.lire(A / "produits.json")[n]
                z = archives[fiche["precedent"]] if "precedent" in fiche else local
                self.assertEqual(v.Membre(z, n).read_bytes(), z.read(n))

    def test_sortie_cargo(self):
        index = v.lire(A / "sondes.json")
        v.verifier_sondes(A, index)
        autre = {k.replace("OS-build/cargo/", "interception-2/target/"): h for k, h in index.items()}
        with self.assertRaises(ValueError):
            v.verifier_sondes(A, autre)

    def test_double_entree(self):
        vus, generations = {}, set()
        ancien = self.lancement("amont-ok-tgp")
        v.valider_lancement(*ancien, vus, generations)
        v.valider_lancement(*self.lancement("amont-ok-tgp", "amont-4096"), vus, generations)
        with self.assertRaises(ValueError):
            v.valider_lancement(*ancien, vus, set())
        with self.assertRaises(ValueError):
            v.valider_lancement(*ancien, {}, generations)

    def test_repere_etranger(self):
        for famille in ("tgp", "alx"):
            etranger = self.lancement("amont-autre-" + famille)
            with self.assertRaises(ValueError):
                v.valider_lancement(*etranger, {}, set())
            vus = {}
            v.valider_lancement(*self.lancement("amont-ok-" + famille), vus, set())
            v.valider_lancement(*etranger, vus, set())
            faux = {"amont-ok-" + famille: bytes(16)}
            with self.assertRaises(ValueError):
                v.valider_lancement(*etranger, faux, set())

    def test_affectation(self):
        for dossier, nom, amont in (("amont", "amont-ok-alx", True),
                                    ("ferme", "ferme-ok-tgp", False)):
            c = v.lire(A / dossier / nom / "controle.json")["ovmf"]["commande"]
            v.vm(c, 384, amont)
            for autre in (c + ["-m", "384"], c + ["-nic", "none"], c + ["-netdev", "user"],
                          c + ["-device", "e1000"], [x.replace("0xe9", "0xea") for x in c]
                          if amont else c + ["-serial", "stdio"]):
                with self.assertRaises(ValueError):
                    v.vm(autre, 384, amont)
            with self.assertRaises(ValueError):
                v.vm(c, 4096, amont)
            with self.assertRaises(ValueError):
                v.vm(c, 384, not amont)

    def test_exclusions(self):
        for nom, amont in (("exclusions-2-suite", False), ("exclusions-amont-2", True)):
            lignes = (A / nom).read_text().splitlines()
            for contenu in (lignes[1:], lignes[:-1] + [lignes[2]],
                            [x.replace("Remise fermée incompatible", "erreur") for x in lignes]):
                with patch.object(Path, "read_text", return_value="\n".join(contenu)):
                    with self.assertRaises(ValueError):
                        v.exclusions(A, amont)

    def test_produit(self):
        for dossier, incorrect in (("amont", 3), ("ferme", 2)):
            with self.assertRaises(ValueError):
                v.charge(A, A / dossier, incorrect)

    def test_provenance_du_relais(self):
        self.assertEqual(len(v.relais_historique(A)), 3)
        lire = v.lire
        for cle, valeur in (("revision", v.ancienne["MESURE"]), ("receipt", "0" * 64)):
            def etranger(p):
                d = lire(p)
                return dict(d, **{cle: valeur}) if p == A / "double.json" else d
            with patch.object(v, "lire", etranger), self.assertRaisesRegex(ValueError, "relais"):
                v.relais_historique(A)

    def test_historique(self):
        lire = v.lire
        for index in range(3):
            def alt(p):
                d = lire(p)
                if p == A / "double/controle.json":
                    d["passages"][index]["apres"]["bases"]["dbx"]["donnees"] = "0" * 64
                return d
            with patch.object(v, "lire", alt), self.assertRaises(ValueError):
                v.relais_historique(A)


if __name__ == "__main__":
    A = Path(sys.argv.pop(1)).resolve()
    unittest.main(verbosity=2)
