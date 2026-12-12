# SPDX-License-Identifier: MIT
"""Régressions locales et contre-épreuves facultatives sur journaux privés."""
import copy
import sys
import unittest
from unittest.mock import patch
from pathlib import Path

from observer_retrait import POINTS, TRACES, empreinte
from relire_retrait import (appels, attribution, campagne, compteur, hors_session, intervalle,
                            lire,
                            nominal, operation, panne, prefixes, route)


def modifier(cible, chemin, valeur):
    *parents, cle = chemin.split("/")
    for k in parents:
        cible = cible[int(k) if isinstance(cible, list) else k]
    cible[int(cle) if isinstance(cible, list) else cle] = valeur


class Lecture(unittest.TestCase):
    def test_indice_ou_identifiant(self):
        o = [{"56": {"cadres": [1, 2]}}]
        modifier(o, "0/56/cadres/1", 3)
        self.assertEqual(o, [{"56": {"cadres": [1, 3]}}])

    def test_attribution_multiligne(self):
        for op in (3, 4):
            ligne = f"VTDM port pid=2 op={op} resultat=Ok(())\n"
            texte = "avant\n" + ligne + "après\n"
            operation(texte, op, "2")
            for faux in (texte.replace("pid=2", "pid=1"), texte + ligne, "avant\naprès\n"):
                with self.assertRaises(ValueError):
                    operation(faux, op, "2")

    def test_msi_par_cycle(self):
        a = ["e1000e_irq_msi_notify MSI notify 0x1"]
        attribution("multi-msi", a, 4, 3, [])
        attribution("multi-msi", a, 2, 2, [])
        for annonces, n in [(a, 0), (a, 5), ([], 1), (["MSI-X"], 3)]:
            with self.assertRaises(ValueError):
                attribution("multi-msi", annonces, 4, n, [])

    def test_msix_strict(self):
        a = ["e1000e_irq_msix_notify_vec MSI-X notify vector 0x0"] * 2
        d = [("400000", "2"), ("100000", "4")]
        attribution("multi-msix", a, 4, 4, d)
        for args in [(a, 4, 3, d), (a, 5, 4, d), (a, 4, 4, d[::-1]),
                     (a, 4, 4, d[:1]), (a[:1], 4, 4, d)]:
            with self.assertRaises(ValueError):
                attribution("multi-msix", *args)

    def test_routes_et_intercycle(self):
        r = dict(index=6, vecteur=0x56, destination=0)
        nic = route(r)
        voisin = route(dict(index=5, vecteur=0x51, destination=0))
        self.assertEqual(intervalle(voisin+b"\n"+nic+b"\n", voisin, nic), ([], 1))
        for cle in r:
            with self.assertRaises(ValueError):
                intervalle(route(dict(r, **{cle: 1}))+b"\n", voisin, nic)
        for trace in (nic+b"\n", b"e1000e_irq_msi_notify MSI notify 0x1\n", voisin):
            with self.assertRaises(ValueError):
                intervalle(trace, voisin)

    def test_origine_hors_session(self):
        tables = dict(sid=56, contexte=56, vecteur=86, routes=1, eim=False)
        ligne = route(dict(index=5, destination=0, vecteur=86))
        trace = b"e1000e_irq_msi_notify MSI notify 0x4\n"+ligne+b"\n"
        hors_session(tables, trace)
        for t, journal in [(dict(tables, sid=64), trace), (tables, trace.replace(b"0x4\n", b"0x1\n")),
                           (tables, trace+ligne.replace(b"4056", b"4051")+b"\n")]:
            with self.assertRaises(ValueError):
                hors_session(t, journal)

    @patch("relire_retrait.PROFIL", "irq82574")
    def test_gel_et_restitution(self):
        ouvert, gel = 1 << 63, 1 << 62
        mots = [3, 3, ouvert+3, gel+7, 7, 7]
        self.assertEqual(compteur(mots, 3, 4)["gel"], 7)
        for i, v in [(0, 2), (1, 4), (2, 3), (3, gel+5), (3, gel+8),
                     (3, gel+(1 << 61)+7), (4, 8), (5, 8)]:
            with self.assertRaises(ValueError):
                compteur(mots[:i]+[v]+mots[i+1:], 3, 4)

    def test_sceau_par_implantation(self):
        ouvert, gel, sceau = 4 << 61, 2 << 61, 6 << 61
        premier = [0, 0, ouvert, gel, sceau, sceau]
        dernier = (1 << 61) - 1
        reprise = [sceau+dernier-1]*2 + [ouvert+dernier, gel+dernier] + [sceau+dernier]*2
        ancien = [0, 0, ouvert, gel, 0, 0]
        for selection in ("irq82574-vitesses", "irq82574-renegociation", "irq82574-observation"):
            with self.subTest(profil=selection), patch("relire_retrait.PROFIL", selection):
                self.assertEqual(compteur(premier, 0, 0)["sortie"], 0)
                self.assertEqual(compteur(reprise, 1, 1, cycle=1)["sortie"], dernier)
                with self.assertRaisesRegex(ValueError, "Suivi IRQ"):
                    compteur(ancien, 0, 0)
        with patch("relire_retrait.PROFIL", "irq82574-prise"):
            self.assertEqual(compteur(premier, 0, 0)["sortie"], 0)
            self.assertEqual(compteur(reprise, 1, 1, cycle=1)["sortie"], dernier)
            for mots, i in [(ancien, 0), (premier, 1), (reprise, 0),
                            ([sceau]*2 + premier[2:], 0),
                            (premier[:4] + [7 << 61]*2, 0),
                            (premier[:4] + [sceau+1]*2, 0),
                            (premier[:5] + [0], 0)]:
                with self.assertRaisesRegex(ValueError, "Suivi IRQ"):
                    compteur(mots, 0, 0, cycle=i)
        with patch("relire_retrait.PROFIL", "irq82574"):
            self.assertEqual(compteur(ancien, 0, 0)["sortie"], 0)
            with self.assertRaisesRegex(ValueError, "Suivi IRQ"):
                compteur(premier, 0, 0)

    def test_retours(self):
        tables = dict(domaines={"64": {}}, routes={"64": {}})
        etapes = [dict(pc=pc, etape=nom, cs=35, rax=val, operation=4, taille=128,
                       commande=4 if nom == "appel" else 0, tables=tables)
                  for (pc, nom), val in zip(POINTS.items(), (65536+64, 0, 65536+64, 10))]
        appels(etapes, tables)
        for i, k, v in [(0, "operation", 2), (1, "taille", 127), (1, "rax", 10),
                        (2, "cs", 8), (2, "rax", 0), (3, "rax", 0), (3, "rax", 5),
                        (3, "commande", 4), (3, "tables", {})]:
            faux = copy.deepcopy(etapes)
            faux[i][k] = v
            with self.subTest(i=i, k=k, v=v), self.assertRaises(ValueError):
                appels(faux, tables)

    def test_prefixes(self):
        data = dict.fromkeys(TRACES, b"ab")
        a, b = [dict(traces={n: [len(v), empreinte(v)] for n in TRACES}) for v in (b"a", b"ab")]
        self.assertEqual(list(prefixes([a, b], data))[-1], data)
        with self.assertRaises(ValueError):
            list(prefixes([b, a], data))
        with self.assertRaises(ValueError):
            list(prefixes([a], dict(data, **{"serie.log": b"xb"})))


