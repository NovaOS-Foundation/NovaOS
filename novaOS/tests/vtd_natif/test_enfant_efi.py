# SPDX-License-Identifier: MIT
"""Contrôler le lecteur de l'enfant PI/GCD et rejeter les traces altérées."""
import argparse
import json
from pathlib import Path
import re
import sys
import unittest

import lire_continuite_nvs as v2
from lire_enfant_efi import (CAS, MODES, Enfant, designation, evenements, exiger,
                             gestionnaire, lancement, relire, selection)
from test_remise_invitee import charger, sortie_acteur


def refuser(texte, cas, raison, memoire_mio=384, generation=None):
    try:
        relire(texte, cas, memoire_mio, generation)
    except ValueError:
        return
    raise AssertionError((cas, "Mutation acceptée", raison))


def rejets(texte, cas, memoire_mio=384):
    lignes = evenements(texte)
    initial = relire(texte, cas, memoire_mio)
    g = initial["generation"]
    exiger(relire("\n".join(lignes), cas, memoire_mio, g) == initial, "Filtrage incomplet")
    bilan = {}

    def refutation(nature, modifie, nom=cas):
        exiger(nom != cas or modifie != lignes, "Mutation vide")
        refuser("\n".join(modifie), nom, nature, memoire_mio, g)
        bilan[nature] = bilan.get(nature, 0) + 1

    def remplacer(i, apres, nature):
        refutation(nature, lignes[:i] + [apres] + lignes[i+1:])

    inverser = {"true": "false", "false": "true", "oui": "non", "non": "oui",
                "tgp": "alx", "alx": "tgp", "TGP": "ALX", "ALX": "TGP",
                "Ring3": "Ring0", "SEND": "RECEIVE", "ro-nx": "rw-nx",
                "temoin": "piece", "avant": "retour", "retour": "avant",
                "domaine": "titulaire", "titulaire": "domaine",
                "attribut": "type", "type": "trou", "trou": "attribut", "absente": "trou",
                "efi-labo": "noyau-ram", "refuse": "accepte", "refusee": "acceptee"}
    for i, ligne in enumerate(lignes):
        refutation("omission", lignes[:i] + lignes[i+1:])
        refutation("doublon", lignes[:i] + [ligne] + lignes[i:])
        if i:
            refutation("ordre", lignes[:i-1] + [ligne, lignes[i-1]] + lignes[i+1:])
        for m in re.finditer(r"\b([a-z0-9_]+)=(\S+)", ligne):
            champ, valeur = m.groups()
            debut, fin = ligne[:m.start(2)], ligne[m.end(2):]
            if ligne.startswith("NVS ") and champ in ("piece", "temoin"):
                # Ne modifier qu'une des deux plages et une vue à la fois.
                parts = valeur.split(",")
                for j, v in enumerate(parts):
                    autre = "libre" if v == "nvs" else str(int(v) ^ 1)
                    champs = parts[:j] + [autre] + parts[j+1:]
                    remplacer(i, debut + ",".join(champs) + fin, "plage_" + champ)
                # Trou de couverture aligné, le descripteur reste bien formé.
                champs = parts.copy()
                champs[1] = str((0x06100000 if champ == "piece" else 0x06101000) + 4096)
                remplacer(i, debut + ",".join(champs) + fin, "trou_" + champ)
                continue
            if ligne.startswith("ENFANT efi ") and "," in valeur:
                # Changer une seule composante, y compris le détenteur de
                # la toute dernière page. Les bornes restent alignées.
                parts = valeur.split(",")
                for j, v in enumerate(parts):
                    pas = 4096 if champ != "fonction" and j < 2 else 1
                    champs = parts[:j] + [str(int(v) + pas)] + parts[j+1:]
                    remplacer(i, debut + ",".join(champs) + fin, champ)
                continue
            if champ == "producteur":
                autre = valeur[:-2] + ("05" if valeur[-2:] != "05" else "06")
            elif champ == "usage":
                autre = "ENFANT02" if valeur == "ENFANT01" else "ENFANT01"
            elif valeur.isdecimal():
                autre = str(int(valeur) + 1)
            elif champ in ("premier", "dernier"):
                autre = format(int(valeur, 16) + 4096, "x")
            elif champ == "motif" and valeur not in inverser:
                autre = "absente" if valeur == "ok" else "ok"
            else:
                autre = inverser.get(valeur, "inconnu")
            nature = champ if ligne.startswith("ENFANT ") or champ in (
                "generation", "copie", "injection", "decision", "motif") else "champ"
            remplacer(i, debut + autre + fin, nature)
        if ligne.startswith("FERME bilan "):
            for parasite in ("OEM publication pid=1 issue=Publie", " OEM QI n=1",
                             "OEM armement pid=1", "Panique", "AMONT inconnu", lignes[0]):
                refutation("interdit", lignes[:i] + [parasite] + lignes[i:])
    # Altérer les deux bornes ensemble, y compris pour un refus avant MAC.
    for champ in ("poses", "mots"):
        refutation("mac", [re.sub(rf"\b{champ}=[0-9]+", f"{champ}=1", x) for x in lignes])
    for champ, adresse in (("premier", 0x06100000), ("dernier", 0x06101000)):
        # Rendre cohérentes entre elles les deux mentions du même cadre
        # réservé, mais incohérentes avec la réservation des pages NVS.
        refutation("cadre_nvs", [re.sub(rf"\b{champ}=[0-9a-f]+", f"{champ}={adresse:x}", x)
                                 for x in lignes])
    for autre in (0, (g % ((1 << 64) - 1)) + 1, 1 << 64):
        refutation("lancement", [x.replace(f"generation={g} ", f"generation={autre} ") for x in lignes])
    for autre in CAS:
        if autre != cas:
            refutation("cas", lignes, autre)
            refutation("renommage", [x.replace(cas, autre) for x in lignes], autre)
    return bilan


