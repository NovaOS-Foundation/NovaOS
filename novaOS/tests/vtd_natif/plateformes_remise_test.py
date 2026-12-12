# SPDX-License-Identifier: MIT
"""Contre-épreuves en mémoire sur les seules pièces historiques du volet plateforme."""
import argparse
from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import plateformes_remise as pr


class Refus(unittest.TestCase):
    rapports = None

    def setUp(self):
        self.courtier = pr.piece("courtier")
        self.releves = pr.piece("decodeurs")["releves"]
        self.tables = pr.piece("trajets")

    def verifier(self, famille):
        p = pr.PROFILS[famille]
        return pr.rapprocher(p, self.courtier["machines"][p.nom], self.releves[famille],
                             self.tables[famille])

    def test_decisions_sans_titre(self):
        bilan = pr.verifier()
        self.assertEqual(bilan["portee"], "archives_hors_ligne")
        self.assertFalse(bilan["rapports_binaires_relus"])
        for f, n, veto in (("TGP", 40, False), ("ALX", 30, True)):
            d = bilan["plateformes"][f]
            self.assertEqual(d["premier_manque"], "garde_initiale_authentifiee")
            self.assertEqual(d["refus_alias"], n)
            self.assertIs(d["veto_gm107"], veto)
            for k in ("admission", "domaine_verifiable", "titre_enfant_etabli",
                      "liaison_demarrage_16_32", "continuite_voisin_etablie"):
                self.assertIs(d[k], False)
            c = d["campagnes"]
            self.assertIs(c["P25-2"]["tronquee"], f == "TGP")
            self.assertEqual("P25-2B" in c, f == "TGP")
            qr = [v for k, v in c.items() if k.startswith("PCI-")]
            self.assertEqual(len(qr), 2)
            self.assertTrue(all(v["bme"] and not v["tes"] and not v["intx_masque"] for v in qr))

    def test_aucun_remplissage_entre_collectes(self):
        # Conserver même les deux relevés MSI de contenu identique à l'édition antérieure.
        self.assertEqual(self.courtier["machines"]["MSI"]["precedent"],
                         self.courtier["qr"]["5739"]["sha256"])
        self.courtier["qr"]["5740"] = self.courtier["qr"]["5739"]
        with self.assertRaisesRegex(ValueError, "transport"):
            list(pr.passages(self.courtier, "ALX", self.releves["ALX"], self.tables["ALX"]))
        autre = pr.piece("P25-2-M").encode("ascii")
        with patch.object(Path, "read_bytes", return_value=autre):
            with self.assertRaisesRegex(ValueError, "Pièce différente"):
                pr.piece("P25-2-D")

    def test_source_et_cible(self):
        for f, autre in (("TGP", "ALX"), ("ALX", "TGP")):
            with self.assertRaisesRegex(ValueError, "Origine"):
                list(pr.passages(self.courtier, f, self.releves[autre], self.tables[f]))
            self.tables[f]["carte"] = pr.PROFILS[autre].bdf
            with self.assertRaisesRegex(ValueError, "Cible"):
                self.verifier(f)

    def test_directions_sans_omission_ni_remplacement(self):
        for f in pr.PROFILS:
            lignes = self.tables[f]["trajets"]
            for i, original in enumerate(lignes):
                with self.subTest(f=f, i=i):
                    lignes[i] = lignes[i - 1]
                    with self.assertRaisesRegex(ValueError, "répétée"):
                        self.verifier(f)
                    lignes[i] = dict(original, verdict="accord")
                    with self.assertRaisesRegex(ValueError, "Verdict"):
                        self.verifier(f)
                    lignes[i] = original

    def test_mauvais_voisin_ou_pont_dans_les_deux_sens(self):
        for f, voisin in (("TGP", "0000:58:00.0"), ("ALX", "0000:00:17.0"), ("ALX", pr.GPU)):
            for sens, port in (("de", "entree"), ("vers", "sortie")):
                ligne, = [r for r in self.tables[f]["trajets"] if r[sens] == voisin]
                with patch.dict(ligne, {port: pr.PCH}):
                    with self.assertRaisesRegex(ValueError, "Parent du trajet"):
                        self.verifier(f)

    def test_delegation_et_veto_distincts(self):
        for f, p in pr.PROFILS.items():
            lignes = self.courtier["machines"][p.nom]["lignes"]
            lignes[:] = [s for s in lignes if not s.startswith("BAR0 refuse")]
            with self.assertRaisesRegex(ValueError, "Titre enfant ou veto"):
                self.verifier(f)

    def test_gm107_meme_si_fenetres_disjointes(self):
        self.tables["ALX"]["ponts"][pr.PEG]["ctl"] = 0
        with self.assertRaisesRegex(ValueError, "Limites ACS"):
            self.verifier("ALX")

    def test_bar_enfant_et_garde(self):
        for f in pr.PROFILS:
            with patch.dict(self.releves[f], {"bar": self.releves[f]["racines"][0]}):
                with self.assertRaisesRegex(ValueError, "BAR ou parent"):
                    self.verifier(f)
            self.releves[f]["gsts"] = "0x80000000"
            with self.assertRaisesRegex(ValueError, "Unité"):
                self.verifier(f)

    def test_relecture_privee_et_contre_epreuves(self):
        if self.rapports is None:
            self.skipTest("Fournir --rapports pour les quatre binaires privés")
        bilan = pr.verifier(self.rapports)
        self.assertTrue(bilan["rapports_binaires_relus"])
        self.assertEqual(bilan["plateformes"], pr.verifier()["plateformes"])
        with patch.dict(self.courtier["heic"], {"IMG_5740.HEIC": self.courtier["heic"]["IMG_5739.HEIC"]}):
            with self.assertRaisesRegex(ValueError, "Manifeste"):
                pr.provenance(self.rapports, self.courtier)
        decodeurs = sys.modules["decodeurs_observes"]
        for f, p in pr.PROFILS.items():
            i, qr = next(pr.passages(self.courtier, f, self.releves[f], self.tables[f]))
            with self.assertRaisesRegex(ValueError, "Préfixe EFI"):
                pr.relire_brut(self.rapports, i, dict(qr, sha256_efi="0"*64),
                               self.courtier["machines"][p.nom], p, decodeurs)
            doc = decodeurs.relire.decoder((self.rapports / f"{i}.bin").read_bytes())
            groupes, = [r["groupes"] for r in doc["enregistrements"] if r["type"] == "cartes_natives"]
            for bdf in ([p.stockage, pr.GPU] if f == "ALX" else [p.stockage]):
                faux = [g for g in deepcopy(groupes) if g["cible"] == "DRHD"]
                partage, = [g["fonctions_declarees"] for g in faux if g["base"] == pr.DRHD]
                hors = next(g["fonctions_declarees"] for g in faux
                            if g["base"] != pr.DRHD and g["fonctions_declarees"])
                k = partage.index(bdf)
                partage[k], hors[0] = hors[0], partage[k]
                with self.assertRaisesRegex(ValueError, "voisin étranger"):
                    pr.groupe(p, faux)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--rapports", type=Path)
    opts, reste = cli.parse_known_args()
    Refus.rapports = opts.rapports
    unittest.main(argv=[sys.argv[0], *reste])
