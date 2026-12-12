# SPDX-License-Identifier: MIT
"""Contre-épreuves du lecteur sur les séries brutes, sans démarrage ni écriture."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import runpy
import sys
import unittest

from lire_remise_invitee import CAS, FERMETURES, SOURCES, Serie, evenements, exiger, relire, selection


def charger(racine, cas):
    brut = (racine / cas / "serie.log").read_bytes()
    return brut.decode(errors="replace"), hashlib.sha256(brut).hexdigest()


def sortie_acteur(acteur):
    """Recouper le PC de retour de PROCESS_EXIT(0) de ce témoin x86_64.

    La séquence est propre au produit qualifié. Un changement de code impose
    de revoir ce site dans le nouvel ELF avant de lui attribuer les sorties.
    """
    lecteur = Path(__file__).resolve().parents[2] / "docs/validation/v025-reception-elf/analyser.py"
    elf, octets, _ = runpy.run_path(str(lecteur))["lire"](acteur)
    exiger(elf["type"] == 2 and elf["isa"] == 62 and elf["entry"] == 0x1000000, "Acteur x86_64")
    texte, = [s for s in elf["load"] if s["flags"] & 1]
    exiger(texte["flags"] == 5 and texte["va"] == elf["entry"], "Texte RX du témoin")
    corps = octets[texte["offset"]:texte["offset"] + texte["filesz"]]
    # mov eax, PROCESS_EXIT puis xor edi,edi / esi,esi / edx,edx et syscall.
    fin = bytes.fromhex("b8 04 00 01 00 31 ff 31 f6 31 d2 0f 05")
    exiger(corps.count(fin) == 1, "Site de sortie normale de l'acteur")
    return elf["sha256"], format(texte["va"] + corps.index(fin) + len(fin), "x")


def refuser(texte, cas, raison):
    try:
        relire(texte, cas)
    except ValueError:
        return
    raise AssertionError((cas, "Mutation acceptée", raison))


def rejets(texte, cas):
    lignes = evenements(texte)
    bilan = {}

    def refutation(nature, modifie, nom=cas):
        exiger(nom != cas or modifie != lignes, "Mutation vide")
        refuser("\n".join(modifie), nom, nature)
        bilan[nature] = bilan.get(nature, 0) + 1

    def remplacer(i, apres, nature):
        refutation(nature, lignes[:i] + [apres] + lignes[i+1:])

    for i, ligne in enumerate(lignes):
        refutation("omission", lignes[:i] + lignes[i+1:])
        refutation("doublon", lignes[:i] + [ligne] + lignes[i:])
        if i:
            refutation("ordre", lignes[:i-1] + [ligne, lignes[i-1]] + lignes[i+1:])
        for m in re.finditer(r"\b(true|false)\b", ligne):
            faux = "false" if m[1] == "true" else "true"
            remplacer(i, ligne[:m.start()] + faux + ligne[m.end():], "verdict")
        for m in re.finditer(r"\b(pid|canal|ancien|incarnation|epoque|did|pages|tables|seq|"
                             r"source|efi|reprise|bornes|cpl|sortie|depots)=(\d+)\b", ligne):
            v = str(int(m[2]) + 1)
            nature = "identite" if m[1] in ("pid", "canal", "ancien") else "mesure"
            remplacer(i, ligne[:m.start(2)] + v + ligne[m.end(2):], nature)
        for avant, apres in (
            ("titre=SEND", "titre=RECEIVE"),
            ("receive=refuse", "receive=accepte"), ("niveau=Ring3", "niveau=Ring0"),
            ("origine=noyau-ram", "origine=firmware"), ("seconde=refusee", "seconde=acceptee"),
            ("unite=fed91000", "unite=fed92000"), ("index=6 ", "index=7 "),
            ("index=Some((6, 86))", "index=Some((6, 87))"),
            ("phase=avant", "phase=retour"), ("phase=retour", "phase=avant"),
            ("motif=retrait", "motif=sortie"), ("motif=sortie", "motif=retrait"),
        ):
            if avant in ligne:
                remplacer(i, ligne.replace(avant, apres), "attribution")
        if ligne.startswith(("OEM reserve ", "FERME bilan ")):
            m = re.search(r"premier=([0-9a-f]+) dernier=([0-9a-f]+)$", ligne)
            for autre in ("0", "1001", m[1], format(int(m[2], 16) + 4096, "x")):
                remplacer(i, ligne[:m.start(2)] + autre, "cadre")
        if ligne.startswith("FERME preuve "):
            faux = 'Err("titre perime")' if ligne.endswith("Ok(())") else "Ok(())"
            remplacer(i, ligne.partition(" issue=")[0] + " issue=" + faux, "issue")
        if ligne.startswith("FERME bilan "):
            for parasite in ("OEM publication pid=1 issue=Publie", " OEM QI n=1",
                             "OEM armement pid=1", "Panique", "FERME inconnu"):
                refutation("interdit", lignes[:i] + [parasite] + lignes[i:])
    for autre in CAS:
        if autre != cas:
            refutation("cas", lignes, autre)
            # Une substitution de nom aux deux bornes doit rester discernable
            # par la provenance, la phase de fermeture et les observations.
            refutation("renommage", [x.replace(cas, autre) for x in lignes], autre)
    return bilan


def campagne(racine, demandes, acteur=None):
    resultat = {}
    if acteur is not None:
        empreinte, pc = sortie_acteur(acteur)
    for cas in selection(demandes):
        texte, sha = charger(racine, cas)
        bilan = relire(texte, cas)
        if acteur is not None:
            entrees = json.loads((racine / cas / "entrees.json").read_bytes())
            exiger(entrees["acteur.elf"] == empreinte and bilan["pc"] == pc,
                   (cas, "ELF de l'acteur ou PC de sortie"))
        resultat[cas] = dict(sha256=sha, bilan=bilan, rejets=rejets(texte, cas))
    return resultat


class Lecture(unittest.TestCase):
    def test_selection(self):
        self.assertEqual(len(CAS), 26)
        self.assertEqual(set(SOURCES[x].numero for x in SOURCES), set(range(9)))
        self.assertEqual(len(FERMETURES), 4)
        self.assertEqual(selection([]), list(CAS))
        for cas in CAS:
            self.assertEqual(selection([cas]), [cas])
        for mauvais in (["ferme-ok-tgp"]*2, ["mix-tt-tgp"], ["ferme-ok-alx", "alx"]):
            self.assertRaises(ValueError, selection, mauvais)

    def test_incomplet(self):
        for cas in CAS:
            for texte in ("", "FERME debut cas=" + cas, "PROC pid=1 niveau=Ring3 pc=0x100017a sortie=0"):
                refuser(texte, cas, "Absence de décision")
        for marque in ("OEM publication", "SMP arret motif=normal", "Panique", "PROC pid=3"):
            self.assertRaises(ValueError, evenements, marque + "\nFERME debut cas=ferme-ok-tgp")

    def test_ordre(self):
        marque = "FERME debut x"
        self.assertEqual(evenements("IPC diagnostic\n" + marque + "\nSMP diagnostic cpu=0"), [marque])
        for ajout in ("SMP FPU x86 ", "NovaOS v"):
            self.assertRaises(ValueError, evenements, (ajout + "\n") * 2 + marque)
        self.assertRaises(ValueError, evenements, " OEM QI n=1\n" + marque)

    def test_titre(self):
        # Fragments pour vérifier le lecteur uniquement, sans attribution de preuve invitée.
        def acteur(pid, cle):
            message = f"FERME acteur pid={pid} canal={cle} cpl=3 receive=refuse"
            s = Serie("FERME debut x\n" + message)
            s.attendre("FERME debut x")
            return s.acteur()

        debut = (1 << 62) + 1
        self.assertEqual(acteur(1, debut), (1, debut))
        for pid, cle in ((0, debut), (1 << 63, debut), (1, 0), (1, debut - 1), (1, 1 << 63)):
            self.assertRaises(ValueError, acteur, pid, cle)


if __name__ == "__main__":
    if len(sys.argv) == 1:
        unittest.main()
    else:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("racine", type=Path)
        parser.add_argument("cas", nargs="*")
        parser.add_argument("--acteur", type=Path, required=True)
        args = parser.parse_args()
        print(json.dumps(campagne(args.racine, args.cas, args.acteur), indent=2, sort_keys=True))
