# SPDX-License-Identifier: MIT
"""Contre-épreuves et relecture hors ligne du précontrôle à froid Q35."""
import argparse
import json
from pathlib import Path
import re
import sys
import unittest

from lire_froid_invite import (CAS, MODES, PRODUITS, VARIABLES, evenements, exiger,
                               lancement, lire_json, relire, selection, v3)
from test_continuite_nvs import chronologie
from test_dxe import refuser
from test_enfant_efi import ALX, TGP
from test_remise_invitee import charger, sortie_acteur


def rejets(texte, cas, memoire, generation):
    lignes = evenements(texte)
    initial = relire(texte, cas, memoire, generation)
    exiger(relire("\n".join(lignes), cas, memoire, generation) == initial, "Projection des observations")
    bilan = {}

    def refutation(nature, modifie, nom=cas):
        exiger(nom != cas or modifie != lignes, "Mutation vide")
        refuser(relire, "\n".join(modifie), nom, memoire, generation)
        bilan[nature] = bilan.get(nature, 0) + 1

    def remplacer(i, apres, nature):
        refutation(nature, lignes[:i] + [apres] + lignes[i+1:])

    inverser = {"true": "false", "false": "true", "oui": "non", "ok": "rupture",
                "rupture": "ok", "absence": "ok", "epoque": "ok", "avant": "retour",
                "retour": "avant", "sortie": "retrait", "retrait": "sortie", "SEND": "RECEIVE",
                "refuse": "accepte", "ro-nx": "rw-nx", "Ring3": "Ring0", "None": "Some((6, 86))",
                "fed91000": "fed92000", "tgp": "alx", "alx": "tgp", "TGP": "ALX", "ALX": "TGP"}
    for i, ligne in enumerate(lignes):
        refutation("omission", lignes[:i] + lignes[i+1:])
        refutation("doublon", lignes[:i] + [ligne] + lignes[i:])
        if i:
            refutation("ordre", lignes[:i-1] + [ligne, lignes[i-1]] + lignes[i+1:])
        for m in re.finditer(r"\b([a-z0-9_]+)=(\S+)", ligne):
            champ, contenu = m.groups()
            valeurs = contenu.split(",")
            for j, v in enumerate(valeurs):
                if champ == "pc":
                    autre = hex(int(v, 16) ^ 1)
                elif champ == "producteur":
                    autre = v[:-2] + "04"
                elif v.isdecimal():
                    autre = str(int(v) + 1)
                else:
                    autre = inverser.get(v, "inconnu")
                modifie = valeurs[:j] + [autre] + valeurs[j+1:]
                remplacer(i, ligne[:m.start(2)] + ",".join(modifie) + ligne[m.end(2):], champ)

    # Une réécriture cohérente de toutes les mentions de la génération
    # ne peut pas écarter le repère du lanceur. Même contrôle sur les
    # compteurs MAC aux trois bornes, le titre et le SID du voisin.
    for avant, apres in (
            (f"generation={generation} ", f"generation={generation ^ 1} "),
            ("poses=0", "poses=1"), ("mots=0", "mots=1"),
            ("titre=SEND", "titre=RECEIVE"), ("sid=8 did=1", "sid=24 did=3"),
            (f"pid={initial['tiers']} ", f"pid={initial['pid']} "),
            (f"canal={initial['autre_canal']} ", f"canal={initial['canal']} ")):
        refutation("substitution", [x.replace(avant, apres) for x in lignes])
    for parasite in ("OEM reserve pid=1", "FERME depot", "ENFANT gestion pages=32",
                     "OEM publication pid=1", " OEM QI n=1", "OEM armement", "GARDE active",
                     "VTDM admission", "DXE efi", "OUV bsp", "AGT bsp", "N825 appel",
                     "Panique", "FROID inconnu", "NovaOS v0.26.12", "BAIL appel", "NET4 activite"):
        refutation("interdit", lignes + [parasite])
    for autre in CAS:
        if autre != cas:
            refutation("cas", lignes, autre)
            refutation("renommage", [x.replace(cas, autre) for x in lignes], autre)
    # Même avec le nom historique, la tentative ne doit pas satisfaire
    # l'ancienne voie exigeant une réservation sur le registre.
    ancien = "amont-ok-" + initial["famille"]
    refuser(v3.relire, texte.replace(cas, ancien), ancien, memoire, generation)
    return bilan


