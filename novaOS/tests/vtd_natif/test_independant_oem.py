# SPDX-License-Identifier: MIT
"""Contre-épreuves du lecteur d'observations OEM, toujours hors ligne."""
import hashlib
import json
from pathlib import Path
import re
import sys
import unittest

from lire_independant_oem import (
    BORNES, ESSAIS, PREFIXES, dialogue, fin, observations, relire, source,
)
from oem_avis_q35 import INITIAL, verifier


SERIES = {
    # TX/RX, octets au client, nombre de fragments et FNV avec longueur.
    "obs-rx": (0, 1, [0, 1514], [0, 16], [INITIAL, 0x8da2593461fd5779]),
    "obs-court": (26, 21, [2698, 3844], [37, 48], [0x947150a358daf691, 0x1c030b71433c3e76]),
    "obs-mini": (31, 27, [3155, 4398], [44, 57], [0xf62552f10480581a, 0xdaf9bd749549bc4f]),
    "obs-asym": (257, 258, [23228, 25238], [355, 377], [0x2d533f40e3fafcc0, 0xf084dd5c520d9e2b]),
    "obs-long": (513, 514, [45948, 47958], [707, 729], [0xb58cc45a31ec806b, 0x2c0404a0d0b7eb6c]),
}


class Verification(unittest.TestCase):
    def test_comptes(self):
        for profil, (tx, rx, *attendus) in SERIES.items():
            for famille in ("alx", "tgp"):
                flux, *statistiques = observations(ESSAIS[profil], famille)
                self.assertEqual(statistiques, attendus)
                for d, n in enumerate((tx, rx)):
                    self.assertEqual([t.rang for t, *_ in flux if t.sens == d], list(range(1, n+1)))
                silences = [t.rang for t, *_ in flux if not t.sens and t.reponse == 0]
                self.assertEqual(silences, [6, 8, 12, 18, 20, 24] if tx else [])
        self.assertEqual(dialogue(ESSAIS["obs-due"]), ())

    def test_mesures_de_fin(self):
        flux = dialogue(ESSAIS["obs-long"])
        rx1, tx1 = flux[:2]
        self.assertEqual(fin("tgp", tx1), (
            "OBS fin incarnation=1 rx=false rang=1 index=0 mot=00001000000000005601000b01000000 "
            "rfd=0000000000000000 cons=None n=342 cause=00000001", 1))
        self.assertEqual(fin("alx", rx1), (
            "OBS fin incarnation=1 rx=true rang=1 index=0 mot=000001000000000000000000ee050080 "
            "rfd=0000000000200000 cons=None n=1514 cause=00010000", 0x10000))
        self.assertIn("mot=000000000000000003000000ea050000", fin("tgp", rx1)[0])
        self.assertIn("mot=56010000000000800000100000000000", fin("alx", tx1)[0])

    def test_tours(self):
        flux = dialogue(ESSAIS["obs-long"])
        for d in (0, 1):
            t = {f.rang: f for f in flux if f.sens == d}
            self.assertEqual([t[r].index for r in BORNES], [254, 255, 0]*2)
            tailles = [104, 95, 96] if d else [95, 96, 97]
            self.assertEqual([len(t[r].f) for r in BORNES], tailles*2)
            self.assertNotEqual(t[257].f, t[513].f)
        for t in flux:
            if not t.sens and t.rang in BORNES:
                self.assertIn(f"cons=Some({(t.index+1) % 256})", fin("alx", t)[0])


def pair_hote(fichier):
    """Cinq parcours successifs du même exécutable Rust, sorties non filtrées."""
    brut = fichier.read_bytes()
    texte = brut.decode()
    cle = "test pair_novanet::tests::variations_sur_le_meme_binaire ... "
    verifier(texte.count(cle) == 1, "Témoin absent ou dupliqué")
    extrait = texte.partition(cle)[2].partition("\ntest ")[0]
    lignes = iter(re.findall(r"NOVA .*", extrait))
    for nom in SERIES:
        tx = 0
        for t in dialogue(ESSAIS[nom]):
            if t.numero:
                verifier(next(lignes, None) == source(t, tx), (nom, "offre", t.numero))
            verifier(next(lignes, None) == t.trace, (nom, "trame", t.sens, t.rang))
            tx += int(not t.sens)
    verifier(next(lignes, None) is None and extrait.rstrip().endswith("ok"), "Sortie du test des variations")
    return dict(trames={nom: tx+rx for nom, (tx, rx, *_) in SERIES.items()},
                sha256=hashlib.sha256(brut).hexdigest())


def inverser(s, i):
    return s[:i] + f"{int(s[i],16)^1:x}" + s[i+1:]


