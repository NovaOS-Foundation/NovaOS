# SPDX-License-Identifier: MIT
"""Contre-épreuves sur copies en mémoire des traces reçues."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import verifier as v
from lire_dxe import confronter, decider, topologie
from lire_ouvertures import lancement, relire, examiner, verdict


class Rejets(unittest.TestCase):
    def sources(self):
        for dossier in ("ouverts", "ouverts-4096"):
            for f in ("tgp", "alx"):
                nom = "amont-ok-" + f
                p = A / dossier / nom
                yield nom, p, v.lire(p / "entrees.json"), v.lire(p / "qmp.json")

    def test_sources_de_la_sonde(self):
        index = v.lire(A / "sondes.json")
        v.verifier_sources(A, index)
        noms = [n for n in index if n.startswith("sonde/")]
        self.assertEqual(len(noms), 7)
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
            v.lancer_v5(e, conf, nom, vus, generations)
            with self.assertRaises(ValueError):
                v.lancer_v5(e, conf, nom, vus, generations)
            with self.assertRaises(ValueError):
                v.enfant["valider_lancement"](e, conf, nom, {}, set())
            with self.assertRaises(ValueError):
                v.ancien["lancer_v4"](e, conf, nom, {}, set())
            for cle, valeur in (("usage_ouvertures", "DXE001"), ("format_nvs", 4), ("config", "0" * 64), ("generation", True), ("fichier_efi", "0" * 64)):
                with self.assertRaises(ValueError):
                    v.lancer_v5(dict(e, **{cle: valeur}), conf, nom, {}, set())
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
            if p == A / "ouverts-4096/retrait.json":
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
            self.assertEqual(verdict["dxe"]["droit"], "aucun")
            self.assertEqual(verdict["dxe"]["exclusivite"], "inconnue")
            sans = "\n".join(l for l in t.splitlines() if not l.startswith("OUV "))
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
            bilan = relire(texte, nom, memoire, generation, pci)
            disque = bilan["dxe"]["bsp"]
            reseau = bilan["enfant"]["efi"]
            self.assertEqual((disque["hote"], disque["octets"]), (reseau["bar"][0], 4096))
            self.assertEqual(reseau["bar"][1], 131072)
            self.assertEqual((disque["devfn"], reseau["fonction"]), (40, [0, 0, 8]))
            self.assertEqual(disque["etape"], 100)
            self.assertEqual([g["appareil"] for g in disque["gcd"]], [0])
            self.assertEqual(bilan["dxe"]["constat"], "inconnu")
            self.assertTrue(bilan["eligible"])
            # Même base et remplacement cohérent des deux copies par la
            # fonction réseau. L'accord entre copies ne suffit pas.
            copie = texte.replace("devfn=40 ", "devfn=8 ")
            self.assertEqual(texte.count("devfn=40 "), 2)
            with self.assertRaises(ValueError):
                relire(copie, nom, memoire, generation, pci)
            with self.assertRaises(ValueError):
                relire(texte.replace("constat=inconnu", "constat=enfant"),
                       nom, memoire, generation, pci)

    def test_liens_et_alerte_sans_autorite(self):
        for nom, p, e, q in self.sources():
            texte = (p / "serie.log").read_text(errors="replace")
            memoire, generation, pci = lancement(e, q)
            b = relire(texte, nom, memoire, generation, pci)
            o = b["ouvertures"]
            self.assertIn(verdict(o["constat"]), texte)
            self.assertEqual(o["droit"], "aucun")
            self.assertEqual(o["exclusivite"], "inconnue")
            # Les cinq protections du dossier Ethernet restent indépendantes.
            for faux in ("exclusivite=acquise", "droit=delegation"):
                x = texte.replace(verdict(o["constat"]), verdict(o["constat"]) + " " + faux)
                with self.assertRaises(ValueError):
                    relire(x, nom, memoire, generation, pci)
            self.assertEqual(examiner(o["efi"], b["dxe"]["efi"]), o["constat"])
            self.assertEqual(o["efi"]["appareils"], [0] * 4)
            self.assertNotEqual(o["constat"]["appareil"], "enfant")

    def test_autre_ne_signifie_pas_hors_inventaire(self):
        for nom, p, e, q in self.sources():
            texte = (p / "serie.log").read_text(errors="replace")
            memoire, generation, pci = lancement(e, q)
            b = relire(texte, nom, memoire, generation, pci)
            self.assertTrue(v.relations(b)["image_hors_agents"])
            # Une image coïncidant avec un autre GET_PROTOCOL reste « autre »
            # dans le constat borné. Elle démentirait la conclusion plus forte
            # de cette campagne. Muter les deux copies et vérifier ce refus.
            o = b["ouvertures"]["efi"]
            agent, = [l["agent"] for l in o["listes"][1] if l["attributs"] == 2]
            copie = texte.replace(f"images={o['images'][0]},", f"images={agent},")
            self.assertNotEqual(copie, texte)
            autre = relire(copie, nom, memoire, generation, pci)
            self.assertEqual(autre["ouvertures"]["constat"]["image"], "autre")
            with self.assertRaises(ValueError):
                v.relations(autre)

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
