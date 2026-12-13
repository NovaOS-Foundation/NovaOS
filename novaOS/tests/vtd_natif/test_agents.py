# SPDX-License-Identifier: MIT
"""Contre-épreuves et relecture hors ligne des ouvertures du 82574L Q35."""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import re
import sys
import unittest

import test_dxe as precedent
from test_dxe import refuser
from test_ouvertures import exemple, ligne, traces
from test_remise_invitee import charger, sortie_acteur
from lire_agents import (BAR, CAS, MAX, MODES, UNSUPPORTED, analyser, coherent, comptage, dxe,
                         evenements, exiger, inventaire, lancement, ligne_bsp, relever,
                         relire, selection, topologie, v3, v4, v5)


def rejets(texte, cas, memoire, generation, pci):
    bilan = {}
    lignes = evenements(texte)

    def lire(suite, qmp=pci):
        return relire("\n".join(suite), cas, memoire, generation, qmp)

    initial = relire(texte, cas, memoire, generation, pci)
    exiger(lire(lignes) == initial, "Projection des observations")

    def refutation(nature, modifie, qmp=pci):
        exiger(lignes != modifie or qmp != pci, "Mutation vide")
        refuser(lire, modifie, qmp)
        bilan[nature] = bilan.get(nature, 0) + 1

    # L'ordre entre entrées d'une même liste n'est pas garanti. Sur le
    # transport de chaque relevé en revanche, les deux copies doivent coïncider.
    permutation = lignes.copy()
    for source in ("efi", "bsp"):
        for liste in range(4):
            indices = [i for i, x in enumerate(lignes) if x.startswith(f"OUV {source} liste={liste} ")]
            for i, j in zip(indices, indices[::-1]):
                permutation[i] = lignes[j]
    exiger(lire(permutation)["agents"] == initial["agents"], "Dépendance à l'ordre des ouvertures")

    for i, ligne in enumerate(lignes):
        refutation("omission", lignes[:i] + lignes[i+1:])
        refutation("doublon", lignes[:i] + [ligne] + lignes[i:])
        if i+1 < len(lignes) and ligne != lignes[i+1]:
            refutation("ordre", lignes[:i] + [lignes[i+1], ligne] + lignes[i+2:])
        if not ligne.startswith(("AGT ", "OUV ", "DXE ")):
            continue
        for m in re.finditer(r"\b([a-z0-9_]+)=(\S+)", ligne):
            champ, contenu = m.groups()
            valeurs = contenu.split(",")
            for j, v in enumerate(valeurs):
                autre = str(int(v) + 1) if v.isdecimal() else ("ok" if v != "ok" else "inconnu")
                mod = ",".join(valeurs[:j] + [autre] + valeurs[j+1:])
                copie = ligne[:m.start(2)] + mod + ligne[m.end(2):]
                refutation(champ, lignes[:i] + [copie] + lignes[i+1:])
    for prefixe in ("AGT", "OUV", "DXE"):
        refutation("absence", [x for x in lignes if not x.startswith(prefixe)])
        refutation("generation", [re.sub(r"\bgeneration=[0-9]+", f"generation={generation ^ 1}", x)
                                  if x.startswith(prefixe) else x for x in lignes])
    for avant, apres in (("usage=ENFANT01", "usage=AGT001"),
                         ("fonction=0,0,8", "fonction=0,0,56"),
                         ("motif=controle-efi", "motif=ok"), ("decision=non", "decision=oui"),
                         ("eligible=false", "eligible=true"), ("poses=0", "poses=1"),
                         ("mots=0", "mots=1"), ("conserve=true", "conserve=false"),
                         ("ancien_titre=false", "ancien_titre=true"), ("reprise=false", "reprise=true"),
                         ("contexte=false", "contexte=true"), ("route=false", "route=true"),
                         ("voisin=true", "voisin=false"), ("depots=0", "depots=1"),
                         ("rendu=false", "rendu=true"), ("droit=aucun", "droit=lecture")):
        refutation("autorite", [x.replace(avant, apres) for x in lignes])
    for ajout in ("ENFANT gestion pages=32", "VTDM admission", "OEM publication", "N825 appel", "Panique"):
        refutation("effet", lignes + [ajout])

    # Inverser les provenances dans les deux copies simultanément.
    decrit = initial["dxe"]["efi"]
    if decrit["etape"] > 8:
        for champ, v in (("devfn", 40), ("devfn", 8), ("ident", v4.IDENT),
                         ("ident", initial["enfant"]["efi"]["ident"])):
            refutation("substitution", [re.sub(rf"\b{champ}=[0-9]+", f"{champ}={v}", x)
                                        if x.startswith("DXE ") else x for x in lignes])
    for raison in ("absence", "fonction", "identite", "classe", "taille", "bar", "disque"):
        q = deepcopy(pci)
        bus = q[0]["devices"]
        d, = [x for x in bus if x["slot"] == 7]
        r, = [x for x in d["regions"] if x["bar"] == 0]
        if raison == "absence":
            bus.remove(d)
        elif raison == "fonction":
            d["slot"] = 1
        elif raison == "identite":
            d["id"]["device"] ^= 1
        elif raison == "classe":
            d["class_info"]["class"] = 256
        elif raison == "taille":
            r["size"] *= 2
        elif raison == "bar":
            r["address"] = r["address"] ^ BAR if r["address"] >= 0 and decrit["etape"] > 9 else 0
        else:
            bus[:] = [x for x in bus if x["slot"] != 5]
        refutation("qmp_" + raison, lignes, q)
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
        for champ, v in (("format_nvs", 5), ("usage_dxe", "DXE001"),
                         ("usage_ouvertures", "OUV001"), ("usage_agents", "ENFANT01")):
            refuser(lancement, dict(entrees, **{champ: v}), mesures)
        for lecteur in (v3, v4, v5):
            if lecteur is v3:
                refuser(lecteur.relire, texte, cas, memoire, g)
            else:
                refuser(lecteur.relire, texte, cas, memoire, g, pci)
        autre_image = format(int(mesures["image"], 16) ^ 1, "064x")
        for champ, v in (("generation", g ^ 1), ("image", autre_image), ("phase", "avant")):
            refuser(lancement, entrees, dict(mesures, **{champ: v}))
        resultat[cas] = dict(sha256=sha, qmp_sha256=hashlib.sha256(qmp).hexdigest(),
                             bilan=bilan, rejets=rejets(texte, cas, memoire, g, pci))
    return resultat