def rejets(texte, cas, precedent_tx=()):
    bilan = relire(texte, cas)
    lignes = [l for l in texte.splitlines() if l.startswith(PREFIXES)]
    nombres = dict(ordre=0, octets=0, attribution=0, soldes=0, fins=0, retrait=0)

    def refuser(i, modif, nature, nombre=1):
        resultat = "\n".join(lignes[:i] + modif + lignes[i+nombre:])
        try:
            relire(resultat, cas)
        except ValueError:
            nombres[nature] += 1
            return
        raise AssertionError((cas, i, nature, "Altération acceptée", modif))

    if precedent_tx:
        # Introduire une séquence complète de dépôt/récolte/solde TX du
        # même pilote de la série courte dans le parcours RX seul.
        i = next(i for i, l in enumerate(lignes) if l.startswith("OBS controle "))
        refuser(i, list(precedent_tx), "soldes", 0)
    vus = set()
    for i, ligne in enumerate(lignes):
        if ligne.startswith("NOVA bilan role=client ") and any(
                "op=8 rx=false issue=Conserve" in l for l in lignes[:i]):
            # 4368a0e5 : sortie 12 avant le rendez-vous des deux bilans.
            refuser(i, [], "retrait")
            refuser(i, ["PROC pid=1 niveau=Ring3 pc=0x1011231 sortie=12"], "retrait")
        forme = ligne.partition("=")[0]
        if forme not in vus:
            vus.add(forme)
            refuser(i, [], "ordre")
            refuser(i, [ligne, ligne], "ordre")
        m = re.fullmatch(r"NOVA (pair|descripteur|remise) (rx|tx)=(\d+) .* (?:mot|octets)=([0-9a-f]+)", ligne)
        if m and int(m[3]) in (*BORNES, 1, 22, 27, 514):
            refuser(i, [inverser(ligne, m.end(4)-1)], "octets")
            if m[1] == "remise" and int(m[3]) in (1, 22, 513):
                refuser(i-1, [ligne, lignes[i-1]], "ordre", 2)
        if ligne.startswith("OBS fin "):
            rang = int(re.search(r"\brang=(\d+)", ligne)[1])
            if rang in (1, 22, 256, 257, 512, 513):
                refuser(i, [], "fins")
                sens = "false" if " rx=true " in ligne else "true"
                refuser(i, [re.sub(r"rx=\w+", "rx="+sens, ligne)], "fins")
                for champ in ("mot", "rfd", "cause", "incarnation", "index", "n"):
                    j = re.search(rf"\b{champ}=([0-9a-f]+)", ligne)
                    # Le DD TX TGP réside dans l'octet 12, ALX RX
                    # encode la longueur avec FCS à ce même décalage.
                    pos = j.start(1)+25 if champ == "mot" else j.end(1)-1
                    refuser(i, [inverser(ligne, pos)], "fins")
                altere = "Some(0)" if "cons=None" in ligne else "None"
                refuser(i, [re.sub(r"cons=\S+", "cons="+altere, ligne)], "fins")
                if rang >= 257:
                    refuser(i, [ligne.replace(f"rang={rang}", f"rang={rang-256}")], "fins")
        if "comptes=[" in ligne and ("op=4 " in ligne or ligne.startswith("OEM collecte")):
            j = ligne.index("comptes=[") + len("comptes=[")
            valeurs = list(re.finditer(r"\d+", ligne[j:].partition("]")[0]))
            k = 5 if "rx=true" in ligne or ligne.startswith("OEM collecte") else 2
            if int(valeurs[k][0]) in (0, 1, 21, 22, 27, 257, 513, 514):
                refuser(i, [inverser(ligne, j+valeurs[k].end()-1)], "soldes")
        for champ in re.finditer(
                r"\b(?:inc|ancien|pilote|client|bps|fnv_tx|fnv_rx|source|longueur|cause|w1c|"
                r"masque|retour|attentes|pages|seq|tx|rx|rang|charge|refuse|bloque|pret)=([0-9a-f]+)\b", ligne):
            cle = (forme, champ[0].partition("=")[0])
            if cle not in vus:
                vus.add(cle)
                refuser(i, [inverser(ligne, champ.end(1)-1)], "attribution")
        if ligne.startswith(("OBS controle ", "NOVA fragments ")):
            for groupe in re.finditer(r"\[([0-9, ]+)\]", ligne):
                for valeur in re.finditer(r"\d+", groupe[1]):
                    refuser(i, [inverser(ligne, groupe.start(1) + valeur.end()-1)], "soldes")
        if ligne.startswith("OBS injection="):
            refuser(i, [ligne+"-etrangere"], "retrait")
        if ligne.startswith("OBS retrait "):
            refuser(i, [ligne.replace("purges=2", "purges=1")], "retrait")
        if ligne.startswith("OEM bilan "):
            refuser(i, [ligne.replace("voisin=true", "voisin=false")], "retrait")
            refuser(i, [ligne.partition("rendu=")[0] + "rendu=" + str(ligne.endswith("false")).lower()], "retrait")
            refuser(i, [ligne.partition("index=")[0] + "index=None contexte=false route=false seq=0"], "retrait")
    return dict(**nombres, baux=len(bilan["baux"]))


def campagne(racine, demandes):
    possibles = [f"{p}-{f}" for p in ESSAIS for f in ("tgp", "alx")]
    cas = demandes or possibles
    verifier(set(cas) <= set(possibles) and len(set(cas)) == len(cas), "Sélection observateur")
    resultats = {}
    for nom in cas:
        premier_tx = []
        if nom.startswith("obs-rx-"):
            court = nom.replace("obs-rx-", "obs-court-")
            if court in cas:
                court_texte = (racine / court / "serie.log").read_bytes().decode(errors="replace").replace("\r", "")
                relire(court_texte, court)
                debut = court_texte.index("NOVA descripteur tx=1 ")
                fin = court_texte.index("NOVA pair rx=2 ", debut)
                premier_tx = [l for l in court_texte[debut:fin].splitlines() if l.startswith(PREFIXES)]
                verifier(any("op=4 rx=false issue=Maintenu" in l for l in premier_tx), "Solde TX témoin")
        brut = (racine / nom / "serie.log").read_bytes()
        resultats[nom] = dict(sha256=hashlib.sha256(brut).hexdigest(),
                              **rejets(brut.decode(errors="replace").replace("\r", ""), nom, premier_tx))
    return resultats


if __name__ == "__main__":
    if len(sys.argv) == 1:
        unittest.main()
    elif sys.argv[1] == "--pair":
        verifier(len(sys.argv) > 2, "Série du pair manquante")
        print(json.dumps({f: pair_hote(Path(f)) for f in sys.argv[2:]}, indent=2))
    else:
        print(json.dumps(campagne(Path(sys.argv[1]), sys.argv[2:]), indent=2, sort_keys=True))