def coherence(manifestes):
    # La ligne de commande et le fichier du PE sont propres à chaque
    # démarrage. Le noyau, le PE et l'acteur restent les mêmes.
    for cle in (*PRODUITS, "revision", "memoire_mio"):
        exiger(len({m[cle] for m in manifestes}) == 1, ("Produit de campagne modifié", cle))
    for cle in ("generation", *VARIABLES):
        exiger(len({m[cle] for m in manifestes}) == len(manifestes), ("Entrée réutilisée", cle))


def campagne(racine, demandes, acteur, memoire_mio=None):
    empreinte, pc = sortie_acteur(acteur)
    resultat = {}
    manifestes = []
    for cas in selection(demandes):
        texte, sha = charger(racine, cas)
        entrees = lire_json((racine / cas / "entrees.json").read_bytes())
        memoire, g = lancement(entrees)
        manifestes.append(entrees)
        if memoire_mio is not None:
            exiger(type(memoire_mio) is int and memoire == memoire_mio, (cas, "Mémoire de campagne"))
        bilan = relire(texte, cas, memoire, g)
        exiger(entrees["acteur.elf"] == empreinte and bilan["pc"] == pc,
               (cas, "ELF de l'acteur ou PC de sortie"))
        resultat[cas] = dict(sha256=sha, bilan=bilan, rejets=rejets(texte, cas, memoire, g))
    coherence(manifestes)
    return resultat


# Ces séries fictives exercent le lecteur. Les seules données de campagne
# viennent des journaux, de leurs manifestes et de l'acteur mesuré.
TEMOINS = {
    # pièce, motif, liaison, décision, titre, garde, éligibilité, six compteurs
    "ok": (1, "ok", 1, 1, 1, 1, 1, "112121"),
    "sans": (0, "absence", 0, 0, 1, 1, 0, "000000"),
    "rupture": (1, "rupture", 0, 0, 1, 0, 0, "100000"),
    "epoque": (1, "epoque", 0, 0, 1, 1, 0, "100000"),
    "sortie-avant": (1, "ok", 1, 0, 0, 1, 0, "112100"),
    "retrait-retour": (1, "ok", 1, 1, 0, 1, 0, "112110"),
    "rupture-retour": (1, "ok", 1, 1, 1, 0, 0, "112110"),
}


def exemple(mode, famille):
    piece, motif, liaison, decision, titre, garde, eligible, suivi = TEMOINS[mode]
    emission, tardive, rapprochements, domaine, bornes, retour = suivi
    b = ("false", "true")
    cas = f"froid-{mode}-{famille}"
    lignes = [s.replace("famille=tgp", f"famille={famille}") for s in chronologie()[:-1]]
    lignes.insert(2, "ENFANT efi " + (TGP if famille == "tgp" else ALX))
    lignes += [
        f"FERME debut cas={cas} famille={famille.upper()} origine=modele-ram transport=efi-v3",
        f"FROID origine generation=123 piece={b[piece]} transport=true reprise=false",
        "FERME acteur pid=8 canal=4611686018427387907 cpl=3 receive=refuse",
        "FROID domaine pid=8 canal=4611686018427387907 unite=fed91000 sid=8 did=1 "
        "incarnation=1 epoque=1 titre=SEND",
    ]
    if mode == "epoque":
        lignes.append("ENFANT gestion pages=0 protections=0 transferts=0 poses=0 lectures=0 "
                      "retraits=0 motif=designation PI discordante")
    lignes.append("ENFANT avant poses=0 mots=0")
    fin = "PROC pid=8 niveau=Ring3 pc=0x10000ca sortie=0"
    if mode == "sortie-avant":
        lignes += [fin, "FERME fermeture phase=avant motif=sortie pid=8 titre=false"]
    if decision:
        lignes.append("FROID decision pid=8")
    if mode == "retrait-retour":
        lignes.append("FERME fermeture phase=retour motif=retrait pid=8 titre=false")
    if liaison:
        raison = "continuite" if mode == "rupture-retour" else "ok"
        lignes.append("ENFANT gestion pages=32 protections=31 transferts=1 poses=0 lectures=0 "
                      f"retraits=0 motif={raison}")
    lignes += [
        f"FROID controle pid=8 motif={motif} liaison={b[liaison]} decision={b[decision]}",
        f"FROID suivi emission={emission} liaison={tardive} rapprochements={rapprochements} "
        f"domaine={domaine} bornes={bornes} retour={retour}",
        f"FROID retour pid=8 titre={b[titre]} garde={b[garde]} eligible={b[eligible]} reprise=false",
    ]
    if mode != "sortie-avant":
        lignes.append(fin)
    lignes += [
        "FERME acteur pid=9 canal=4611686018427387909 cpl=3 receive=refuse",
        "FERME tiers pid=9 canal=4611686018427387909 ancien=8 ancien_titre=false reprise=false",
        "PROC pid=9 niveau=Ring3 pc=0x10000ca sortie=0",
        "ENFANT fin poses=0 mots=0",
        "FROID bilan pid=8 pages=0 tables=0 index=None contexte=false route=false "
        "seq=0 voisin=true depots=0 poses=0 mots=0 retenu=true",
        f"FERME fin cas={cas}",
        "SMP arret motif=normal coordinateur=0 attendus=0x1 en_ligne=0x1 ack=0x1 absents=0x0 muets=0x0",
    ]
    return "\r\n".join(lignes)