def campagne(racine, demandes, acteur, memoire_mio=None):
    empreinte, pc = sortie_acteur(acteur)
    resultat = {}
    generations = set()
    for cas in selection(demandes):
        texte, sha = charger(racine, cas)
        entrees = json.loads((racine / cas / "entrees.json").read_bytes())
        memoire, g = lancement(entrees)
        if memoire_mio is None:
            memoire_mio = memoire
        exiger(type(memoire_mio) is int and memoire == memoire_mio, (cas, "Mémoire de campagne"))
        exiger(g not in generations, (cas, "Génération répétée"))
        generations.add(g)
        bilan = relire(texte, cas, memoire, g)
        if cas in v2.CAS:
            # L'ancien lecteur doit retrouver le même verdict et les
            # mêmes mesures communes sur le texte brut de ces variantes.
            ancien = v2.relire(texte, cas, memoire, g)
            exiger(ancien == {k: v for k, v in bilan.items() if k != "enfant"},
                   (cas, "Divergence avec la relecture des couvertures NVS v2"))
        exiger(entrees["acteur.elf"] == empreinte and bilan["pc"] == pc,
               (cas, "ELF de l'acteur ou PC de sortie"))
        resultat[cas] = dict(sha256=sha, bilan=bilan, rejets=rejets(texte, cas, memoire))
    return resultat


# Témoins de syntaxe hors VM, écrits indépendamment du décodage du lecteur.
TGP = ("producteur=" + "03" * 32 + " usage=ENFANT01 defi=1 generation=123 epoque=1 "
       "parent=1778384896,440532992 fonction=0,0,8 ident=368869510 classe=33554464 "
       "bar=2147483648,131072 p0=2147483648,126976,1,4097 p1=2147610624,4096,1,4097")
ALX = TGP.replace("368869510", "3768654185").replace("33554464", "33554448")


def gestion(mode, mesures, motif, famille="tgp"):
    pages, protections, transferts, poses, mots, retraits = mesures
    ligne = (f"ENFANT gestion pages={pages} protections={protections} transferts={transferts} "
             f"poses={poses} lectures={mots} retraits={retraits} motif={motif}")
    s = Enfant("FERME debut x\n" + ligne)
    s.attendre("FERME debut x")
    return gestionnaire(s, mode, famille)


