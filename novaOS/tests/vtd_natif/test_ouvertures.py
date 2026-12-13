# SPDX-License-Identifier: MIT
"""Relire les séries et exercer les contre-épreuves des ouvertures sans VM."""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import re
import sys
import unittest

import test_dxe as precedents
from lire_ouvertures import (CAS, MODES, chronologie, evenements, examiner, exiger, historique,
                             lancement, observation, relire, selection, v4)
from test_remise_invitee import charger, sortie_acteur


def rejets(texte, cas, memoire, generation, pci):
    bilan = {"v4_" + k: v for k, v in
             precedents.rejets(historique(texte), cas, memoire, generation, pci).items()}
    lignes = evenements(texte)

    def lire(suite):
        return relire("\n".join(suite), cas, memoire, generation, pci)

    initial = relire(texte, cas, memoire, generation, pci)
    exiger(lire(lignes) == initial, "Projection des observations")
    permutation = lignes.copy()
    for source in ("efi", "bsp"):
        for liste in range(4):
            indices = [i for i, x in enumerate(lignes) if x.startswith(f"OUV {source} liste={liste} ")]
            for i, j in zip(indices, indices[::-1]):
                permutation[i] = lignes[j]
    exiger(lire(permutation)["ouvertures"]["constat"] == initial["ouvertures"]["constat"],
           "Dépendance à l'ordre de parcours des ouvertures")

    def refutation(nature, modifie):
        exiger(lignes != modifie, "Mutation vide")
        precedents.refuser(lire, modifie)
        bilan[nature] = bilan.get(nature, 0) + 1

    for i, ligne in enumerate(lignes):
        if not ligne.startswith("OUV "):
            continue
        refutation("omission", lignes[:i] + lignes[i+1:])
        refutation("doublon", lignes[:i] + [ligne] + lignes[i:])
        if ligne != lignes[i+1]:
            refutation("ordre", lignes[:i] + [lignes[i+1], ligne] + lignes[i+2:])
        for m in re.finditer(r"\b([a-z]+)=(\S+)", ligne):
            champ, contenu = m.groups()
            debut, fin = ligne[:m.start(2)], ligne[m.end(2):]
            valeurs = contenu.split(",")
            for j, v in enumerate(valeurs):
                if v.isdecimal():
                    autre = str(int(v) + 1)
                else:
                    autre = "inconnu" if v == "ok" else "ok"
                edite = ",".join(valeurs[:j] + [autre] + valeurs[j+1:])
                refutation(champ, lignes[:i] + [debut + edite + fin] + lignes[i+1:])

    refutation("absence", [x for x in lignes if not x.startswith("OUV ")])
    refutation("demarrage", [re.sub(r"\bgeneration=[0-9]+", f"generation={generation ^ 1}", x)
                             if x.startswith("OUV ") else x for x in lignes])
    refutation("substitution", [x.replace("usage=ENFANT01", "usage=OUV001") for x in lignes])
    refutation("autorite", [x.replace("droit=aucun", "droit=lecture") for x in lignes])
    refutation("exclusif", [x.replace("exclusivite=inconnue", "exclusivite=oui") for x in lignes])
    return bilan


