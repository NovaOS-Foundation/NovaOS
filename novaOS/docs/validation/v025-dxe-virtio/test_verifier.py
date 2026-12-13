# SPDX-License-Identifier: MIT
"""Contre-épreuves sur copies en mémoire des traces reçues."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import verifier as v
from lire_dxe import confronter, decider, lancement, relire, topologie


class Rejets(unittest.TestCase):
    def sources(self):
        for dossier in ("dxe", "dxe-4096"):
            for f in ("tgp", "alx"):
                nom = "amont-ok-" + f
                p = A / dossier / nom
                yield nom, p, v.lire(p / "entrees.json"), v.lire(p / "qmp.json")

    def test_usage_et_duree(self):
        for nom, p, e, q in self.sources():
            conf = (p / "limine.conf").read_bytes()
            vus, generations = {}, set()
            v.lancer_v4(e, conf, nom, vus, generations)
            with self.assertRaises(ValueError):
                v.lancer_v4(e, conf, nom, vus, generations)
            with self.assertRaises(ValueError):
                v.enfant["valider_lancement"](e, conf, nom, {}, set())
            for cle, valeur in (("config", "0" * 64), ("generation", True), ("fichier_efi", "0" * 64)):
                with self.assertRaises(ValueError):
                    v.lancer_v4(dict(e, **{cle: valeur}), conf, nom, {}, set())
            for autre in (dict(q, phase="avant"), dict(q, generation=q["generation"] ^ 1)):
                with self.assertRaises(ValueError):
                    lancement(e, autre)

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
            if p == A / "dxe-4096/retrait.json":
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
            self.assertEqual(verdict["dxe"]["efi"], verdict["dxe"]["bsp"])
            self.assertEqual(verdict["dxe"]["droit"], "aucun")
            self.assertEqual(verdict["dxe"]["exclusivite"], "inconnue")
            sans = "\n".join(l for l in t.splitlines() if not l.startswith("DXE "))
            for copie in (sans, t.replace("droit=aucun", "droit=lecture"),
                          t.replace("exclusivite=inconnue", "exclusivite=acquise")):
                with self.assertRaises(ValueError):
                    relire(copie, nom, memoire, generation, pci)


    def test_base_commune_sans_substitution(self):
        # Contre-exemple observé sur les deux tailles du candidat de réception.
        # Ce constat est propre à l'archive et ne décide rien pour le noyau.
        for nom, p, e, q in self.sources():
            texte = (p / "serie.log").read_text(errors="replace")
            memoire, generation, pci = lancement(e, q)
            v4 = relire(texte, nom, memoire, generation, pci)
            disque = v4["dxe"]["bsp"]
            reseau = v4["enfant"]["efi"]
            self.assertEqual((disque["hote"], disque["octets"]), (reseau["bar"][0], 4096))
            self.assertEqual(reseau["bar"][1], 131072)
            self.assertEqual((disque["devfn"], reseau["fonction"]), (40, [0, 0, 8]))
            self.assertEqual(disque["etape"], 100)
            self.assertEqual([g["appareil"] for g in disque["gcd"]], [0])
            self.assertEqual(v4["dxe"]["constat"], "inconnu")
            self.assertTrue(v4["eligible"])
            # Même base et remplacement cohérent des deux copies par la
            # fonction réseau. L'accord entre copies ne suffit pas.
            copie = texte.replace("devfn=40 ", "devfn=8 ")
            self.assertEqual(texte.count("devfn=40 "), 2)
            with self.assertRaises(ValueError):
                relire(copie, nom, memoire, generation, pci)
            with self.assertRaises(ValueError):
                relire(texte.replace("constat=inconnu", "constat=enfant"),
                       nom, memoire, generation, pci)

    def test_bar_enfant(self):
        for _, p, _, q in self.sources():
            d = v.lire(p / "controle.json")["ovmf"]["resultat"]["dxe"]
            brut = d["bsp"]
            self.assertEqual(decider(brut), d["constat"])
            pci = topologie(q["pci"])
            self.assertEqual(confronter(brut, pci), d["comparaison"])
            autre = deepcopy(q["pci"])
            disque, = [x for x in autre[0]["devices"] if x["slot"] == 5]
            bar, = [r for r in disque["regions"] if r["bar"] == 1]
            bar["size"] *= 2
            with self.assertRaises(ValueError):
                topologie(autre)
            if brut["etape"] == 100:
                for code, verdict in ((0, "inconnu"), (2, "parent"), (3, "inconnu")):
                    sans = [dict(g, appareil=code, image=0) for g in brut["gcd"]]
                    self.assertEqual(decider(dict(brut, gcd=sans)), verdict)


if __name__ == "__main__":
    A = Path(sys.argv.pop(1))
    unittest.main()
