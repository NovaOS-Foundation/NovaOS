# SPDX-License-Identifier: MIT
"""Contre-épreuves DXE sur copies en mémoire et relecture hors ligne des séries."""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import re
import sys
import unittest

import test_enfant_efi as historique_v3
from lire_dxe import (CAS, MAX, MODES, chronologie, confronter, decider, exiger, historique, lancement,
                      lire_json, observation, relire, selection, topologie, v3)
from test_remise_invitee import charger, sortie_acteur


def refuser(fonction, *args):
    try:
        fonction(*args)
    except ValueError:
        return
    raise AssertionError(("Mutation acceptée", fonction.__name__))


def rejets(texte, cas, memoire, generation, pci):
    # Le lecteur v3 exerce à nouveau ses propres mutations sur la projection
    # réseau seule. Tester aussi les deux dossiers ensemble et les confusions.
    reseau = historique(texte)
    verdict = relire(texte, cas, memoire, generation, pci)
    attendus = v3.evenements(reseau)
    utiles = set(attendus)
    lignes = [x for x in texte.splitlines() if x in utiles or x.startswith("DXE ")]
    exiger(relire("\n".join(lignes), cas, memoire, generation, pci) == verdict, "Filtrage DXE")
    bilan = {"v3_" + k: v for k, v in historique_v3.rejets(reseau, cas, memoire).items()}

    def refutation(nature, modifie, qmp=pci):
        exiger(modifie != lignes or qmp != pci, "Mutation vide")
        refuser(relire, "\n".join(modifie), cas, memoire, generation, qmp)
        bilan[nature] = bilan.get(nature, 0) + 1

    def remplacer(i, apres, nature):
        refutation(nature, lignes[:i] + [apres] + lignes[i+1:])

    for i, ligne in enumerate(lignes):
        if not ligne.startswith("DXE "):
            continue
        refutation("omission", lignes[:i] + lignes[i+1:])
        refutation("doublon", lignes[:i] + [ligne] + lignes[i:])
        refutation("ordre", lignes[:i] + [lignes[i+1], ligne] + lignes[i+2:])
        for m in re.finditer(r"\b([a-z0-9_]+)=(\S+)", ligne):
            champ, valeur = m.groups()
            if valeur.isdecimal():
                autre = str(int(valeur) + 1)
            elif champ == "constat":
                autre = "parent" if valeur == "enfant" else "enfant"
            else:
                autre = "oui"
            remplacer(i, ligne[:m.start(2)] + autre + ligne[m.end(2):], champ)

    refutation("absence", attendus)
    # Modifier les deux copies de façon identique. Un simple contrôle de
    # transport entre PE et BSP ne détecterait aucune de ces substitutions.
    e = verdict["dxe"]["efi"]
    enfant = verdict["enfant"]["efi"]
    for champ, v in (("devfn", 8), ("ident", enfant["ident"]), ("classe", enfant["classe"]),
                     ("generation", 1 if generation != 1 else 2)):
        refutation("substitution", [re.sub(rf"\b{champ}=[0-9]+", f"{champ}={v}", x)
                                     if x.startswith("DXE ") else x for x in lignes])
    enfant_efi = next(i for i, x in enumerate(lignes) if x.startswith("ENFANT efi "))
    remplacer(enfant_efi, lignes[enfant_efi].replace("ENFANT01", "DXE001"), "usage")
    remplacer(enfant_efi, lignes[enfant_efi].replace("fonction=0,0,8", "fonction=0,0,40"), "fonction")
    refutation("confusion", [re.sub(r"\bident=[0-9]+", f"ident={e['ident']}", x)
                             if x.startswith("ENFANT efi ") else x for x in lignes])

    for k in ("absente", "slot", "fournisseur", "classe", "longueur", "adresse"):
        q = deepcopy(pci)
        bus = q[0]["devices"]
        d, = [x for x in bus if x["slot"] == 5]
        r, = [x for x in d["regions"] if x["bar"] == 1]
        if k == "absente":
            bus.remove(d)
        elif k == "slot":
            d["slot"] = 1
        elif k == "fournisseur":
            d["id"]["vendor"] ^= 1
        elif k == "classe":
            d["class_info"]["class"] = 512
        elif k == "longueur":
            r["size"] *= 2
        else:
            r["address"] = (r["address"] ^ 4096 if r["address"] >= 0 and e["etape"] > 9
                            else 0)
        refutation("qmp_" + k, lignes, q)
    return bilan


