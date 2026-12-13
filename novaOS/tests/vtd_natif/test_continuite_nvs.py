# SPDX-License-Identifier: MIT
"""Refuser les altérations de série NVS en mémoire, sans lancer de VM."""
import argparse
import json
from pathlib import Path
import re
import sys
import unittest

from lire_continuite_nvs import CAS, MODES, Continuite, evenements, exiger, relire, selection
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
            if valeur.isdecimal():
                autre = str(int(valeur) + 1)
            elif champ in ("premier", "dernier"):
                autre = format(int(valeur, 16) + 4096, "x")
            elif champ == "motif" and valeur not in inverser:
                autre = "absente" if valeur == "ok" else "ok"
            else:
                autre = inverser.get(valeur, "inconnu")
            nature = champ if champ in ("generation", "copie", "injection", "decision", "motif") else "champ"
            remplacer(i, debut + autre + fin, nature)
        if ligne.startswith("FERME bilan "):
            for parasite in ("OEM publication pid=1 issue=Publie", " OEM QI n=1",
                             "OEM armement pid=1", "Panique", "AMONT inconnu", lignes[0]):
                refutation("interdit", lignes[:i] + [parasite] + lignes[i:])
    for champ, adresse in (("premier", P), ("dernier", T)):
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
        memoire = entrees["memoire_mio"]
        if memoire_mio is None:
            memoire_mio = memoire
        exiger(type(memoire_mio) is int and memoire == memoire_mio, (cas, "Mémoire de campagne"))
        g = entrees["generation"]
        exiger(type(g) is int and g not in generations, (cas, "Génération absente ou répétée"))
        generations.add(g)
        bilan = relire(texte, cas, memoire, g)
        exiger(entrees["acteur.elf"] == empreinte and bilan["pc"] == pc,
               (cas, "ELF de l'acteur ou PC de sortie"))
        resultat[cas] = dict(sha256=sha, bilan=bilan, rejets=rejets(texte, cas, memoire))
    return resultat


# Fragments fictifs pour le lecteur. Les plages amont sont disjointes,
# la vue générique les regroupe et Limine peut leur adjoindre des voisins.
P, T = 0x06100000, 0x06101000
AMONT = f"piece=10,{P},4096,15 temoin=10,{T},4096,15"
BSP = f"piece=nvs,{P},8192 temoin=nvs,{P},8192"
LIMINE = f"piece=10,{P-4096},12288,15 temoin=10,{P-4096},12288,15"


def chronologie(amont=AMONT, bsp=BSP, limine=LIMINE):
    return [f"NVS amont lecture={n} taille=480 pas=48 version=1 {amont}" for n in (1, 2)] + [
        "AMONT efi famille=tgp variante=0 generation=123 etape=avant-relais",
        "NovaOS v0.20.0",
        f"NVS bsp {bsp} copie=ro-nx",
        f"NVS limine taille=960 pas=48 version=1 {limine} copie=ro-nx",
        "AMONT bsp famille=tgp variante=0 generation=123 decision=oui motif=ok",
        "FERME debut x",
    ]


def observer(lignes):
    s = Continuite("\r\n".join(lignes))
    vues = s.relever("ok", "tgp", 123)[1]
    s.attendre("FERME debut x")
    return vues


