# SPDX-License-Identifier: MIT
"""Contre-épreuves du lecteur automatique sur copies en mémoire des séries Q35."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import unittest

from lire_auto_oem import ESSAIS, meilleur
from oem_avis_q35 import AUTOMATIQUES, CAS, relire, selection


class Cuivre(unittest.TestCase):
    def test_selection_explicite(self):
        self.assertEqual(selection([]), CAS)
        self.assertEqual(set(AUTOMATIQUES), set(ESSAIS))
        self.assertEqual(selection(["auto-cent-alx"]), ["auto-cent-alx"])
        for cas in (["auto-cent-tgp"]*2, ["auto-cent-tgp", "trames-tgp"],
                    ["auto-dix-inconnu"], ["auto-2500-alx"]):
            self.assertRaises(ValueError, selection, cas)

    def test_meilleur_commun(self):
        # Priorité 1000 plein, 100 plein, puis 10 plein si le semi-duplex
        # 100 ne l'emporte pas. L'absence de mode autorisé reste un refus.
        for pair, distant, resultat in ((0x41e1, 0x3800, 1000), (0x4141, 0, 100),
                                       (0x4041, 0, 10), (0x40c1, 0, None),
                                       (0x4021, 0, None), (0x4001, 0, None)):
            self.assertEqual(meilleur(0x1e1, pair, 0x200, distant), resultat)
        for mots in ((0x141, 0x4141, 0x200, 0), (0x1e1, 0x4141, 0, 0),
                     (0x1e1, 0x4141, 0x200, 0x800), (0x1e1, 0x141, 0x200, 0),
                     (0x1e1, 0x4141, 0x200, 0xb800)):
            self.assertRaises(ValueError, meilleur, *mots)


def rejets(texte, cas):
    bilan = relire(texte, cas, lien_requis=True)

    def refuser(copie, objet, nom=cas):
        try:
            relire(copie, nom, lien_requis=True)
        except ValueError:
            return
        raise AssertionError((cas, objet, "altération acceptée"))

    # Chaque observation du protocole est nécessaire, unique et à sa place.
    lignes = texte.splitlines()
    rangs = [i for i, l in enumerate(lignes)
             if l.startswith(("AUTO ", "OEM ", "LIEN ", "PROC pid=", "SMP arret "))]
    nombre = 0
    for i in rangs:
        refuser("\n".join(lignes[:i] + lignes[i+1:]), ("omission", i))
        refuser("\n".join(lignes[:i+1] + lignes[i:]), ("doublon", i))
        nombre += 2
    for i, j in zip(rangs, rangs[1:]):
        if lignes[i] != lignes[j]:
            lignes[i], lignes[j] = lignes[j], lignes[i]
            refuser("\n".join(lignes), ("ordre", i, j))
            lignes[i], lignes[j] = lignes[j], lignes[i]
            nombre += 1

    # Altérer les valeurs en gardant la structure et le nombre d'événements.
    champs = 0
    for i in rangs:
        ligne = lignes[i]
        if ligne.startswith(("AUTO offre ", "AUTO relecture ")):
            debut = ligne.index("mots=[") + len("mots=[")
            for mot in re.finditer("[0-9a-f]+", ligne[debut:]):
                x, y = debut + mot.start(), debut + mot.end()
                lignes[i] = ligne[:x] + f"{int(mot[0], 16)^1:x}" + ligne[y:]
                refuser("\n".join(lignes), ("image", i, x))
                champs += 1
        # Les adresses de cadres et PC dépendent du démarrage. Aucun oracle
        # ne leur attribue une valeur exacte hors des pièces observées.
        for m in re.finditer(r"\b(?:pid|inc|incarnation|epoque|source|canal|titulaire|fil|ancien|did|cas|"
                             r"n|tete|fin|suivant|unite|premier|dernier|offset|w1c|courant|bmsr|"
                             r"id|pair|distant|mbits|resolution|masque|depot|relu|"
                             r"cause|op|rang|index|deposes|utile|observes|empreinte|prises|pages|tables|"
                             r"seq|retour|envois|recus|reveils|tx|rx|voisin|rendu|attente|attentes|"
                             r"contexte|route|bits|octets_exacts|octets|programmation|sortie|"
                             r"duplex|valide|deja_ferme|bloque_pret|pret|avis_perime|reception)"
                             r"=([0-9a-f]+|true|false|refuse|vide)\b", ligne):
            x, y = m.span(1)
            remplace = {"true": "false", "false": "true", "refuse": "accepte", "vide": "pleine"}
            valeur = remplace.get(m[1], "0" if m[1] != "0" else "1")
            lignes[i] = ligne[:x] + valeur + ligne[y:]
            refuser("\n".join(lignes), ("champ", i, m[0]))
            champs += 1
        if "comptes=[" in ligne:
            debut = ligne.index("comptes=[") + len("comptes=[")
            for m in re.finditer("[0-9]+", ligne[debut:].partition("]")[0]):
                x, y = debut + m.start(), debut + m.end()
                lignes[i] = ligne[:x] + str(int(m[0]) + 1) + ligne[y:]
                refuser("\n".join(lignes), ("compte", i, x))
                champs += 1
        lignes[i] = ligne
    famille = bilan["famille"]
    for nom in ("trames-" + famille, "auto-cent-" + famille, "auto-dix-" + famille):
        if nom != cas:
            refuser(texte, "scénario", nom)
    return dict(chronologie=nombre, champs=champs, baux=len(bilan["baux"]))


def campagne(racine, demandes):
    cas = selection(demandes or [f"{p}-{f}" for p in ESSAIS for f in ("tgp", "alx")])
    if not all(nom.startswith("auto-") for nom in cas):
        raise ValueError("Séries automatiques exclusivement")
    resultats = {}
    for nom in cas:
        brut = (racine / nom / "serie.log").read_bytes()
        resultats[nom] = dict(sha256=sha256(brut).hexdigest(),
                              **rejets(brut.decode(errors="replace").replace("\r", ""), nom))
    return resultats


if __name__ == "__main__":
    if len(sys.argv) == 1:
        unittest.main()
    else:
        print(json.dumps(campagne(Path(sys.argv[1]), sys.argv[2:]), indent=2, sort_keys=True))
