# SPDX-License-Identifier: MIT
"""Contre-épreuves en mémoire sur les traces EFI, BSP et domaine, sans VM."""
import argparse
import json
from pathlib import Path
import re
import sys
import unittest

from lire_amont_efi import CAS, Remise, evenements, exiger, relire, selection, verifier_cadres
from test_remise_invitee import charger, sortie_acteur


def refuser(texte, cas, raison, memoire_mio=384, generation=None):
    try:
        relire(texte, cas, memoire_mio, generation)
    except ValueError:
        return
    raise AssertionError((cas, "Mutation acceptée", raison))


def rejets(texte, cas, memoire_mio=384):
    lignes = evenements(texte)
    # La série filtrée doit rester valide avant mutation.
    initial = relire(texte, cas, memoire_mio)
    exiger(relire("\n".join(lignes), cas, memoire_mio) == initial, "Filtrage incomplet")
    bilan = {}

    def refutation(nature, modifie, nom=cas):
        exiger(nom != cas or modifie != lignes, "Mutation vide")
        refuser("\n".join(modifie), nom, nature, memoire_mio, initial["generation"])
        bilan[nature] = bilan.get(nature, 0) + 1

    def remplacer(i, apres, nature):
        refutation(nature, lignes[:i] + [apres] + lignes[i+1:])

    for i, ligne in enumerate(lignes):
        refutation("omission", lignes[:i] + lignes[i+1:])
        refutation("doublon", lignes[:i] + [ligne] + lignes[i:])
        if i:
            refutation("ordre", lignes[:i-1] + [ligne, lignes[i-1]] + lignes[i+1:])
        for m in re.finditer(r"\b(true|false|oui|non)\b", ligne):
            faux = {"true": "false", "false": "true", "oui": "non", "non": "oui"}[m[0]]
            remplacer(i, ligne[:m.start()] + faux + ligne[m.end():], "verdict")
        for m in re.finditer(r"\b(pid|canal|ancien|incarnation|epoque|did|pages|tables|seq|"
                             r"source|efi|reprise|bornes|cpl|sortie|depots|variante|generation)=(\d+)\b", ligne):
            v = str(int(m[2]) + 1)
            nature = "identite" if m[1] in ("pid", "canal", "ancien") else "mesure"
            remplacer(i, ligne[:m.start(2)] + v + ligne[m.end(2):], nature)
        for avant, apres in (
            ("titre=SEND", "titre=RECEIVE"), ("receive=refuse", "receive=accepte"),
            ("niveau=Ring3", "niveau=Ring0"), ("origine=efi-labo", "origine=noyau-ram"),
            ("famille=tgp", "famille=alx"), ("famille=alx", "famille=tgp"),
            ("famille=TGP", "famille=ALX"), ("famille=ALX", "famille=TGP"),
            ("etape=avant-relais", "etape=apres-relais"),
            ("seconde=refusee", "seconde=acceptee"), ("unite=fed91000", "unite=fed92000"),
            ("index=6 ", "index=7 "), ("index=Some((6, 86))", "index=Some((6, 87))"),
            ("phase=avant", "phase=retour"), ("phase=retour", "phase=avant"),
            ("motif=retrait", "motif=sortie"),
        ):
            if avant in ligne:
                remplacer(i, ligne.replace(avant, apres), "attribution")
        if ligne.startswith(("AMONT bsp ", "AMONT attache ")):
            faux = "sans" if ligne.endswith("motif=ok") else "ok"
            base = ligne.partition(" motif=")[0]
            remplacer(i, base + " motif=" + faux, "motif")
            if ligne.endswith(("motif=domaine", "motif=titulaire")):
                faux = "domaine" if ligne.endswith("motif=titulaire") else "titulaire"
                remplacer(i, base + " motif=" + faux, "motif")
        if ligne.startswith(("OEM reserve ", "FERME bilan ")):
            m = re.search(r"premier=([0-9a-f]+) dernier=([0-9a-f]+)$", ligne)
            for autre in ("0", "1001", m[1], format(int(m[2], 16) + 4096, "x")):
                remplacer(i, ligne[:m.start(2)] + autre, "cadre")
        if ligne.startswith("FERME preuve "):
            faux = 'Err("titre perime")' if ligne.endswith("Ok(())") else "Ok(())"
            remplacer(i, ligne.partition(" issue=")[0] + " issue=" + faux, "issue")
        if ligne.startswith("FERME bilan "):
            for parasite in ("OEM publication pid=1 issue=Publie", " OEM QI n=1",
                             "OEM armement pid=1", "Panique", "AMONT inconnu", "RETRAIT NVS2"):
                refutation("interdit", lignes[:i] + [parasite] + lignes[i:])
    # Corrompre ensemble les deux mentions de génération, même si les
    # bornes EFI et noyau deviennent concordantes entre elles.
    g = initial["generation"]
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