# Jeux fictifs du lecteur seul. Aucun des comptes ou handles n'est un
# résultat prédit pour la machine virtuelle.
BASE = 0x80040000


def qmp():
    q = precedent.inventaire()
    fenetre = dict(bar=0, type="memory", address=BASE, size=BAR, prefetch=False, mem_type_64=False)
    q[0]["devices"].append(dict(bus=0, slot=7, function=0, qdev_id="ethernet",
                                id=dict(vendor=0x8086, device=0x10d3),
                                class_info={"class": 512}, regions=[fenetre]))
    return q


def liaison(agent, image):
    return dict(agent=agent, binding=agent, image=image, parent=0, version=1, etape=100,
                statut=0, octets=8192, code=7, direct=0, statut_image=0)


def directe(agent):
    return dict(liaison(agent, agent), binding=0, version=0, statut=UNSUPPORTED, code=0, direct=1)


def pieces():
    g = precedent.segment(BASE, BAR, appareil=1, image=3)
    d = dict(precedent.exemple(g), devfn=56, ident=0x10d38086, classe=0x02000000,
             bar0=BASE, index=0, registre=16, brut=BASE, hote=BASE, octets=BAR)
    o = exemple([ligne(4, 3, 16), ligne(4, 2, 8), ligne(4, 6, 8)],
                [ligne(5, 2, 16), ligne(5, 7, 8)])
    o["appareils"][0] = 2
    o["images"][0] = 8
    a = dict(generation=123, etape=100, statut=0, nombre=3,
             agents=[liaison(4, 8), liaison(5, 9), directe(8)])
    return d, o, a


def lignes(source, d, o, a):
    trace = precedent.traces(source, d) + traces(o, source)
    trace.append(f"AGT {source} " + " ".join(f"{k}={v}" for k, v in a.items() if k != "agents"))
    for i, l in enumerate(a["agents"]):
        trace.append(f"AGT {source} rang={i} " + " ".join(f"{k}={v}" for k, v in l.items()))
    return trace


