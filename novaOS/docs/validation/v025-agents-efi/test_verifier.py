# SPDX-License-Identifier: MIT
"""Contre-épreuves sur copies en mémoire des traces reçues."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import verifier as v
from lire_agents import lancement, relire, topologie


class Rejets(unittest.TestCase):
    def sources(self):
        for dossier in ("agents", "agents-4096"):
            for f in ("tgp", "alx"):
                nom = "amont-ok-" + f
                p = A / dossier / nom
                yield nom, p, v.lire(p / "entrees.json"), v.lire(p / "qmp.json")

    def test_sources_de_la_sonde(self):
        index = v.lire(A / "sondes-final.json")
        v.verifier_sources(A, index)
        noms = [n for n in index if n.startswith("sonde/")]
        self.assertEqual(len(noms), 8)
        for nom in noms:
            copie = index.copy()
            del copie[nom]
            with self.subTest(nom=nom), self.assertRaisesRegex(ValueError, "sources de la sonde"):
                v.verifier_sources(A, copie)
        copie = index.copy()
        copie["sonde/import.rs"] = copie["sonde/liaison.rs"]
        with self.assertRaisesRegex(ValueError, "sources de la sonde"):
            v.verifier_sources(A, copie)

    def test_usage_et_duree(self):
        for nom, p, e, q in self.sources():
            conf = (p / "limine.conf").read_bytes()
            vus, generations = {}, set()
            v.lancer_v6(e, conf, nom, vus, generations)
            with self.assertRaises(ValueError):
                v.lancer_v6(e, conf, nom, vus, generations)
            with self.assertRaises(ValueError):
                v.enfant["valider_lancement"](e, conf, nom, {}, set())
            with self.assertRaises(ValueError):
                v.ancien["lancer_v4"](e, conf, nom, {}, set())
            with self.assertRaises(ValueError):
                v.v5["lancer_v5"](e, conf, nom, {}, set())
            for cle, valeur in (("usage_agents", "OUV001"), ("usage_dxe", "DXE001"),
                                ("usage_ouvertures", "OUV001"), ("format_nvs", 4), ("config", "0" * 64), ("generation", True), ("fichier_efi", "0" * 64)):
                with self.assertRaises(ValueError):
                    v.lancer_v6(dict(e, **{cle: valeur}), conf, nom, {}, set())
            for autre in (dict(q, phase="avant"), dict(q, generation=q["generation"] ^ 1)):
                with self.assertRaises(ValueError):
                    lancement(e, autre)

    def test_v3_arret_avant_relecture_des_cartes(self):
        for f in ("tgp", "alx"):
            for cas in ("autre", "ok"):
                p = A / "amont" / f"amont-{cas}-{f}"
                b = v.lire(p / "controle.json")["ovmf"]["resultat"]
                self.assertEqual(len(b["nvs"]["amont"]), 2)
                self.assertEqual(b["motif_bsp"], cas)
                for etape in ("limine", "bsp"):
                    self.assertEqual(b["nvs"][etape] is None, cas == "autre")
                self.assertEqual(b["eligible"], cas == "ok")

    def test_autre_demarrage(self):
        donnees = list(self.sources())
        for i, (_, _, e, _) in enumerate(donnees):
            for j, (_, _, _, q) in enumerate(donnees):
                if i != j:
                    with self.assertRaises(ValueError):
                        lancement(e, q)

    def test_origine_du_magasin(self):
        lire = v.lire

        def rupture(p):
            x = lire(p)
            if p == A / "agents-4096/retrait.json":
                x["original"] = "0" * 64
            return x

        with patch.object(v, "lire", rupture), self.assertRaises(ValueError):
            v.comparer_magasins(A)

    def test_provenance(self):
        for nom, p, e, q in self.sources():
            t = (p / "serie.log").read_text(errors="replace")
            memoire, generation, pci = lancement(e, q)
            verdict = relire(t, nom, memoire, generation, pci)
            self.assertEqual(verdict, v.lire(p / "controle.json")["ovmf"]["resultat"])
            self.assertEqual(verdict["ouvertures"]["efi"], verdict["ouvertures"]["bsp"])
            self.assertEqual(verdict["dxe"]["efi"], verdict["dxe"]["bsp"])
            self.assertEqual(verdict["agents"]["efi"], verdict["agents"]["bsp"])
            self.assertEqual(verdict["agents"]["remise"]["droit"], "aucun")
            sans = "\n".join(l for l in t.splitlines() if not l.startswith("AGT efi "))
            for copie in (sans, t.replace("droit=aucun", "droit=lecture"),
                          t.replace("transfert=0", "transfert=1")):
                with self.assertRaises(ValueError):
                    relire(copie, nom, memoire, generation, pci)

    def test_confusion_du_stockage_et_d_une_fenetre(self):
        for _, p, _, q in self.sources():
            v.verifier_isolement(v.lire(p / "controle.json")["ovmf"]["commande"])
            for index in ("slot", "id", "class_info", "regions"):
                pci = deepcopy(q["pci"])
                par_slot = {d["slot"]: d for d in pci[0]["devices"]}
                par_slot[7][index] = par_slot[5][index]
                with self.assertRaises(ValueError):
                    topologie(pci)

    def test_sans_backend(self):
        for _, p, _, _ in self.sources():
            cmd = v.lire(p / "controle.json")["ovmf"]["commande"]
            for autre in (cmd + ["-netdev", "interdit"], cmd[:-2],
                          [x.replace("romfile=,", "romfile=autre,") for x in cmd]):
                with self.assertRaises(ValueError):
                    v.verifier_isolement(autre)

    def test_effet_et_droit_indus(self):
        for _, p, _, _ in self.sources():
            x = v.lire(p / "controle.json")["ovmf"]["resultat"]
            v.relations(x, p)
            for champ in ("decision", "eligible", "piece", "reprise", "rendu", "depots"):
                with self.assertRaises(ValueError):
                    v.relations(dict(x, **{champ: 1}), p)
            for cle in ("image_bus", "image_pilote", "affectation", "fin", "transfert"):
                autre = deepcopy(x)
                autre["agents"]["remise"][cle] = 1
                with self.assertRaises(ValueError):
                    v.relations(autre, p)

    def test_permutation_et_parent(self):
        for _, p, _, _ in self.sources():
            x = v.lire(p / "controle.json")["ovmf"]["resultat"]
            y = deepcopy(x)
            for origine in ("efi", "bsp"):
                for liste in y["ouvertures"][origine]["listes"]:
                    liste.reverse()
                y["agents"][origine]["agents"].reverse()
            self.assertEqual(v.relations(x, p), v.relations(y, p))
            for origine in ("efi", "bsp"):
                for agent in y["agents"][origine]["agents"]:
                    if agent["agent"] == y["agents"]["remise"]["image"]:
                        agent["parent"] = y["agents"]["graphe"]["bus"]
            with self.assertRaises(ValueError):
                v.relations(y, p)


if __name__ == "__main__":
    A = Path(sys.argv.pop(1))
    unittest.main()