def campagne(racine, demandes, acteur, memoire_mio=None):
    empreinte, pc = sortie_acteur(acteur)
    resultat = {}
    generations = set()
    for cas in selection(demandes):
        texte, sha = charger(racine, cas)
        entrees = lire_json((racine / cas / "entrees.json").read_bytes())
        fichier = racine / cas / "qmp.json"
        exiger(fichier.is_file(), (cas, "Observation QMP absente"))
        qmp = fichier.read_bytes()
        mesures = lire_json(qmp)
        memoire, g, pci = lancement(entrees, mesures)
        if memoire_mio is None:
            memoire_mio = memoire
        exiger(type(memoire_mio) is int and memoire == memoire_mio, (cas, "Mémoire de campagne"))
        exiger(g not in generations, (cas, "Génération répétée"))
        generations.add(g)
        bilan = relire(texte, cas, memoire, g, pci)
        exiger(entrees["acteur.elf"] == empreinte and bilan["pc"] == pc,
               (cas, "ELF de l'acteur ou PC de sortie"))
        # Vérifier la concordance sur le texte brut aussi, sans changer le lecteur v3.
        exiger(v3.relire(texte, cas, memoire, g) == {k: v for k, v in bilan.items() if k != "dxe"},
               (cas, "Verdict réseau v3 discordant"))
        autre_image = format(int(mesures["image"], 16) ^ 1, "064x")
        for champ, valeur in (("generation", g ^ 1), ("image", autre_image), ("phase", "avant")):
            refuser(lancement, entrees, dict(mesures, **{champ: valeur}))
        resultat[cas] = dict(sha256=sha, qmp_sha256=hashlib.sha256(qmp).hexdigest(),
                             bilan=bilan, rejets=rejets(texte, cas, memoire, g, pci))
    return resultat


# Copies fictives pour tester le lecteur seul, sans VM ni commande PCI.
BASE = 0x80000000


def inventaire():
    def fonction(slot, numero, vendeur, produit, classe, *regions):
        return dict(bus=0, slot=slot, function=numero, regions=list(regions),
                    id=dict(vendor=vendeur, device=produit), class_info={"class": classe})
    ports = dict(bar=0, type="io", address=0x6000, size=128)
    memoire = dict(bar=1, type="memory", address=BASE, size=4096, mem_type_64=False, prefetch=False)
    return [dict(bus=0, devices=[
        fonction(0, 0, 0x8086, 0x29C0, 0x0600),
        fonction(5, 0, 0x1AF4, 0x1001, 0x0100, ports, memoire),
        fonction(31, 0, 0x8086, 0x2918, 0x0601),
        fonction(31, 3, 0x8086, 0x2930, 0x0C05),
    ])]


def segment(debut=BASE, octets=4096, appareil=1, image=3):
    return dict(base=debut, octets=octets, genre=3, attributs=1, capacites=3,
                image=image, appareil=appareil)


def exemple(*plages):
    return dict(generation=123, etape=100, statut=0, segment=0, bus=0, devfn=40,
                ident=0x10011AF4, classe=0x01000000, racine=1, chemin=1,
                bar0=0x6001, index=1, registre=20, brut=BASE, hote=BASE,
                octets=4096, traduction=0, granularite=32, attributs=0,
                nombre=len(plages), gcd=list(plages))


def traces(source, d):
    prefixe = "DXE " + source + " "
    lignes = [prefixe + " ".join(f"{k}={v}" for k, v in d.items() if k != "gcd")]
    for i, g in enumerate(d["gcd"]):
        lignes.append(prefixe + f"gcd={i} " + " ".join(f"{k}={v}" for k, v in g.items()))
    return lignes