def campagne(racine, demandes, acteur, memoire_mio=None):
    empreinte, pc = sortie_acteur(acteur)
    resultat = {}
    generations = set()
    for cas in selection(demandes):
        texte, sha = charger(racine, cas)
        entrees = v4.lire_json((racine / cas / "entrees.json").read_bytes())
        fichier = racine / cas / "qmp.json"
        exiger(fichier.is_file(), (cas, "Observation QMP absente"))
        qmp = fichier.read_bytes()
        mesures = v4.lire_json(qmp)
        memoire, g, pci = lancement(entrees, mesures)
        if memoire_mio is None:
            memoire_mio = memoire
        exiger(type(memoire_mio) is int and memoire == memoire_mio, (cas, "Mémoire de campagne"))
        exiger(g not in generations, (cas, "Génération répétée"))
        generations.add(g)
        bilan = relire(texte, cas, memoire, g, pci)
        exiger(entrees["acteur.elf"] == empreinte and bilan["pc"] == pc,
               (cas, "ELF de l'acteur ou PC de sortie"))
        # Les éditions précédentes conservent leurs données et verdicts sur
        # la série brute. Une ouverture ne peut décider du dossier réseau.
        ancien = v4.relire(texte, cas, memoire, g, pci)
        exiger(ancien == {k: v for k, v in bilan.items() if k != "ouvertures"}, (cas, "Verdict DXE"))
        exiger(v4.v3.relire(texte, cas, memoire, g) == {k: v for k, v in ancien.items() if k != "dxe"},
               (cas, "Verdict réseau"))
        for champ, v in (("format_nvs", 4), ("usage_dxe", "OUV001"), ("usage_ouvertures", "DXE001")):
            precedents.refuser(lancement, dict(entrees, **{champ: v}), mesures)
        autre_image = format(int(mesures["image"], 16) ^ 1, "064x")
        for champ, v in (("generation", g ^ 1), ("image", autre_image), ("phase", "avant")):
            precedents.refuser(lancement, entrees, dict(mesures, **{champ: v}))
        resultat[cas] = dict(sha256=sha, qmp_sha256=hashlib.sha256(qmp).hexdigest(),
                             bilan=bilan, rejets=rejets(texte, cas, memoire, g, pci))
    return resultat


# Témoins de calcul et de syntaxe du lecteur. Aucun appel de service EFI.
def ligne(a, c, u, nombre=1):
    return dict(agent=a, controleur=c, attributs=u, compte=nombre)


def exemple(pont, pci, apres_pont=None, apres_pci=None):
    listes = [pont, pci, pont if apres_pont is None else apres_pont,
              pci if apres_pci is None else apres_pci]
    return dict(generation=123, etape=100, statut=0, images=[0]*4, appareils=[0]*4,
                nombres=list(map(len, listes)), listes=[deepcopy(x) for x in listes])


def observe():
    pont = [ligne(4, 3, 16), ligne(4, 2, 8), ligne(6, 0, 1, 23)]
    pci = [ligne(5, 2, 16), ligne(1, 0, 2, 7)]
    o = exemple(pont, pci, [ligne(6, 0, 1, 24), *pont[:2]], pci[::-1] + [ligne(6, 0, 1)])
    o["images"][0] = 4
    return o


def disque():
    return precedents.exemple(precedents.segment(appareil=0))


def traces(o, source):
    def encoder(nom):
        if isinstance(o[nom], list):
            return ",".join(map(str, o[nom]))
        return str(o[nom])
    prefixe = f"OUV {source} "
    lignes = [prefixe + " ".join(f"{k}={encoder(k)}" for k in o if k != "listes")]
    for i, liste in enumerate(o["listes"]):
        for l in liste:
            lignes.append(prefixe + f"liste={i} " + " ".join(f"{k}={v}" for k, v in l.items()))
    return lignes