class Lecture(unittest.TestCase):
    def test_selection(self):
        self.assertEqual(len(set(CAS)), 24)
        self.assertEqual(selection([]), list(CAS))
        for cas in CAS:
            self.assertEqual(selection([cas]), [cas])
        for mauvais in ([CAS[0]]*2, ["ferme-ok-tgp"], ["amont-ok-alx", "alx"]):
            self.assertRaises(ValueError, selection, mauvais)

    def test_bornes(self):
        # Fragments pour vérifier le lecteur uniquement, sans attribution
        # de preuve de décision à l'invité.
        def amont(efi, bsp, variante=0, decision="oui", motif="ok", mode="ok"):
            texte = (f"AMONT efi famille=tgp variante={variante} generation={efi} etape=avant-relais\n"
                     "NovaOS v0.26.11\n"
                     f"AMONT bsp famille=tgp variante={variante} generation={bsp} "
                     f"decision={decision} motif={motif}\n"
                     "FERME debut x")
            return Remise(texte).amont(mode, "tgp")

        for g in (1, (1 << 64) - 1):
            self.assertEqual(amont(g, g), (g, "ok"))
        for g in ("01", 0, -1, 1 << 64, True, None):
            self.assertRaises(ValueError, amont, g, g)
        self.assertRaises(ValueError, amont, 1, 2)
        self.assertRaises(ValueError, amont, 1, 1, 1)
        self.assertRaises(ValueError, amont, 1, 1, 11, "oui", "ok", "signal")
        self.assertEqual(amont(1, 1, 11, "non", "signal", "signal"), (1, "signal"))

    def test_cadres(self):
        for memoire in (384, 4096):
            verifier_cadres([0x2000, 0x3000], memoire)
            for x in (0, 1, 0x2000, 0x06100000, 0x06101000, 1 << 64):
                self.assertRaises(ValueError, verifier_cadres, [0x2000, x], memoire)
        self.assertRaises(ValueError, verifier_cadres, [0x1000, 384 << 20], 384)
        for faux in (None, 384.0, False, 0, 512):
            self.assertRaises(ValueError, verifier_cadres, [0x1000, 0x2000], faux)

    def test_mutations(self):
        # Fiction du seul lecteur. Aucun fichier de campagne ni acteur
        # exécuté. L'itération sur les substitutions de texte doit conserver
        # le bilan et la génération du lancement pour toutes les mutations.
        texte = """AMONT efi famille=tgp variante=0 generation=123 etape=avant-relais
NovaOS v0.26.11
AMONT bsp famille=tgp variante=0 generation=123 decision=oui motif=ok
FERME debut cas=amont-ok-tgp famille=TGP origine=efi-labo
FERME acteur pid=7 canal=4611686018427387911 cpl=3 receive=refuse
OEM reserve pid=7 canal=4611686018427387911 unite=fed91000 incarnation=1 epoque=1 did=1 index=6 pages=258 tables=5 premier=14000000 dernier=13f10000
FERME depot pid=7 canal=4611686018427387911 titre=SEND incarnation=1 epoque=1
AMONT attache pid=7 canal=4611686018427387911 incarnation=1 epoque=1 decision=oui motif=ok
AMONT reprise pid=7 refuse=true
REMISE piece pid=7 canal=4611686018427387911 seconde=refusee
FERME preuve pid=7 source=0 issue=Ok(())
FERME genese pid=7 reprise=false
FERME controle pid=7 canal=4611686018427387911 paire=true piece=true efi=8 reprise=11 bornes=46 decision=true
FERME retour pid=7 titre=true eligible=true conserve=true
FERME rejeu pid=7 refuse=true
PROC pid=7 niveau=Ring3 pc=0x1000100 sortie=0
FERME acteur pid=8 canal=4611686018427387912 cpl=3 receive=refuse
FERME tiers pid=8 canal=4611686018427387912 ancien=7 ancien_titre=false reprise=false
PROC pid=8 niveau=Ring3 pc=0x1000100 sortie=0
FERME bilan pid=7 unite=fed91000 pages=258 tables=5 index=Some((6, 86)) contexte=false route=false seq=0 voisin=true depots=0 rendu=false premier=14000000 dernier=13f10000
FERME fin cas=amont-ok-tgp
SMP arret motif=normal coordinateur=0 attendus=0x1 en_ligne=0x1 ack=0x1 absents=0x0 muets=0x0"""
        bilan = rejets(texte, "amont-ok-tgp")
        self.assertGreater(bilan["attribution"], 0)
        self.assertEqual(bilan["lancement"], 3)
        self.assertEqual(bilan["renommage"], 23)

    def test_incomplet(self):
        for cas in CAS:
            for texte in ("", "FERME debut cas=" + cas, "PROC pid=1 niveau=Ring3 pc=0x100017a sortie=0"):
                refuser(texte, cas, "Absence de décision")
        for marque in ("OEM publication", "SMP arret motif=normal", "Panique", "PROC pid=3"):
            self.assertRaises(ValueError, evenements, marque + "\nFERME debut cas=amont-ok-tgp")

    def test_ordre(self):
        marques = ["AMONT efi", "NovaOS v0.26.11", "AMONT bsp", "FERME debut x", "FERME debut x"]
        texte = "\r\nIPC diagnostic\r\n".join(marques)
        self.assertEqual(evenements(texte), marques)
        self.assertRaises(ValueError, evenements, texte + "\nNovaOS v0.26.11")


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
