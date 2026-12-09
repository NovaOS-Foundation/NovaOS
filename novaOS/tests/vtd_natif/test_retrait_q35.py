# SPDX-License-Identifier: MIT
"""Régressions locales et contre-épreuves facultatives sur journaux privés."""
import copy
import sys
import unittest
from pathlib import Path

from observer_retrait import POINTS, TRACES, empreinte
from relire_retrait import appels, campagne, lire, nominal, operation, panne, prefixes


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
        ("multi-msi", "jalons/1/tables/routes/56/index", 200, "IRQ non attribuée"),
        ("multi-msix", "ordre/6/commande", 4, "Bus master"),
        ("multi-faute", "jalons/3/tables/domaines/56/cadres", [], "quarantaine"),
        ("multi-piloteperdu", "reemplois", [{}], "quarantaine"),
    ):
        run = root / mode
        o = lire(run / "controle.json")["ovmf"]
        fichiers = {n: (run / n).read_bytes() for n in TRACES}
        modifier(o, chemin, valeur)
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