def contre_epreuves(root):
    # Modifier uniquement des copies en mémoire après validation du jeu complet.
    cas = {c["profil"]: c for c in campagne(root)["cas"]}
    mesure = cas["multi-msi"]["cycles"][0]["suivi"] is not None
    for mode, chemin, valeur, motif in (
        ("multi-msi", "ordre/9/suivi_irq", -1, "Suivi IRQ" if mesure else "Couverture"),
        ("multi-msi", "ordre/7/rax", 0, "REVOKED"),
        ("multi-msix", "ordre/6/operation", 3, "PORTAL"),
        ("multi-msix", "ordre/15/cs", 8, "Ring 3"),
        ("multi-msi", "ordre/7/etape", "retour", "Ordre des deux cycles"),
        ("multi-msix", "ordre/7/tables/routes", {}, "voisin divergent"),
        ("multi-msi", "ordre/11/anneaux/emis", "00"*60, "DMA TX"),
        ("multi-msi", "ordre/3/traces/serie.log/1", "0"*64, "Préfixe"),
        ("multi-msi", "jalons/1/tables/routes/56/index", 200, "IRQ non attribuée"),
        ("multi-msix", "ordre/6/commande", 4, "Bus master"),
        ("multi-piloteperdu", "jalons/1/tables/routes/56/destination", 1, "Route du pilote"),
        ("multi-faute", "jalons/3/tables/domaines/56/cadres", [], "quarantaine"),
        ("multi-piloteperdu", "reemplois", [{}], "quarantaine"),
    ):
        if mode not in cas:
            continue
        run = root / mode
        o = lire(run / "controle.json")["ovmf"]
        fichiers = {n: (run / n).read_bytes() for n in TRACES}
        modifier(o, chemin, valeur)
        try:
            vues = list(prefixes(o["ordre"], fichiers))
            if mode in ("multi-msi", "multi-msix"):
                nominal(mode, o, vues, fichiers, mesure)
            else:
                panne(mode, o, vues, fichiers)
        except ValueError as exc:
            if motif not in str(exc):
                raise
            print(mode, chemin, exc)
        else:
            raise AssertionError((mode, chemin))


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--preuves":
        contre_epreuves(Path(sys.argv[2]))
    else:
        unittest.main()