class Lecture(unittest.TestCase):
    def test_selection(self):
        self.assertEqual(MODES, tuple(TEMOINS))
        self.assertEqual(len(set(CAS)), 14)
        self.assertEqual(selection([]), list(CAS))
        for mauvais in ([CAS[0]] * 2, ["amont-ok-tgp"], ["ferme-ok-alx"]):
            self.assertRaises(ValueError, selection, mauvais)

    def test_trajets(self):
        for cas in CAS:
            mode, famille = cas.removeprefix("froid-").rsplit("-", 1)
            with self.subTest(cas=cas):
                texte = exemple(mode, famille)
                bilan = relire(texte, cas, 384, 123)
                self.assertEqual(bilan["eligible"], mode == "ok")
                self.assertEqual(bilan["decision"], mode in ("ok", "retrait-retour", "rupture-retour"))
                self.assertFalse(bilan["depots"] or bilan["rendu"] or bilan["reprise"])
                self.assertTrue(bilan["voisin"] and bilan["retenu"])
                self.assertEqual(relire(texte, cas, 4096, 123), dict(bilan, memoire_mio=4096))
                self.assertRaises(ValueError, relire, texte, cas, 384, 124)
                rejets(texte, cas, 384, 123)

    def test_produits(self):
        commun = {k: "3"*64 for k in PRODUITS}
        a = dict(commun, revision="a"*40, memoire_mio=384, generation=123)
        a.update({k: "4"*64 for k in VARIABLES})
        b = dict(a, generation=124)
        b.update({k: "5"*64 for k in VARIABLES})
        coherence([a, b])
        for cle in (*PRODUITS, "revision", "memoire_mio"):
            autre = 4096 if cle == "memoire_mio" else "6"*len(a[cle])
            self.assertRaises(ValueError, coherence, [a, dict(b, **{cle: autre})])
        for cle in (*VARIABLES, "generation"):
            self.assertRaises(ValueError, coherence, [a, dict(b, **{cle: a[cle]})])

    def test_lancement(self):
        base = dict(format_nvs=3, profil="froid", generation=123, memoire_mio=384, revision="a"*40)
        base.update({k: "3"*64 for k in (*PRODUITS, *VARIABLES, "LIMINE.EFI")})
        self.assertEqual(lancement(base), (384, 123))
        for cle in base:
            self.assertRaises(ValueError, lancement, {k: v for k, v in base.items() if k != cle})
        for cle, v in (("profil", "amont"), ("format_nvs", 6), ("format_nvs", 3.0),
                       ("usage_dxe", "DXE001"), ("memoire_mio", 384.0), ("memoire_mio", 128),
                       ("generation", True), ("generation", 0), ("generation", 1 << 64),
                       ("revision", "0"*39), ("acteur.elf", "a"*63)):
            self.assertRaises(ValueError, lancement, dict(base, **{cle: v}))
        self.assertRaises(ValueError, lire_json, '{"generation":1,"generation":2}')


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