class Lecture(unittest.TestCase):
    def test_selection(self):
        self.assertEqual(MODES, v4.MODES)
        self.assertEqual(len(set(CAS)), 6)
        self.assertEqual(selection([]), list(CAS))
        for cas in CAS:
            self.assertIn(cas, v4.CAS)
        for faux in (["amont-route-tgp"], [CAS[0]] * 2):
            self.assertRaises(ValueError, selection, faux)

    def test_edition(self):
        e = dict(format_nvs=5, usage_dxe="DXE001", usage_ouvertures="OUV001",
                 generation=123, image="1" * 64, memoire_mio=384)
        q = dict(phase="arret-bsp", generation=123, image=e["image"], pci=precedents.inventaire())
        self.assertEqual(lancement(e, q), (384, 123, q["pci"]))
        self.assertRaises(ValueError, v4.lancement, e, q)
        for cle, valeur in (("format_nvs", 4), ("usage_dxe", "OUV001"),
                            ("usage_ouvertures", "DXE001"), ("generation", True)):
            self.assertRaises(ValueError, lancement, dict(e, **{cle: valeur}), q)
        for cle, valeur in (("image", "2" * 64), ("generation", 124), ("phase", "efi")):
            self.assertRaises(ValueError, lancement, e, dict(q, **{cle: valeur}))

    def test_conteneur(self):
        o = observe()
        lignes = traces(o, "efi")
        self.assertEqual(observation(iter(lignes), "efi", 123), o)
        self.assertRaises(ValueError, observation, iter(lignes), "bsp", 123)
        self.assertRaises(ValueError, observation, iter(lignes), "efi", 122)
        for mod in ([], lignes[:-1], lignes[::-1], traces(dict(o, nombres=[1, 1, 1]), "efi"),
                    traces(dict(o, images=[0, 0, 0]), "efi"),
                    traces(dict(o, appareils=[1 << 32, 0, 0, 0]), "efi"),
                    traces(dict(o, etape="0100"), "efi"),
                    traces(exemple([ligne(4, 3, 16, 1 << 32)], []), "efi")):
            self.assertRaises(ValueError, observation, iter(mod), "efi", 123)

    def test_capacite(self):
        for n in (64, 65):
            o = exemple([ligne(i, 0, 1) for i in range(4, n + 4)], [], [], [])
            lignes = traces(o, "efi")
            if n == 64:
                self.assertEqual(observation(iter(lignes), "efi", 123), o)
            else:
                self.assertRaises(ValueError, observation, iter(lignes), "efi", 123)
                self.assertEqual(examiner(o, disque())["motif"], "capacite")
        p = exemple([ligne(i, 0, 1, 0xffffffff) for i in range(4, 36)], [])
        p["images"][0] = 139
        self.assertEqual(examiner(p, disque())["comptes"][0], 32 * 0xffffffff)

    def test_chronologie(self):
        pe = traces(observe(), "efi")
        bsp = traces(observe(), "bsp")
        bilan = ("OUV bsp motif=ok bus=4 utilisateur=5 image=bus appareil=absent "
                 "comptes=25,8,26,9 observateur=0,7,0,7 delta=1,1 exclusivite=inconnue droit=aucun")
        lignes = (["DXE efi gcd=0 ..."] + pe + ["NVS amont lecture=1 ...", "DXE bsp gcd=0 ..."] +
                  bsp + ["DXE bsp constat=inconnu exclusivite=inconnue droit=aucun", bilan])
        self.assertEqual(chronologie(lignes, 123, disque())["constat"]["bus"], 4)
        for i in range(len(lignes)):
            if lignes[i].startswith("OUV "):
                self.assertRaises(ValueError, chronologie, lignes[:i] + lignes[i+1:], 123, disque())
        for a, b in (("bus=4", "bus=5"), ("image=bus", "image=utilisateur"),
                     ("observateur=0", "observateur=1"), ("delta=1,1", "delta=0,0"),
                     ("droit=aucun", "droit=lecture"), ("inconnue", "confirmee")):
            self.assertRaises(ValueError, chronologie, lignes[:-1] + [bilan.replace(a, b)], 123, disque())

    def test_ordre(self):
        # Une permutation simultanée reste admissible. Chaque rang de la
        # copie de transport doit cependant retrouver sa propre ligne EFI.
        o = observe()
        p = deepcopy(o)
        for liste in p["listes"]:
            liste.reverse()
        bilan = ("OUV bsp motif=ok bus=4 utilisateur=5 image=bus appareil=absent "
                 "comptes=25,8,26,9 observateur=0,7,0,7 delta=1,1 exclusivite=inconnue droit=aucun")
        def serie(a, b):
            return (traces(a, "efi") + ["NVS amont lecture=1 ..."] + traces(b, "bsp")
                    + ["DXE bsp constat=...", bilan])
        self.assertEqual(chronologie(serie(o, o), 123, disque())["constat"],
                         chronologie(serie(p, p), 123, disque())["constat"])
        self.assertRaises(ValueError, chronologie, serie(o, p), 123, disque())
        self.assertRaises(ValueError, chronologie, serie(o, o), 123, dict(disque(), etape=10))

    def test_identites(self):
        o = observe()
        for h, nature in ((1, "observateur"), (4, "bus"), (5, "utilisateur"), (139, "autre")):
            o["images"][0] = h
            self.assertEqual(examiner(o, disque())["image"], nature)
        for h, role, nature in ((0, 0, "absent"), (2, 1, "enfant"), (3, 2, "pont")):
            d = disque()
            o["appareils"][0] = h
            d["gcd"][0]["appareil"] = role
            self.assertEqual(examiner(o, d)["appareil"], nature)
        self.assertEqual(examiner(o, disque())["motif"], "role")
        d = precedents.exemple(precedents.segment(octets=2048, appareil=0),
                               precedents.segment(precedents.BASE + 2048, 2048, 0))
        o = observe()
        o["images"][1] = 5
        self.assertEqual(examiner(o, d)["image"], "multiples")
        self.assertEqual(examiner(o, disque())["motif"], "queue")
        o["images"][1] = 140
        self.assertEqual(examiner(o, d)["motif"], "identite")

    def test_priorite_sur_segment(self):
        o = observe()
        o["images"][0] = 0
        self.assertEqual(examiner(o, disque())["motif"], "role")
        o["appareils"][0] = 140
        self.assertEqual(examiner(o, disque())["motif"], "identite")

    def test_interruption(self):
        vide = exemple([], [])
        for e in range(1, 8):
            o = dict(vide, etape=e, statut=v4.MAX)
            self.assertEqual(examiner(o, disque())["motif"], "indisponible")
            self.assertEqual(examiner(dict(observe(), etape=e, statut=7), disque())["motif"], "statut")
        self.assertEqual(examiner(observe(), dict(disque(), devfn=8))["motif"], "dxe")
        vide["images"][0] = 4
        self.assertEqual(examiner(vide, disque())["motif"], "incomplet")

    def test_controles(self):
        for entree, motif in (
            (ligne(0, 3, 16), "identite"), (ligne(140, 0, 1), "identite"),
            (ligne(4, 140, 1), "identite"), (ligne(4, 3, 16, 0), "compte"),
            (ligne(4, 3, 3), "attribut"), (ligne(4, 3, 32), "exclusif"),
            (ligne(4, 3, 48), "pilote-exclusif"), (ligne(4, 2, 16), "controleur"),
            (ligne(4, 4, 8), "controleur"), (ligne(1, 3, 16), "controleur"),
        ):
            o = exemple([entree], [])
            o["images"][0] = 4
            self.assertEqual(examiner(o, disque())["motif"], motif)
        o = observe()
        o["listes"][0][1] = o["listes"][0][0]
        self.assertEqual(examiner(o, disque())["motif"], "doublon")

    def test_ambiguite(self):
        p, e, u = ligne(4, 3, 16), ligne(4, 2, 8), ligne(5, 2, 16)
        for racine, pci in (
            ([p, e, ligne(7, 3, 16)], [u]), ([p, e, ligne(7, 2, 8)], [u]),
            ([p, e], [u, ligne(7, 2, 16)]), ([p, e], [ligne(4, 2, 16)]),
            ([p, ligne(7, 2, 8)], [u]), ([p, e], [ligne(5, 2, 16, 2)]),
        ):
            o = exemple(racine, pci)
            o["images"][0] = 4
            c = examiner(o, disque())
            self.assertEqual((c["motif"], c["bus"], c["utilisateur"]), ("ambigu", 0, 0))
            self.assertEqual(c["comptes"], [0]*4)
        for racine, pci, bus, utilisateur in (([p, e], [], 4, 0), ([p], [u], 0, 5), ([e], [u], 0, 5)):
            o = exemple(racine, pci)
            o["images"][0] = 4
            c = examiner(o, disque())
            self.assertEqual((c["motif"], c["bus"], c["utilisateur"]), ("incomplet", bus, utilisateur))

    def test_deltas(self):
        plus = [ligne(6, 0, 1)]
        for avant, apres in ((plus, []), (plus, [ligne(6, 0, 1, 3)]),
                             (plus, [ligne(7, 0, 1)]), ([], [ligne(6, 0, 2)]),
                             ([], [ligne(6, 3, 1)]), ([], plus + [ligne(7, 0, 1)])):
            o = exemple(avant, [], apres)
            o["images"][0] = 6
            self.assertEqual(examiner(o, disque())["motif"], "changement")
        o = observe()
        self.assertEqual(examiner(o, disque())["observateur"], [0, 7, 0, 7])
        p = deepcopy(o)
        for entrees in p["listes"]:
            entrees.reverse()
        self.assertEqual(examiner(o, disque()), examiner(p, disque()))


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
