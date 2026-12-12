# SPDX-License-Identifier: MIT
"""Tests du pair RX autonome et mutations hors ligne des séries Q35."""
import hashlib
import json
from pathlib import Path
import re
import sys
import unittest

from lire_autonome_oem import (
    AUTONOMES, BORNES, ESSAIS, PREFIXES, PRESSION, descripteur,
    relire, session, source, traces, trajet,
)
from oem_avis_q35 import INITIAL, verifier


class Datagrammes(unittest.TestCase):
    def test_arrivees(self):
        for cas, tx, rx in ((1, 513, 514), (2, 26, 21), (3, 26, 22), (4, 0, 0), (5, 26, 21)):
            flux = trajet(cas)
            self.assertEqual([t.rang for t in flux if not t.sens], list(range(1, tx+1)))
            self.assertEqual([t.rang for t in flux if t.sens], list(range(1, rx+1)))
        nombres = [0, 0]
        arrivees = []
        for t in trajet(1):
            if t.numero:
                self.assertEqual((t.sens, t.source, t.numero), (1, 0, len(arrivees)+1))
                arrivees.append((t.rang, nombres[0], len(t.f)))
            else:
                self.assertEqual(t.source, nombres[0] + int(not t.sens))
            nombres[t.sens] += 1
        self.assertEqual(arrivees, list(zip((1, 22, 23, 24, 26, 27, 28), (0, 26, 26, 26, 27, 27, 27), AUTONOMES)))

    def test_deux_tours(self):
        for famille in ("tgp", "alx"):
            for d in (0, 1):
                par_rang = {t.rang: t for t, *_ in traces(famille, 1) if t.sens == d}
                self.assertEqual([par_rang[i].index for i in BORNES], [254, 255, 0]*2)
                for i in (257, 513):
                    self.assertNotEqual(par_rang[i].f, par_rang[i-256].f)
                # Même position et même longueur peuvent redonner le même
                # descripteur, sans que les données ni le rang coïncident.
                mot = lambda k: descripteur(famille, bool(d), par_rang[k].index, len(par_rang[k].f))
                self.assertEqual(mot(257), mot(513))
        self.assertEqual(descripteur("alx", True, 255, 1514).hex(), "0000f10f0000000000000000ee050080")
        self.assertRaises(ValueError, descripteur, "tgp", False, 256, 96)

    def test_fragments_et_bilans(self):
        long = (513, 514, 45948, 47958, 0xb58cc45a31ec806b, 0x2c0404a0d0b7eb6c)
        court = (26, 21, 2698, 3844, 0x947150a358daf691, 0x1c030b71433c3e76)
        self.assertEqual(session(1), ((*long, 2), [1, 707, 729, 0, 0, 0, 514, 514, 8, 1]))
        self.assertEqual(session(2), ((*court, 3), [2, 38, 48, 1, 342, 1, 21, 21, 8, 1]))
        self.assertEqual(session(3), ((*court, 3), [3, 37, 49, 2, 97, 1, 22, 21, 8, 1]))
        self.assertEqual(session(4), ((0, 0, 0, 0, INITIAL, INITIAL, 3), [4, 0, 0, 3, 0, 0, 0, 0, 8, 1]))
        self.assertEqual(session(5), ((*court, 2), [5, 37, 48, 0, 0, 0, 21, 21, 8, 1]))


def pair_hote(fichier):
    """Sortie séquentielle du test Rust, avec --test-threads=1 --nocapture."""
    texte = fichier.read_text()
    resultat = {}
    for nom, scenario in (("court", 5), ("long", 1)):
        cle = "test pair_novanet::tests::autonome_" + nom + " ... "
        verifier(texte.count(cle) == 1, ("Test absent ou répété", nom))
        bloc = texte.partition(cle)[2].partition("test pair_novanet::tests::")[0]
        lignes = re.findall(r"NOVA .*", bloc)
        attendues = []
        tx = 0
        for t in trajet(scenario):
            if t.numero:
                attendues.append(source(t, tx))
                if t.numero == 1 and scenario == 1:
                    attendues.append(PRESSION)
            attendues.append(t.trace)
            tx += int(not t.sens)
        verifier(lignes == attendues, ("Dialogue hôte", str(fichier), nom))
        resultat[nom] = len(trajet(scenario))
    return dict(**resultat, sha256=hashlib.sha256(fichier.read_bytes()).hexdigest())


def inverser(s, i):
    return s[:i] + f"{int(s[i],16)^1:x}" + s[i+1:]


