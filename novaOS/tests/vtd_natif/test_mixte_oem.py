# SPDX-License-Identifier: MIT
"""Contre-épreuves et comparaison des résultats NovaNet aux causes séparées."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
import unittest

import lire_independant_oem as historique
from lire_mixte_oem import Chronologie, ESSAIS, PREFIXES, relire
from oem_avis_q35 import verifier
from test_independant_oem import inverser


def charger(racine, cas):
    brut = (racine / cas / "serie.log").read_bytes()
    return brut.decode(errors="replace").replace("\r", ""), hashlib.sha256(brut).hexdigest()


def comparer(texte, bilan, reference, temoin):
    """Les récoltes peuvent s'inverser. L'ordre dans chaque sens, lui, doit rester identique."""
    for sens in ("tx", "rx"):
        for etape in ("pair", "descripteur", "remise"):
            cle = f"NOVA {etape} {sens}="
            lignes = [l for l in texte.splitlines() if l.startswith(cle)]
            attendues = [l for l in reference.splitlines() if l.startswith(cle)]
            verifier(lignes and lignes == attendues, ("Différence avec captures séparées", cle))
    for cle in ("famille", "invalidations"):
        verifier(bilan[cle] == temoin[cle], ("Témoin étranger", cle))
    a, b = bilan["baux"][0], temoin["baux"][0]
    for cle in ("annonces", "resolution", "mac", "service", "comptes", "empreintes",
                "spontanees", "reveils", "rendu", "retenues"):
        verifier(a[cle] == b[cle], ("Différence avec captures séparées", cle))
    verifier(sorted(a["indices"]) == sorted(b["indices"]), "Retours d’indice différents")
    verifier(a["rendu"] and a["recus"] < b["recus"], "Pas de regroupement observé")


def exiger_refus(lecteur, texte, cas, raison):
    try:
        lecteur(texte, cas)
    except ValueError:
        return
    raise AssertionError((cas, "Altération acceptée", raison))


def rejets(texte, cas):
    lignes = [l for l in texte.splitlines() if l.startswith(PREFIXES)]
    bilan = {"ordre": 0, "capture": 0, "descripteur": 0, "octets": 0, "solde": 0, "sortie": 0}

    def refuser(i, modif, nature, n=1):
        resultat = "\n".join(lignes[:i] + modif + lignes[i+n:])
        exiger_refus(relire, resultat, cas, (i, nature, modif))
        bilan[nature] += 1

    for i, ligne in enumerate(lignes):
        if ligne.startswith("OEM intercale RAM "):
            refuser(i, [], "ordre")
            refuser(i, [ligne.replace("w1c=ffffffffffffffff", "w1c=18000")], "capture")
        if ligne.startswith("MIX "):
            # Ni une seconde lecture suivie d'un OR ni un bit apparu plus
            # tard ne remplacent les deux causes au premier prélèvement.
            refuser(i, [], "ordre")
            refuser(i, [ligne, ligne], "ordre")
            if i:
                refuser(i-1, [ligne, lignes[i-1]], "ordre", 2)
            for valeur in re.finditer(r"\b[0-9a-f]+\b", ligne):
                refuser(i, [inverser(ligne, valeur.end()-1)], "capture")
            if ligne.startswith("MIX capture "):
                alx = cas.endswith("-alx")
                tx, rx = ("00008000", "00010000") if alx else ("00000001", "00000080")
                separees = [re.sub(r"brut=\w+", f"brut={mot}", ligne) for mot in (tx, rx)]
                refuser(i, separees, "capture")
                if "rx=257 " in ligne or "tx=257 " in ligne:
                    refuser(i, [ligne.replace("=257 ", "=1 ")], "capture")
                if alx and "brut=00018000" in ligne:
                    refuser(i, [separees[0]], "capture")
                refuser(i, [re.sub(r"w1c=\S+", "w1c=Some(4294967295)", ligne)], "capture")
                refuser(i, [re.sub(r"residu=\S+", "residu=Some(4294967294)", ligne)], "capture")
        if ligne.startswith("OBS fin ") and re.search(r"\brang=(?:1|2|256|257|258) ", ligne):
            refuser(i, [], "descripteur")
            for champ in ("mot", "rfd", "cause", "incarnation", "index", "n"):
                valeur = re.search(rf"\b{champ}=([0-9a-f]+)", ligne)
                j = valeur.start(1)+25 if champ == "mot" else valeur.end(1)-1
                refuser(i, [inverser(ligne, j)], "descripteur")
            alt = "Some(0)" if "cons=None" in ligne else "None"
            refuser(i, [re.sub(r"cons=\S+", "cons="+alt, ligne)], "descripteur")
            if "rang=257 " in ligne:
                refuser(i, [ligne.replace("rang=257 ", "rang=1 ")], "descripteur")
        if re.match(r"NOVA (pair|descripteur|remise) (tx|rx)=(1|2|256|257|258) ", ligne):
            refuser(i, [inverser(ligne, len(ligne)-1)], "octets")
        if ligne.startswith(("OEM IPC envoi ", "OEM IPC recolte ", "OEM portal ")):
            if re.search(r"\brang=(?:1|2|256|257|258) ", ligne):
                refuser(i, [ligne, ligne], "solde")
                refuser(i, [ligne.replace("pid=", "pid=1")], "solde")
            if "op=4 " in ligne and "issue=Maintenu" in ligne:
                debut = ligne.index("comptes=[") + len("comptes=[")
                compte = list(re.finditer(r"\d+", ligne[debut:]))
                propre = 5 if "rx=true" in ligne else 2
                if int(compte[propre][0]) in (1, 2, 256, 257, 258):
                    for k in (2, 5):
                        refuser(i, [inverser(ligne, debut+compte[k].end()-1)], "solde")
        if ligne.startswith(("OBS retrait ", "OBS controle ", "OEM IPC purge ", "OEM causes RAM ",
                             "NOVA bilan ", "NOVA fragments ", "OEM bilan ", "OEM readmission ")):
            refuser(i, [], "sortie")
            refuser(i, [ligne, ligne], "sortie")
            if ligne.startswith("OEM bilan "):
                refuser(i, [ligne.replace("voisin=true", "voisin=false")], "sortie")
                autre = str(ligne.endswith("rendu=false")).lower()
                refuser(i, [ligne.partition("rendu=")[0] + "rendu=" + autre], "sortie")
            if ligne.startswith("OEM IPC purge "):
                for v in re.finditer(r"\b(?:envois|recus|bits|attentes)=\d+", ligne):
                    refuser(i, [inverser(ligne, v.end()-1)], "sortie")
    return bilan


def campagne(racine, temoins, demandes):
    possibles = [f"{p}-{f}" for p in ESSAIS for f in ("tgp", "alx")
                 if (p, f) != ("mix-intercale", "tgp")]
    cas = demandes or possibles
    verifier(set(cas) <= set(possibles) and len(set(cas)) == len(cas), "Sélection mixte")
    resultats = {}
    for nom in cas:
        texte, sha = charger(racine, nom)
        bilan = relire(texte, nom)
        scenario = ESSAIS[nom.rsplit("-", 1)[0]]
        comparaison = None
        if bilan["baux"][0]["captures"] and not scenario.incident:
            ancien = f"{scenario.temoin}-{bilan['famille']}"
            reference, origine = charger(temoins, ancien)
            temoin = historique.relire(reference, ancien)
            comparer(texte, bilan, reference, temoin)
            exiger_refus(historique.relire, texte, ancien, "Accepté par le lecteur historique")
            exiger_refus(relire, reference, nom, "Ancienne série comme capture commune")
            comparaison = dict(cas=ancien, sha256=origine)
        resultats[nom] = dict(sha256=sha, temoin=comparaison, rejets=rejets(texte, nom))
    return resultats


class Verification(unittest.TestCase):
    def test_origines(self):
        for famille in ("tgp", "alx"):
            flux, *_ = historique.observations(historique.ESSAIS["obs-asym"], famille)
            for x, y, n, m in ((1, 2, 342, 316), (256, 257, 96, 96), (257, 258, 97, 97)):
                i = next(i for i, ligne in enumerate(flux) if not ligne[0].sens and ligne[0].rang == x)
                tx, rx = flux[i][0], flux[i+1][0]
                self.assertEqual((tx.rang, rx.rang, rx.source), (x, y, x))
                self.assertEqual((len(tx.f), tx.reponse, len(rx.f)), (n, m, m))
                self.assertEqual((tx.index, rx.index), ((x-1) % 256, (y-1) % 256))
                self.assertEqual(flux[i][4] | flux[i+1][4], 0x81 if famille == "tgp" else 0x18000)

    def test_ordre(self):
        ordres = {(s.fin_rx, s.recolte_rx) for s in ESSAIS.values() if s.rangs == (1,) and not s.incident}
        self.assertEqual(ordres, {(False, False), (False, True), (True, False), (True, True)})

    def test_capture_brute(self):
        # Fragments de test du lecteur uniquement, indépendants d'une VM.
        p = historique.ESSAIS["obs-court"]
        for famille, brut, avant, w1c in (("tgp", "00000081", "None", "None"),
                                         ("alx", "00018000", "Some(98304)", "Some(98304)")):
            tx, rx = historique.observations(p, famille)[0][1:3]
            tete = f"MIX capture tx=1 rx=2 brut={brut} avant={avant} w1c={w1c} residu=Some(0) ok=1"
            fins = [re.sub(r"cause=\w+", f"cause={brut}", ligne[3]) for ligne in (tx, rx)]

            def verifier_capture(*lignes):
                c = Chronologie("\n".join(lignes), p)
                c.capture(tx, rx, famille)
                verifier(next(c.lignes, None) is None, "Fin rejouée")

            verifier_capture(tete, *fins)
            for autre in (tete.replace("rx=2", "rx=1"), tete.replace("brut="+brut, "brut=00000001"),
                          tete.replace("w1c="+w1c, "w1c=Some(4294967295)"),
                          tete.replace("residu=Some(0)", "residu=Some(1)")):
                self.assertRaises(ValueError, verifier_capture, autre, *fins)
            self.assertRaises(ValueError, verifier_capture, tete, fins[0], tete, fins[1])
            self.assertRaises(ValueError, verifier_capture, tete, fins[0], fins[0])
            self.assertRaises(ValueError, verifier_capture, tete, tx[3], rx[3])

    def test_refus_sans_origine(self):
        for texte in ("", "MIX profil cas=mix-tt-alx", "MIX profil cas=mix-tt-tgp\n"*2):
            exiger_refus(relire, texte, "mix-tt-tgp", "Marque de profil")
        exiger_refus(relire, "MIX profil cas=mix-rx-tgp\nMIX capture tx=1", "mix-rx-tgp", "Cas RX seul")


if __name__ == "__main__":
    if len(sys.argv) == 1:
        unittest.main()
    else:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("racine", type=Path)
        parser.add_argument("cas", nargs="*")
        parser.add_argument("--temoins", type=Path, required=True,
                            help="Répertoire contenant les séries obs-court et obs-asym des deux familles")
        args = parser.parse_args()
        print(json.dumps(campagne(args.racine, args.temoins, args.cas), indent=2, sort_keys=True))