class Lecture(unittest.TestCase):
    def test_selection(self):
        self.assertEqual(MODES[:16], v2.MODES)
        self.assertEqual(len(set(CAS)), 78)
        self.assertEqual(selection([]), list(CAS))
        for cas in CAS:
            self.assertEqual(selection([cas]), [cas])
        for mauvais in ([CAS[0]]*2, ["amont-enfant"], ["ferme-ok-alx"]):
            self.assertRaises(ValueError, selection, mauvais)

    def test_lancement(self):
        entree = dict(format_nvs=3, memoire_mio=384, generation=123)
        self.assertEqual(lancement(entree), (384, 123))
        for version in (2, 4, "3", 3.0):
            self.assertRaises(ValueError, lancement, dict(entree, format_nvs=version))
        for g in (0, 1 << 64, True, 123.0):
            self.assertRaises(ValueError, lancement, dict(entree, generation=g))

    def test_identite(self):
        for ligne, famille in ((TGP, "tgp"), (ALX, "alx")):
            d = designation(ligne, "ok", famille, 123)
            self.assertEqual(d["bar"][1], 32 * 4096)
            self.assertEqual(d["p0"][1] + d["p1"][1], d["bar"][1])
            self.assertRaises(ValueError, designation, ligne, "ok", famille, 124)
            for autre in ("absent-enfant", "parent", "fonction", "bar", "producteur",
                          "identite", "classe", "segment", "usage-enfant", "demarrage"):
                self.assertRaises(ValueError, designation, ligne, autre, famille, 123)
        self.assertRaises(ValueError, designation, ALX, "ok", "tgp", 123)
        self.assertRaises(ValueError, designation, TGP, "ok", "alx", 123)
        self.assertIsNone(designation("absent", "absent-enfant", "tgp", 123))

    def test_generation(self):
        for source, autre in ((1, 2), (2, 1), ((1 << 64) - 1, 1)):
            ligne = TGP.replace("generation=123", f"generation={autre}")
            designation(ligne, "generation-enfant", "tgp", source)
            self.assertRaises(ValueError, designation, ligne, "ok", "tgp", source)

    def test_derniere_page(self):
        for mode, initial, injecte in (
            ("detenteur", "4096,1,4097", "4096,1,4098"),
            ("attribut", "4096,1,4097", "4096,8,4097"),
            ("trou", "126976", "122880"),
            ("recouvrement", "126976", "131072"),
        ):
            altere = TGP.replace(initial, injecte)
            designation(altere, mode, "tgp", 123)
            self.assertRaises(ValueError, designation, altere, "ok", "tgp", 123)
            self.assertRaises(ValueError, designation, TGP, mode, "tgp", 123)

    def test_chronologie(self):
        from test_continuite_nvs import chronologie
        lignes = chronologie()
        ligne = "ENFANT efi " + TGP
        for i in range(len(lignes)):
            s = Enfant("\n".join(lignes[:i] + [ligne] + lignes[i:]))
            if i == 2:
                g, motif, nvs, enfant = s.amont("ok", "tgp", 123)
                self.assertEqual((g, motif, enfant["defi"]), (123, "ok", 1))
                self.assertEqual(nvs["bsp"]["piece"]["genre"], "nvs")
            else:
                self.assertRaises(ValueError, s.amont, "ok", "tgp", 123)
        self.assertRaises(ValueError, Enfant("\n".join(lignes)).amont, "ok", "tgp", 123)

    def test_protections(self):
        for nom, masque in zip(("sortie", "boot", "agents", "memoire", "route"), (0, 1, 3, 7, 15)):
            gestion(nom, (32, masque, 0, 0, 0, 0), nom)
            self.assertRaises(ValueError, gestion, nom, (32, 31, 0, 0, 0, 0), nom)
            self.assertRaises(ValueError, gestion, nom, (32, masque, 1, 0, 0, 0), nom)
        for nom in ("detenteur", "attribut"):
            gestion(nom, (31, 0, 0, 0, 0, 0), nom)
            self.assertRaises(ValueError, gestion, nom, (32, 0, 0, 0, 0, 0), nom)

    def test_acces(self):
        for famille, p, m in (("tgp", 4, 16), ("alx", 2, 10)):
            for mode, motif in (("ok", "ok"), ("rupture", "continuite")):
                gestion(mode, (32, 31, 1, p, m, p), motif, famille)
                for faux in ((p, p, p), (p, m, p-1), (0, 0, 0)):
                    self.assertRaises(ValueError, gestion, mode, (32, 31, 1, *faux), motif, famille)


if __name__ == "__main__":
    if len(sys.argv) == 1 or sys.argv[1] in ("-v", "--verbose"):
        unittest.main()
    else:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("racine", type=Path)
        parser.add_argument("cas", nargs="*")
        parser.add_argument("--acteur", type=Path, required=True)
        parser.add_argument("--memoire-mio", type=int, choices=(384, 4096))
        args = parser.parse_args()
        print(json.dumps(campagne(args.racine, args.cas, args.acteur, args.memoire_mio),
                         indent=2, sort_keys=True))