def rejets(texte, cas):
    bilan = relire(texte, cas)
    lignes = [l for l in texte.splitlines() if l.startswith(PREFIXES)]
    nombres = dict(ordre=0, octets=0, champs=0, fragments=0, soldes=0)

    def refuser(i, modif, type_erreur, nombre=1):
        resultat = "\n".join(lignes[:i] + modif + lignes[i+nombre:])
        try:
            relire(resultat, cas)
        except ValueError:
            nombres[type_erreur] += 1
            return
        raise AssertionError((cas, i, type_erreur, "Altération acceptée", modif))

    vus = set()
    for i, ligne in enumerate(lignes):
        forme = ligne.partition("=")[0]
        if forme not in vus:
            vus.add(forme)
            refuser(i, [], "ordre")
            refuser(i, [ligne, ligne], "ordre")
        m = re.fullmatch(r"NOVA (pair|descripteur|remise) (rx|tx)=(\d+) .* (?:mot|octets)=([0-9a-f]+)", ligne)
        if m and int(m[3]) in (*BORNES, 1, 22, 23, 24, 25, 26, 27, 28, 514):
            refuser(i, [inverser(ligne, m.end(4)-1)], "octets")
            if m[1] == "remise" and int(m[3]) in (1, 22, 257, 513):
                # La récolte du courtier doit précéder la copie complète.
                refuser(i-1, [ligne, lignes[i-1]], "ordre", 2)
        m = re.fullmatch(r"NOVA fragments role=\w+ pid=\d+ valeurs=\[([\d, ]+)\]", ligne)
        if m:
            # La trace contient les marques consolidées des deux processus.
            # L'injection sur un fragment individuel relève des tests de Canal.
            valeurs = list(map(int, m[1].split(", ")))
            for j in (1, 2, 3, 4, 5, 6, 7, 8, 9):
                for delta in ((-1, 1) if j in (1, 2) else (1,)):
                    v = valeurs.copy()
                    v[j] += delta
                    refuser(i, [ligne[:m.start(1)-1] + str(v)], "fragments")
        if "comptes=[" in ligne and ("op=4 " in ligne or ligne.startswith("OEM collecte")):
            j = ligne.index("comptes=[") + len("comptes=[")
            valeurs = list(re.finditer(r"\d+", ligne[j:].partition("]")[0]))
            k = 5 if "rx=true" in ligne or ligne.startswith("OEM collecte") else 2
            if int(valeurs[k][0]) in (0, 1, 21, 22, 26, 257, 513, 514):
                refuser(i, [inverser(ligne, j+valeurs[k].end()-1)], "soldes")
        for champ in re.finditer(
                r"\b(?:inc|ancien|pilote|client|bps|fnv_tx|fnv_rx|source|longueur|cause|w1c|"
                r"masque|retour|annule|attentes|pages|seq|tx|rx|rang|charge|refuse|bloque|pret)=([0-9a-f]+)\b", ligne):
            cle = (forme, champ[0].partition("=")[0])
            if cle not in vus:
                vus.add(cle)
                refuser(i, [inverser(ligne, champ.end(1)-1)], "champs")
        if ligne.startswith("OEM bilan "):
            refuser(i, [ligne.replace("voisin=true", "voisin=false")], "champs")
            refuser(i, [ligne.partition("rendu=")[0] + "rendu=" + str(ligne.endswith("false")).lower()], "champs")
    return dict(**nombres, baux=len(bilan["baux"]))


def campagne(racine, demandes):
    possibles = [f"{p}-{f}" for p in ESSAIS for f in ("tgp", "alx")]
    cas = demandes or possibles
    verifier(set(cas) <= set(possibles) and len(set(cas)) == len(cas), "Sélection RX autonome")
    resultats = {}
    for nom in cas:
        brut = (racine / nom / "serie.log").read_bytes()
        resultats[nom] = dict(sha256=hashlib.sha256(brut).hexdigest(),
                              **rejets(brut.decode(errors="replace").replace("\r", ""), nom))
    return resultats


if __name__ == "__main__":
    if len(sys.argv) == 1:
        unittest.main()
    elif sys.argv[1] == "--pair":
        verifier(len(sys.argv) > 2, "Série du pair manquante")
        print(json.dumps({f: pair_hote(Path(f)) for f in sys.argv[2:]}, indent=2))
    else:
        print(json.dumps(campagne(Path(sys.argv[1]), sys.argv[2:]), indent=2, sort_keys=True))