class Lecture(unittest.TestCase):
    def test_selection(self):
        self.assertEqual(len(set(CAS)), 32)
        self.assertEqual(MODES[12:], ("sans-carte", "attribut-temoin", "type-temoin", "trou-temoin"))
        self.assertEqual(selection([]), list(CAS))
        for cas in CAS:
            self.assertEqual(selection([cas]), [cas])
        for mauvais in ([CAS[0]]*2, ["amont-carte"], ["ferme-ok-alx"]):
            self.assertRaises(ValueError, selection, mauvais)

    def test_redecoupage(self):
        vues = observer(chronologie())
        self.assertEqual(vues["amont"][0]["piece"]["octets"], 4096)
        self.assertEqual(vues["limine"]["temoin"]["octets"], 12288)
        self.assertNotIn("attributs", vues["bsp"]["piece"])
        self.assertIsNone(vues["injection"])
        observer(chronologie(amont=LIMINE, limine=AMONT))

    def test_attributs_par_page(self):
        separes = f"piece=10,{P},4096,15 temoin=10,{T},4096,7"
        observer(chronologie(amont=separes, limine=separes))
        self.assertRaises(ValueError, observer, chronologie(limine=separes))
        for attribut in (0x2000, 0x20000, 1 << 63, 1 << 64):
            p = f"piece=10,{P},4096,15 temoin=10,{T},4096,{attribut}"
            self.assertRaises(ValueError, observer, chronologie(p, limine=p))

    def test_trou_type_chevauchement(self):
        for t in (f"10,{P},4096,15", f"10,{T+4096},4096,15", f"10,{T},4095,15",
                  f"10,{T},0,15", f"10,{T},{1<<48},15", f"10,{T},{(1<<64)-T},15", f"9,{T},4096,15",
                  f"10,{P},8192,15"):
            p = f"piece=10,{P},4096,15 temoin={t}"
            self.assertRaises(ValueError, observer, chronologie(limine=p))
            self.assertRaises(ValueError, observer, chronologie(amont=p))
        for t in (f"libre,{T},4096", f"nvs,{T},4096", f"nvs,{T-1},8192",
                  f"nvs,{T},{1<<48}", f"nvs,{T+4096},4096"):
            self.assertRaises(ValueError, observer, chronologie(bsp=f"piece=nvs,{P},8192 temoin={t}"))

    def test_format_et_copie(self):
        for debut, fin in (("pas=48", "pas=41"), ("version=1", "version=2"),
                           ("taille=480", "taille=48"), ("taille=960", "taille=0"),
                           ("taille=960", "taille=961"), ("taille=960", "taille=1048576"),
                           ("copie=ro-nx", "copie=rw-nx"), ("copie=ro-nx", "copie=ro-x")):
            for i, ligne in enumerate(chronologie()):
                if debut in ligne:
                    serie = chronologie()
                    serie[i] = ligne.replace(debut, fin)
                    self.assertRaises(ValueError, observer, serie)

    def test_injections(self):
        for variante, motif in enumerate(("absente", "attribut", "type", "trou"), 12):
            mode = MODES[variante]
            lignes = chronologie()
            lignes[2] = lignes[2].replace("variante=0", f"variante={variante}")
            lignes[6] = (f"AMONT bsp famille=tgp variante={variante} generation=123 "
                         f"decision=non motif={motif}")
            if variante == 12:
                lignes[5] = "NVS limine absente injection=oui"
            else:
                lignes.insert(6, f"NVS copie injection={motif} page=temoin")
            s = Continuite("\n".join(lignes))
            nvs = s.relever(mode, "tgp", 123)[1]
            self.assertEqual(nvs["injection"], motif)
            self.assertEqual(nvs["limine"] is None, variante == 12)
            self.assertIsNotNone(nvs["bsp"])
            s.attendre("FERME debut x")
            # Sans marque explicite d'injection, un refus réel du banc ou
            # une autre absence de carte ne valide pas cette contre-épreuve.
            del lignes[5 if variante == 12 else 6]
            t = Continuite("\n".join(lignes))
            self.assertRaises(ValueError, t.relever, mode, "tgp", 123)

    def test_ordre(self):
        s = chronologie()
        for i in range(len(s) - 1):
            self.assertRaises(ValueError, observer, s[:i] + s[i+1:])
            self.assertRaises(ValueError, observer, s[:i] + s[i:i+1] + s[i:])
            if i:
                self.assertRaises(ValueError, observer, s[:i-1] + [s[i], s[i-1]] + s[i+1:])
        self.assertRaises(ValueError, observer, s[:1] + chronologie(amont=LIMINE)[1:])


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
