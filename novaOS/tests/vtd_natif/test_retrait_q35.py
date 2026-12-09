# SPDX-License-Identifier: MIT
"""Régressions locales et contre-épreuves facultatives sur journaux privés."""
import copy
import sys
import unittest
from pathlib import Path

from observer_retrait import POINTS, TRACES, empreinte
from relire_retrait import appels, campagne, lire, nominal, panne, prefixes


class Lecture(unittest.TestCase):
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
    campagne(root)
    for mode, chemin, valeur, motif in (
        ("multi-msi", "ordre/7/rax", 0, "REVOKED"),
        ("multi-msix", "ordre/6/operation", 3, "PORTAL"),
        ("multi-msix", "ordre/15/cs", 8, "Ring 3"),
        ("multi-msi", "ordre/7/etape", "retour", "Ordre des deux cycles"),
        ("multi-msix", "ordre/7/tables/routes", {}, "voisin divergent"),
        ("multi-msi", "ordre/11/anneaux/emis", "00"*60, "DMA TX"),
        ("multi-msi", "ordre/3/traces/serie.log/1", "0"*64, "Préfixe"),
        ("multi-faute", "jalons/3/tables/domaines/56/cadres", [], "quarantaine"),
        ("multi-piloteperdu", "reemplois", [{}], "quarantaine"),
    ):
        run = root / mode
        o = lire(run / "controle.json")["ovmf"]
        fichiers = {n: (run / n).read_bytes() for n in TRACES}
        cible = o
        *parents, cle = [int(x) if x.isdigit() else x for x in chemin.split("/")]
        for k in parents:
            cible = cible[k]
        cible[cle] = valeur
        try:
            vues = list(prefixes(o["ordre"], fichiers))
            if mode in ("multi-msi", "multi-msix"):
                nominal(mode, o, vues, fichiers)
            else:
                panne(mode, o, vues)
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