def decision(d, o, a):
    return analyser(d, o, a, topologie(qmp()))[:2]


class Lecture(unittest.TestCase):
    def test_selection(self):
        self.assertEqual(MODES, v3.MODES)
        self.assertEqual(selection(None), ["amont-ok-tgp", "amont-ok-alx"])
        for choix in (["amont-concurrent-alx"], [CAS[0]] * 2):
            self.assertRaises(ValueError, selection, choix)
        e = dict(format_nvs=6, usage_dxe="NICDX001", usage_ouvertures="NICOUV01",
                 usage_agents="AGT001", generation=123, image="1" * 64, memoire_mio=384)
        q = dict(phase="arret-bsp", generation=123, image=e["image"], pci=qmp())
        self.assertEqual(lancement(e, q), (384, 123, q["pci"]))
        for champ, v in (("format_nvs", 5), ("usage_dxe", "DXE001"), ("usage_ouvertures", "OUV001"),
                         ("usage_agents", "ENFANT01"), ("generation", True)):
            self.assertRaises(ValueError, lancement, dict(e, **{champ: v}), q)
        for champ, v in (("image", "2" * 64), ("generation", 124), ("phase", "efi")):
            self.assertRaises(ValueError, lancement, e, dict(q, **{champ: v}))

    def test_qmp(self):
        self.assertEqual(topologie(qmp())["bar0"], [BASE, BAR])
        self.assertRaises(ValueError, topologie, precedent.inventaire())
        for k, v in (("qdev_id", "disque"), ("slot", 5), ("function", 1),
                     ("id", dict(vendor=0x8086, device=0x15fc)), ("class_info", {"class": 256})):
            q = qmp()
            q[0]["devices"][-1][k] = v
            self.assertRaises(ValueError, topologie, q)
        for k, v in (("address", precedent.BASE), ("address", BASE + 4096), ("size", BAR // 2),
                     ("bar", 1), ("mem_type_64", True), ("prefetch", True), ("type", "io")):
            q = qmp()
            q[0]["devices"][-1]["regions"][0][k] = v
            self.assertRaises(ValueError, topologie, q)
        q = qmp()
        q[0]["devices"][-1]["regions"][0]["address"] = -1
        self.assertEqual(dxe(pieces()[0], topologie(q))[1]["bar0"], "non-observe")

    def test_conteneur(self):
        p = pieces()
        trace = lignes("efi", *p)
        self.assertEqual(relever(iter(trace), "efi", 123), p)
        self.assertRaises(ValueError, relever, iter(trace), "bsp", 123)
        for i in range(len(trace)):
            self.assertRaises(ValueError, relever, iter(trace[:i] + trace[i+1:]), "efi", 123)
        for avant, apres in (("nombre=3", "nombre=33"), ("generation=123", "generation=124"),
                             ("version=1", "version=4294967296"), ("rang=0", "rang=1"),
                             ("agent=4", "agent=04"),
                             ("octets=8192", "octets=18446744073709551616")):
            autres = [x.replace(avant, apres) if x.startswith("AGT ") else x for x in trace]
            self.assertRaises(ValueError, relever, iter(autres), "efi", 123)

    def test_couverture(self):
        d, o, a = pieces()
        pci = topologie(qmp())
        for k, v in (("devfn", 40), ("ident", v4.IDENT), ("classe", 0x01000000),
                     ("index", 1), ("bar0", BASE + 4), ("hote", BASE + BAR),
                     ("traduction", 1), ("octets", 4096)):
            self.assertRaises(ValueError, dxe, dict(d, **{k: v}), pci)
        for k, v in (("base", BASE + 4096), ("octets", BAR - 4096), ("genre", 1), ("attributs", 3)):
            g = dict(d["gcd"][0], **{k: v})
            self.assertRaises(ValueError, dxe, dict(d, gcd=[g]), pci)
        d["gcd"] *= 2
        d["nombre"] = 2
        self.assertRaises(ValueError, dxe, d, pci)

    def test_dossier_sans_autorite(self):
        d, o, a = pieces()
        g, r = decision(d, o, a)
        self.assertEqual(ligne_bsp("graphe", g), "AGT bsp graphe dxe=enfant ouvertures=ok "
                         "inventaire=ok bus=4 pilote=5 enfant=7 lignes=3 autres=0 inconnus=0 "
                         "liaisons=2 commun=1")
        self.assertEqual(ligne_bsp("remise", r), "AGT bsp remise motif=provenance image=8 appareil=2 "
                         "affectation=1 image_bus=1 image_pilote=0 mesures=0 exhaustif=0 gel=0 fin=0 "
                         "transfert=0 droit=aucun")
        d["gcd"][0]["appareil"] = 0
        o["appareils"][0] = 0
        self.assertEqual(decision(d, o, a)[1]["motif"], "affectation")
        d["gcd"][0]["appareil"] = 2
        o["appareils"][0] = 3
        self.assertEqual(decision(d, o, a)[1]["motif"], "affectation")
        o["appareils"][0] = 2
        self.assertRaises(ValueError, decision, d, o, a)

    def test_coherence(self):
        b = liaison(5, 9)
        for etape in (1, 2, 3):
            l = dict(b, binding=0, image=0, version=0, code=0, octets=0, etape=etape, statut_image=MAX)
            self.assertTrue(coherent(l))
            self.assertFalse(coherent(dict(l, parent=3)))
        for modele in (b, directe(5)):
            self.assertTrue(coherent(modele))
            self.assertFalse(coherent(dict(modele, parent=modele["image"])))
            for e in (4, 5, 6):
                l = dict(modele, code=0, etape=e, octets=0)
                if e == 4 and l["direct"]:
                    l["image"] = 0
                self.assertTrue(coherent(l))
                self.assertFalse(coherent(dict(l, code=1)))
        self.assertTrue(coherent(dict(b, etape=7, code=3)))
        self.assertFalse(coherent(dict(b, etape=7)))
        for k, v in (("binding", 4), ("image", 1), ("image", 0), ("statut", 1),
                     ("statut_image", 1), ("version", 1 << 32), ("octets", 0), ("code", 3)):
            self.assertFalse(coherent(dict(b, **{k: v})))
        self.assertFalse(coherent(dict(directe(5), statut=0)))
        self.assertFalse(coherent(dict(directe(5), code=7)))

    def test_dictionnaire(self):
        d, o, a = pieces()
        x, y, z = a["agents"]
        self.assertEqual(decision(d, o, a), decision(d, o, dict(a, agents=[z, y, x])))
        for l, attendu in (([x, y], "cibles"), ([x, y, z, directe(6)], "cibles"),
                           ([x, y, y], "doublon"), ([x, y, dict(z, parent=236)], "identite"),
                           ([x, y, dict(z, agent=140)], "identite"),
                           ([x, y, dict(z, parent=1)], "contradiction"),
                           ([x, y, dict(z, image=9)], "relation")):
            g, r = decision(d, o, dict(a, agents=l, nombre=len(l)))
            self.assertEqual((g["inventaire"], g["liaisons"], r["motif"]), (attendu, 0, "inventaire"))
        for n, attendu in ((33, "capacite"), (4, "queue")):
            self.assertEqual(inventaire(dict(a, nombre=n), o, True)[0], attendu)
        for e in (5, 6, 7):
            interrompu = dict(a, etape=e, statut=MAX, nombre=0, agents=[])
            g, r = decision(d, o, interrompu)
            self.assertEqual((g["inventaire"], g["lignes"], r["motif"]), ("indisponible", 3, "inventaire"))

    def test_relations(self):
        d, o, a = pieces()
        x, y, z = a["agents"]
        for autre, attendu in ((dict(y, image=4), "graphe"), (dict(y, image=8), "graphe"),
                               (directe(5), "liaisons"), (dict(y, etape=7, code=2), "liaisons")):
            self.assertEqual(decision(d, o, dict(a, agents=[x, autre, z]))[1]["motif"], attendu)
        for autre, attendu in ((ligne(6, 2, 16), "ouvertures"), (ligne(5, 8, 8), "enfant"),
                               (ligne(5, 0, 1), "autres")):
            p = deepcopy(o)
            for i in (1, 3):
                p["listes"][i].append(autre)
                p["nombres"][i] += 1
            self.assertEqual(decision(d, p, a)[1]["motif"], attendu)

    def test_indices(self):
        d, o, a = pieces()
        for controleur in (6, 4):
            p = deepcopy(o)
            for i in (1, 3):
                p["listes"][i][1]["controleur"] = controleur
            self.assertEqual(decision(d, p, a)[1]["motif"], "enfant")
        p = deepcopy(o)
        p["listes"][2][0]["compte"] += 1
        self.assertEqual(decision(d, p, a)[0]["ouvertures"], "changement")
        for l in p["listes"]:
            l.reverse()
        self.assertEqual(decision(d, p, a)[0]["ouvertures"], "changement")

    def test_usage_supplementaire(self):
        d, o, a = pieces()
        for i in (1, 3):
            o["listes"][i].append(ligne(10, 0, 1))
            o["nombres"][i] += 1
        o["listes"][3][-1]["compte"] += 1
        a = dict(a, agents=a["agents"] + [directe(10)], nombre=4)
        g, r = decision(d, o, a)
        self.assertEqual((g["autres"], g["inconnus"], r["motif"]), (1, 0, "autres"))
        a["agents"][-1] = dict(directe(10), image=0, statut_image=UNSUPPORTED, etape=4, octets=0)
        g, r = decision(d, o, a)
        self.assertEqual((g["autres"], g["inconnus"], r["motif"]), (1, 1, "inconnus"))

    def test_autres_usages_pont(self):
        for l, attendu in ((ligne(4, 2, 2), 1), (ligne(5, 0, 1), 1),
                           (ligne(4, 7, 2), 1), (ligne(4, 6, 2), 0)):
            d, o, a = pieces()
            for i in (0, 2):
                o["listes"][i].append(l)
                o["nombres"][i] += 1
            g, r = decision(d, o, a)
            self.assertEqual(g["autres"], attendu)
            self.assertEqual(r["motif"], "autres" if attendu else "provenance")

    def test_comptage(self):
        d, o, a = pieces()
        o["listes"][2].append(ligne(1, 0, 1))
        o["nombres"][2] += 1
        a = dict(a, agents=a["agents"] + [directe(1)], nombre=4)
        g, r = decision(d, o, a)
        self.assertEqual(comptage(o, g["ouvertures"]),
                         dict(comptes=[3, 2, 4, 2], observateur=[0, 0, 1, 0], delta=[1, 0]))
        self.assertEqual(r["motif"], "provenance")
        o["listes"][2][-1]["compte"] += 1
        g, r = decision(d, o, a)
        self.assertIsNone(comptage(o, g["ouvertures"])["comptes"])
        self.assertEqual(r["motif"], "ouvertures")

    def test_bornes(self):
        lignes = [ligne(i, 0, 1) for i in range(4, 36)]
        o = exemple(lignes, [])
        a = dict(generation=123, etape=100, statut=0, nombre=32,
                 agents=[dict(directe(i), parent=235) for i in range(4, 36)])
        self.assertEqual(inventaire(a, o, True)[0], "ok")
        a["agents"][0]["parent"] += 1
        self.assertEqual(inventaire(a, o, True)[0], "identite")

    def test_interruption(self):
        d, o, a = pieces()
        d = dict(d, etape=18, statut=MAX, nombre=0, gcd=[])
        o = dict(exemple([], []), etape=6, statut=MAX)
        a = dict(a, etape=6, statut=MAX, nombre=0, agents=[])
        g, r = decision(d, o, a)
        for k in ("dxe", "ouvertures", "inventaire"):
            self.assertEqual(g[k], "indisponible")
        self.assertEqual((r["motif"], g["lignes"], r["transfert"]), ("dxe", 0, 0))
        self.assertRaises(ValueError, decision, d, o, dict(a, etape=100, statut=0))
        self.assertRaises(ValueError, decision, d, dict(o, etape=100, statut=0), a)

    def test_absence_pilote(self):
        d, o, a = pieces()
        o["listes"][1] = o["listes"][3] = []
        o["nombres"][1] = o["nombres"][3] = 0
        a["nombre"] = 2
        del a["agents"][1]
        g, r = decision(d, o, a)
        self.assertEqual((g["bus"], g["pilote"], g["enfant"], r["motif"]), (4, 0, 0, "pilote"))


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