class Lecture(unittest.TestCase):
    def test_selection(self):
        self.assertEqual(MODES, v3.MODES)
        self.assertEqual(len(set(CAS)), 10)
        self.assertEqual(selection([]), list(CAS))
        for cas in CAS:
            self.assertIn(cas, v3.CAS)
        for faux in (["amont-trou-alx"], [CAS[0]] * 2):
            self.assertRaises(ValueError, selection, faux)

    def test_origine(self):
        e = dict(format_nvs=4, usage_dxe="DXE001", generation=123, image="1" * 64, memoire_mio=384)
        q = dict(phase="arret-bsp", generation=123, image=e["image"], pci=inventaire())
        self.assertEqual(lancement(e, q), (384, 123, q["pci"]))
        for champ, v in (("image", "2" * 64), ("generation", 124), ("phase", "efi")):
            self.assertRaises(ValueError, lancement, e, dict(q, **{champ: v}))
        for champ, v in (("format_nvs", 3), ("usage_dxe", "ENFANT01"), ("generation", True)):
            self.assertRaises(ValueError, lancement, dict(e, **{champ: v}), q)
        self.assertRaises(ValueError, lire_json, b'{"generation":123,"generation":123}')

    def test_observation(self):
        d = exemple(segment())
        lignes = traces("efi", d)
        self.assertEqual(observation(iter(lignes), "efi", 123), d)
        self.assertRaises(ValueError, observation, iter(lignes), "bsp", 123)
        self.assertRaises(ValueError, observation, iter(lignes), "efi", 124)
        for mod in ([], lignes[:1], lignes[::-1], traces("efi", dict(d, nombre=5)),
                    traces("efi", dict(d, segment=MAX + 1)), traces("efi", dict(d, segment="00"))):
            self.assertRaises(ValueError, observation, iter(mod), "efi", 123)

    def test_chronologie(self):
        ancres = ["NVS amont lecture=1 ...", "NVS limine ...", "AMONT bsp ..."]
        d = exemple(segment(appareil=2))
        fin = "DXE bsp constat=parent exclusivite=inconnue droit=aucun"
        lignes = traces("efi", d) + ancres[:2] + traces("bsp", d) + [fin, ancres[2]]
        texte = "\n".join(lignes)
        self.assertEqual(chronologie(texte, ancres, 123), (d, d, "parent"))
        self.assertEqual(historique(texte), "\n".join(ancres))
        for i in range(len(lignes) - 1):
            permutation = lignes.copy()
            permutation[i], permutation[i+1] = permutation[i+1], permutation[i]
            self.assertRaises(ValueError, chronologie, "\n".join(permutation), ancres, 123)
        for k, v in (("parent", "enfant"), ("inconnue", "oui"), ("aucun", "lecture"),
                     ("appareil=2", "appareil=1")):
            self.assertRaises(ValueError, chronologie, texte.replace(k, v, 1), ancres, 123)
        self.assertRaises(ValueError, chronologie, texte + "\n" + fin, ancres, 123)

    def test_topologie(self):
        self.assertEqual(topologie(inventaire())["bar1"], [BASE, 4096])
        for faux in (None, [], inventaire() * 2, [dict(bus=0, devices=[])]):
            self.assertRaises(ValueError, topologie, faux)
        for cle, valeur in (("slot", 1), ("bus", 1), ("pci_bridge", {}), ("function", False),
                            ("id", dict(vendor=0x8086, device=0x15FC))):
            q = inventaire()
            q[0]["devices"][1][cle] = valeur
            self.assertRaises(ValueError, topologie, q)
        for cle, valeur in (("bar", 0), ("address", BASE+1), ("address", 1 << 32), ("size", 0),
                            ("size", 8192), ("mem_type_64", True), ("prefetch", True)):
            q = inventaire()
            q[0]["devices"][1]["regions"][1][cle] = valeur
            self.assertRaises(ValueError, topologie, q)
        q = inventaire()
        q[0]["devices"] += [q[0]["devices"][1]]
        self.assertRaises(ValueError, topologie, q)
        q = inventaire()
        q[0]["devices"][2]["regions"] = [dict(bar=0, address=BASE, size=4096, type="memory")]
        self.assertRaises(ValueError, topologie, q)

    def test_adresses(self):
        d = exemple(segment())
        q = inventaire()
        self.assertEqual(confronter(d, topologie(q))["bar1"], "accord")
        for r in q[0]["devices"][1]["regions"]:
            r["address"] = -1
        self.assertEqual(confronter(d, topologie(q)), dict(identite="accord", bar0="non-observe",
                                                          bar1="non-observe"))
        q[0]["devices"][1]["regions"][1]["address"] = BASE + 4096
        self.assertRaises(ValueError, confronter, d, topologie(q))

    def test_arret(self):
        d = dict(exemple(), etape=17, statut=MAX)
        self.assertEqual(decider(d), "indisponible")
        self.assertEqual(confronter(d, topologie(inventaire()))["identite"], "accord")
        for e, s in ((0, MAX), (23, MAX), (100, MAX), (17, 0)):
            self.assertEqual(decider(dict(d, etape=e, statut=s)), "statut")
        # FreePool peut échouer après succès ou échec du décodage du BAR.
        avant = dict(d, etape=12, hote=0, octets=0, granularite=0)
        apres = dict(d, etape=12)
        for etat in (avant, apres):
            self.assertEqual(confronter(etat, topologie(inventaire()))["bar1"], "accord")
        self.assertRaises(ValueError, confronter, dict(avant, etape=13), topologie(inventaire()))
        # Aucune information de couverture avant la relecture complète.
        for e in range(1, 22):
            p = dict(exemple(segment()), etape=e, statut=MAX)
            self.assertRaises(ValueError, confronter, p, topologie(inventaire()))

    def test_stockage_seul(self):
        d = exemple(segment())
        for cle, valeur, motif in (
            ("racine", 0, "origine"), ("chemin", 0, "origine"), ("segment", 1, "fonction"),
            ("devfn", 8, "fonction"), ("ident", 0x15FC8086, "identite"),
            ("ident", 0xE0A11969, "identite"), ("classe", 0x02000020, "identite"),
            ("bar0", 1, "ports"), ("index", 0, "index"), ("registre", 16, "index"),
            ("brut", BASE + 1, "bar"), ("octets", 0x20000, "etendue"),
            ("hote", 1 << 32, "etendue"), ("granularite", 64, "etendue"),
            ("hote", BASE + 4096, "traduction"), ("traduction", 1, "traduction"),
            ("attributs", 1, "attribut"),
        ):
            self.assertEqual(decider(dict(d, **{cle: valeur})), motif)
        self.assertEqual(decider(dict(d, classe=0x01000001)), "enfant")

    def test_couverture(self):
        self.assertEqual(decider(exemple()), "nombre")
        self.assertEqual(decider(exemple(segment(BASE-4096, 12288))), "enfant")
        self.assertEqual(decider(exemple(segment(BASE, 2048), segment(BASE+2048, 2048))), "enfant")
        self.assertEqual(decider(exemple(segment(BASE, 4095))), "trou")
        self.assertEqual(decider(exemple(segment(BASE+1, 4095))), "trou")
        self.assertEqual(decider(exemple(segment(BASE+4096, 4096))), "hors")
        self.assertEqual(decider(exemple(segment(), segment(appareil=2))), "ambigu")
        self.assertEqual(decider(exemple(segment(MAX-4095, 4096))), "plage")
        for cle, valeur, motif in (("octets", 0, "plage"), ("genre", 2, "type"),
                                   ("attributs", 3, "attribut"), ("capacites", 0, "attribut"),
                                   ("image", 4, "role"), ("appareil", 4, "role")):
            self.assertEqual(decider(exemple(dict(segment(), **{cle: valeur}))), motif)

    def test_affectation(self):
        for appareil, verdict in enumerate(("inconnu", "enfant", "parent", "inconnu")):
            # L'image seule ne désigne jamais l'enfant, même si sa référence
            # paraît coïncider avec cette fonction.
            g = segment(appareil=appareil, image=1)
            self.assertEqual(decider(exemple(g)), verdict)
        for cle in ("image", "appareil"):
            a = dict(segment(BASE, 2048), **{cle: 1})
            b = dict(segment(BASE+2048, 2048), **{cle: 2})
            self.assertEqual(decider(exemple(a, b)), "conflit")
        a = segment(BASE, 2048)
        b = segment(BASE+2048, 2048, appareil=3)
        self.assertEqual(decider(exemple(a, b)), "inconnu")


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
