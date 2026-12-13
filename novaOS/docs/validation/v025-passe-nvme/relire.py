# SPDX-License-Identifier: MIT
"""Relire les essais Darwin du parcours PCI et du voisin NVMe sans ouvrir le moindre périphérique."""
from hashlib import sha256
import json
from pathlib import Path
import re
from runpy import run_path
import sys

ICI = Path(__file__).resolve().parent
projection = run_path(str(ICI.parent / "v025-projection-nvme/relire.py"))
ancien = projection["ancien"]
passe = run_path(str(ICI.parents[2] / "tests/vtd_natif/passe_nvme.py"))
exiger = ancien["exiger"]
OS = "f991c2d81d0581bc63c682380f68180b590dbaac"
NOYAU = "618f627e28e6b7d5a372501da6679ef14873dd4d"


def relire(rep):
    def lire(nom):
        if nom.startswith(("pre", "historique-", "base-")) or nom == "verrous":
            return (rep / nom).read_text(encoding="utf-8")
        return (rep / "final" / nom).read_text(encoding="utf-8")

    def initial(nom):
        return (rep / nom).read_text(encoding="utf-8")

    def composants(nom, os, noyau):
        recu = json.loads(lire(nom))
        exiger(len(recu) == 10 and recu["novaOS"] == os
               and recu["novaKernel"]["commit"] == noyau, nom)
        return {k: v["commit"] for k, v in recu.items() if k != "novaOS"}

    base = composants("base-recu.json", "9448c86b11ecbdb4c8a6f9f1992c7c926d9517fa", "9c6c996a22343a7ec6fb8ca0547d6c2ee98f5629")
    exiger(composants("recu.json", OS, NOYAU) == dict(base, novaKernel=NOYAU), "composition")
    premier = json.loads(initial("recu.json"))
    exiger(premier["novaOS"] == "e8231e13684053de22bbab5cf6b10c25c48172bf" and
           premier["novaKernel"]["commit"] == "157b7bc16b6bf5d24197bb7ef62daf75938362c5", "premier assemblage")
    exiger(initial("types-verif.log").count("warning: unexpected `cfg` condition name: `emprunt_nvme`") == 8,
           "premiers avertissements")
    exiger(initial("trajets.log") == lire("trajets.log"), "verdicts sur dossiers")
    print("Huit avertissements de sélection du banc sur le premier candidat, aucun sur le profil corrigé.")
    avant, apres = ({p: s for s, p in (l.split("  ") for l in lire(n).splitlines())}
                    for n in ("verrous", "verrous-final"))
    exiger(len(avant) == 9 and avant.keys() == apres.keys() and
           {k for k in avant if avant[k] != apres[k]} == {"components/novakernel.lock.json"}, "verrous")
    # Les sept sources NovaOS et les deux sources fournisseur sont éprouvées
    # ensemble dans la dernière présérie et réassemblées depuis Git.
    for nom in ("raccords.sha256", "noyau.sha256"):
        lignes = lire(nom).splitlines()
        exiger(len(lignes) == (7 if nom.startswith("raccords") else 2), nom)
        for ligne in lignes:
            exiger(ligne in lire("pre4.log").splitlines()[:9], ligne)
    premier = lire("pre1.log")
    exiger("assertion failed: UNITES.lock().is_empty()" in premier and
           "42 passed; 1 failed;" in premier and "cas=Conforme presents=4 absents=224" in premier,
           "première divergence du témoin sans référence")
    for nom, n in (("froid", 20), ("reservation", 62), ("continuite", 1), ("cooperation", 70),
                   ("emprunt", 43), ("pre2", 43), ("pre3", 43), ("pre4", 43)):
        journal = lire(nom + ".log")
        exiger(journal.count("test result:") == 2 and
               journal.count(f"test result: ok. {n} passed; 0 failed;") == 2, nom)
    courant = lire("emprunt.log")
    for nom in ("pre2.log", "pre3.log", "pre4.log", "emprunt.log"):
        projection["verifier_parcours"](lire(nom))
    projection["contredire"](courant)
    for journal in (lire("pre3.log"), initial("emprunt.log"), lire("pre4.log")):
        passe["verifier"](journal)
    passe["relire"](courant, lire("r05.log"))
    exiger("34 mutations de journaux rejetées." in lire("passes.log"), "lecteur sur produits")
    exiger([l.split("passe NVMe cas=")[1] for l in courant.splitlines() if "passe NVMe cas=" in l]
           == [l.split("passe NVMe cas=")[1] for l in lire("pre4.log").splitlines() if "passe NVMe cas=" in l],
           "mêmes scénarios de la présérie au candidat")
    print("Nominal 228 visites et 231 retraits. Pont 484 visites et 487 retraits, référence absente.")
    for cle in ("titres", "affectation", "mutations", "contredire"):
        ancien[cle](courant)
    print("Projection antérieure par ISA, 32 parcours, 83 emprunts, 2 retours complets, 15 refus en entrée et 15 au retour")
    print("Cinq filiations dont une complète sans stockage actuel. Index PI et position vérifiés séparément.")
    for cle in ("relais", "voisin"):
        print(ancien["ancien"]["historique"][cle](lire("froid.log")))

    produits = {p: s for s, p in (l.split("  ") for l in lire("produits").splitlines())}
    exiger(len(produits) == 12 and all(re.fullmatch("[a-f0-9]{64}", s)
                                      for s in produits.values()), "produits")
    for cpu in ("aarch64", "x86_64"):
        for mode, nombre in (("continuite", 2), ("froid", 7), ("emprunt", 13)):
            journal = lire(mode + ".log")
            exiger(len(re.findall("^" + cpu + r" \w+ E\d{4}$", journal, re.M)) == nombre, cpu)
            exiger(journal.splitlines().count(cpu + " " + produits[f"OS-build/{mode}/{cpu}"]) == 1, cpu)
        cinq = lire(f"5u-{cpu}.log")
        exiger("test result: ok. 25 passed; 0 failed;" in cinq, "5U " + cpu)
        for test in ("exclusions_avant_et_apres_traduction", "refus_si_sata_change",
                     "racine_partagee_lie_aussi_irq", "dormante_sans_cession"):
            exiger(test in cinq, test)
        exiger(courant.count(cpu + " projection_perimee E0505") == 1, "emprunt périmé " + cpu)
        for cfg in ("passe_double E0382", "passe_echappee E0521"):
            exiger(courant.count(cpu + " " + cfg) == 1, cpu + " " + cfg)
        amont = lire(f"amont-{cpu}.log")
        exiger("test result: ok. 24 passed; 0 failed;" in amont and
               "arbre_imbrique_et_dernier_octet ... ok" in amont and
               "populations_entieres ... ok" in amont, "tests amont " + cpu)
    exiger(lire("cooperation.log").count("voisin_depuis_remise_jusqu_au_rendu ... ok") == 2,
           "voie de référence")
    for test in ("avant_controleur", "fermeture_et_quarantaine", "retrait_sans_confusion_de_bail"):
        exiger(courant.count("::titulaire_" + test + " ... ok") == 2, test)
    for profil in ("verif", "nvme-lab", "vtd-lab", "net-q35-lab"):
        journal = lire("types-" + profil + ".log")
        exiger("Finished" in journal and "SIGABRT" not in journal and "error[" not in journal
               and "unexpected `cfg`" not in journal, profil)
    exiger(len(set(lire("exclusions.log").splitlines())) == 13, "exclusions")
    exiger("48 sélecteurs" in lire("abi") and lire("abi").count("\nOK\n") == 2, "registre")
    trajets = json.loads(lire("trajets.log"))
    for famille, n in (("TGP", 40), ("ALX", 30)):
        t = trajets[famille]
        exiger(t["admission"] is False and n == len(t["trajets"])
               and all(x["verdict"] == "refus_alias_non_etablis" for x in t["trajets"]), famille)
        exiger(("GM107" in t["exclusions"]) == (famille == "ALX"), "GM107")
        print(famille, n, "refus sur dossier")
    for isa in ("arm64", "x86_64"):
        bilan = lire("historique-" + isa)
        exiger(sha256(bilan.encode()).hexdigest() == "2b58cb4884753373e444ff885fe03496a63b0ba26d9c0939f687d56b8ee76337", "relecture antérieure " + isa)
    print("Bilan antérieur revérifié. Aucune nouvelle VM.")
    for nom in ("pre2-r05.log", "pre3-r05.log", "pre4-r05.log"):
        exiger(lire(nom) == lire("r05.log"), nom)
    print("R05 5725 seul, géométrie locale de 16 Kio concordante. 14 copies et 6 contradictions rejetées.")


if __name__ == "__main__":
    relire(Path(sys.argv[1]))
