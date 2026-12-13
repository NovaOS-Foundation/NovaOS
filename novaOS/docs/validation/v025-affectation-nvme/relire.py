# SPDX-License-Identifier: MIT
"""Relire les essais Darwin de l'affectation du BAR NVMe sans ouvrir le moindre périphérique."""
from hashlib import sha256
import json
from pathlib import Path
import re
from runpy import run_path
import sys

ICI = Path(__file__).resolve().parent
ancien = run_path(str(ICI.parent / "v025-emprunt-nvme/relire.py"))
exiger = ancien["exiger"]
OS = "2d041c3653b0dbe4b670671e2cdb9209b6d9e831"
NOYAU = "d6e0c8ec45e78f32f8a75e7744ee221a2e83a993"
SONDE = "669c6689e8604bd2e813e592327a828244244bd93cc2399aeb92cd1a993c4bb7"
SONDE_OK = "titres avec route references=[true, false, false, false, false, false]"


def titres(journal):
    # Le témoin fixe les droits du dernier fragment indépendamment du moteur.
    # Les trois listes complètes doivent arriver au refus de route.
    attendu = {}
    for motif, groupes in (
        ("Titres(Absente)", {0: "Absence"}),
        ("Titres(Invalide)", {0: "Vide", 1: "Prefixe", 2: "Trou Chevauchement",
                              3: "Derniere Fonction Segment Domaine Epoque Depassement"}),
        ("Route", {1: "Integral", 2: "Adjacent", 3: "Fractionne"}),
    ):
        for nombre, noms in groupes.items():
            for nom in noms.split():
                attendu[nom] = (f"cpu=8192 pci=16384 plages={nombre} motif={motif} appels=1 "
                                'bornes=[0, 0, 0, 0] issue=Err("reference NVMe absente") bilan=(0, 0)')
    blocs = re.split(r"^(aarch64|x86_64) [a-f0-9]{64}$", journal, flags=re.M)
    exiger(blocs[1::2] == ["aarch64", "x86_64"], "ISA des titres")
    exiger(journal.count("titres NVMe cas=") == 28 and journal.count("partitions NVMe ") == 4
           and journal.count("titres avec route ") == 2, "multiplicité")
    for cpu, bloc in zip(blocs[1::2], blocs[2::2]):
        lignes = re.findall(r"titres NVMe cas=(\w+) (.+)$", bloc, re.M)
        exiger(len(lignes) == 14 and dict(lignes) == attendu, "refus ou effet " + cpu)
        exiger(bloc.count("::titres_nvme_q35_avant_route ... provenance NVMe gestion=") == 1
               and bloc.count("::titres_nvme_bornes_inclusives_et_registre_ordonne ... ok") == 1
               and bloc.count("::refus_avant_de_livrer_une_reference_nvme_partielle ... " + SONDE_OK + "\n") == 1,
               "sonde " + cpu)
        for pages in (4, 8):
            n = 2 ** (pages - 1)
            ligne = f"partitions NVMe cpu=8192 pci={4096 * pages} completes={n} lacunes={n}\n"
            exiger(bloc.count(ligne) == 1, "partitions " + cpu)
    ancien["emprunt"](journal)
    for cle in ("relais", "voisin"):
        ancien["historique"][cle](journal)


def contredire(journal):
    changements = (
        ("cpu=8192 pci=16384", "cpu=16384 pci=16384"),
        ("motif=Titres(Absente)", "motif=Route"),
        ("motif=Titres(Invalide)", "motif=Titres(Absente)"),
        ("motif=Route appels=1", "motif=Route appels=2"),
        ("appels=1 bornes=[0", "appels=1 bornes=[1"),
        ("bilan=(0, 0)", "bilan=(1, 0)"),
        ("plages=3 motif=Route", "plages=3 motif=Titres(Invalide)"),
        ("cas=Segment cpu=", "cas=Fonction cpu="),
        ("completes=128 lacunes=128", "completes=128 lacunes=127"),
        (SONDE_OK, SONDE_OK.replace("false", "true", 1)),
        ("relais cas=Rupture ", "relais cas=Conforme "),
        ("RetourDerniere bornes=[1, 1, 1, 0]", "RetourDerniere bornes=[1, 1, 1, 1]"),
    )
    for source, autre in changements:
        exiger(source in journal, "mutation sans cible " + source)
        try:
            titres(journal.replace(source, autre, 1))
        except ValueError:
            continue
        raise ValueError("mutation acceptée " + source)
    print(len(changements), "mutations des résultats hôtes rejetées")


def affectation(journal):
    # Oracle indépendant des injections et de la valeur renvoyée par examiner.
    essais = {}
    appels = 0
    for motif, cas in (
        ("None", "Conforme Mot64 Adjacent"),
        ("Some(SansAffectation)", "Absence"),
        ("Some(Affectation)", "DemiHaute Index Fonction Destinataire Derniere SansZone Debordement"),
        ("Some(Periode)", "Epoque Demarrage"),
        ("Some(Route)", "SansRoute"),
    ):
        for nom in cas.split():
            for cible in ("Entree", "Retour"):
                ok = motif == "None"
                n = 4 if ok or cible == "Retour" else 1
                bornes = [1] * 4 if ok else [1, 1, 1, 0] if n == 4 else [0] * 4
                issue = "Ok(())" if ok else 'Err("reference NVMe absente")'
                essais[nom, cible] = f"appels={n} motif={motif} bornes={bornes} issue={issue}"
                appels += n
    exiger(len(essais) == 28 and appels == 79, "cardinalité de la recette")
    complements = [
        "provenance NVMe gestion=false origine=false motif=SansAffectation",
        "provenance NVMe gestion=true origine=false motif=Origine",
        *(f"limite affectation NVMe bits={n} dernier={2**n-1} exact=None debordement=Some(Affectation)"
          for n in (32, 64)),
        *(f"champs affectation NVMe cas={nom} motif=Some({motif})"
          for motif, noms in (("Periode", "Producteur Titulaire"),
                              ("Affectation", "TailleCPU Translation AutreBase"))
          for nom in noms.split()),
    ]
    blocs = re.split(r"^(aarch64|x86_64) [a-f0-9]{64}$", journal, flags=re.M)
    exiger(blocs[1::2] == ["aarch64", "x86_64"] and not re.search(
        r"(?:provenance|affectation) NVMe ", blocs[0]), "architectures")
    for cpu, bloc in zip(blocs[1::2], blocs[2::2]):
        lignes = re.findall(r"(?<!champs )affectation NVMe cas=(\w+) cible=(\w+) (.+)$", bloc, re.M)
        exiger(len(lignes) == 28 and {(x, y): z for x, y, z in lignes} == essais, "bornes " + cpu)
        exiger(bloc.count("affectation NVMe ") + bloc.count("provenance NVMe ") == 37
               and all(bloc.splitlines().count(x) + bloc.count(" ... " + x + "\n") == 1
                       for x in complements), "compléments " + cpu)
        exiger(bloc.count("::affectation_controlee_a_l_entree_et_au_retour ... affectation NVMe ") == 1
               and bloc.count("::limites_inclusives_sur_copie_de_l_emprunt ... limite affectation NVMe ") == 1,
               "raccord " + cpu)


def mutations(journal):
    changements = (
        ("DemiHaute cible=Entree appels=1", "DemiHaute cible=Entree appels=0"),
        ("Index cible=Entree", "Index cible=Retour"),
        ("Derniere cible=Retour appels=4", "Derniere cible=Retour appels=3"),
        ("SansRoute cible=Retour appels=4 motif=Some(Route)", "SansRoute cible=Retour appels=4 motif=None"),
        ("Epoque cible=Retour appels=4 motif=Some(Periode)", "Epoque cible=Retour appels=4 motif=Some(Route)"),
        ("cas=Fonction cible=Entree", "cas=Destinataire cible=Entree"),
        ("Demarrage cible=Retour", "Demarrage cible=Entree"),
        ("Some(Affectation) bornes=[1, 1, 1, 0]", "Some(Affectation) bornes=[1, 1, 1, 1]"),
        ("Mot64 cible=Entree appels=4 motif=None", "Mot64 cible=Entree appels=4 motif=Some(Titres)"),
        ("gestion=false origine=false", "gestion=true origine=false"),
        ("bits=32 dernier=4294967295", "bits=32 dernier=4294967296"),
        ("bits=64 dernier=18446744073709551615", "bits=64 dernier=0"),
        ("Translation motif=Some(Affectation)", "Translation motif=None"),
        ("TailleCPU motif=Some(Affectation)", "TailleCPU motif=Some(Route)"),
    )
    for source, autre in changements:
        exiger(source in journal, "mutation sans cible " + source)
        try:
            affectation(journal.replace(source, autre, 1))
        except ValueError:
            continue
        raise ValueError("mutation acceptée " + source)
    print(len(changements), "mutations d'affectation rejetées")


def relire(rep):
    def lire(nom):
        return (rep / nom).read_text(encoding="utf-8")

    def composants(nom, os, noyau):
        recu = json.loads(lire(nom))
        exiger(len(recu) == 10 and recu["novaOS"] == os
               and recu["novaKernel"]["commit"] == noyau, nom)
        return {k: v["commit"] for k, v in recu.items() if k != "novaOS"}

    base = composants("base-recu.json", "19e47e1e249a9d8c5f0d3dcf0cedfda8d174eb4d", "928ee657524def2ff503b43b5205fc005991c4f9")
    exiger(composants("recu.json", OS, NOYAU) == dict(base, novaKernel=NOYAU), "composition")
    avant, apres = ({p: s for s, p in (l.split("  ") for l in lire(n).splitlines())}
                    for n in ("verrous", "verrous-final"))
    exiger(len(avant) == 9 and avant.keys() == apres.keys() and
           {k for k in avant if avant[k] != apres[k]} == {"components/novakernel.lock.json"}, "verrous")
    probe = "  novaOS/tests/vtd_natif/affectation_nvme.rs"
    exiger(sha256((ICI.parents[2] / "tests/vtd_natif/affectation_nvme.rs").read_bytes()).hexdigest() == SONDE
           and all(SONDE + probe in lire(n).splitlines() for n in ("pre1.log", "pre2.log", "raccords.sha256")),
           "identité de la sonde")
    for nom, n in (("froid", 20), ("reservation", 62), ("continuite", 1), ("cooperation", 70),
                   ("emprunt", 39), ("pre1", 38), ("pre2", 39), ("pre-froid", 20)):
        journal = lire(nom + ".log")
        exiger(journal.count("test result:") == 2 and
               journal.count(f"test result: ok. {n} passed; 0 failed;") == 2, nom)
    titres(lire("pre1.log"))
    courant = lire("emprunt.log")
    titres(courant)
    affectation(lire("pre2.log"))
    affectation(courant)
    mutations(courant)
    print("Par ISA, 28 parcours, 79 emprunts, 6 retours complets, 11 refus en entrée et 11 au retour")
    print("Par ISA, 1 absence et 10 listes invalides avant la route, 3 refus sur la route")
    print("136 partitions complètes, 136 sans route, 136 omissions de dernière page")
    for cle in ("relais", "voisin"):
        print(ancien["historique"][cle](lire("froid.log")))
    contredire(courant)

    produits = {p: s for s, p in (l.split("  ") for l in lire("produits").splitlines())}
    exiger(len(produits) == 14 and all(re.fullmatch("[a-f0-9]{64}", s)
                                      for s in produits.values()), "produits")
    for cpu in ("aarch64", "x86_64"):
        for mode, nombre in (("continuite", 2), ("froid", 7), ("emprunt", 10)):
            journal = lire(mode + ".log")
            exiger(len(re.findall("^" + cpu + r" \w+ E\d{4}$", journal, re.M)) == nombre, cpu)
            exiger(journal.splitlines().count(cpu + " " + produits[f"OS-build/{mode}/{cpu}"]) == 1, cpu)
        cinq = lire(f"5u-{cpu}.log")
        exiger("test result: ok. 25 passed; 0 failed;" in cinq, "5U " + cpu)
        for test in ("exclusions_avant_et_apres_traduction", "refus_si_sata_change",
                     "racine_partagee_lie_aussi_irq", "dormante_sans_cession"):
            exiger(test in cinq, test)
    exiger(lire("dmar.log").count("DMAR privee conforme ") == 4 and
           lire("dmar.log").count("test result: ok. 1 passed; 0 failed;") == 2, "DMAR")
    exiger(lire("cooperation.log").count("voisin_depuis_remise_jusqu_au_rendu ... ok") == 2,
           "voie de référence")
    for test in ("avant_controleur", "fermeture_et_quarantaine", "retrait_sans_confusion_de_bail"):
        exiger(courant.count("::titulaire_" + test + " ... ok") == 2, test)
    perimetre = lire("perimetre.log")
    exiger(perimetre.count("source=false alias=false couverture=None NVMe=None epoque=None "
                           'refus=Some("source de perimetre absente")') == 2
           and perimetre.count("test result: ok. 1 passed; 0 failed;") == 2, "périmètre")
    for profil in ("verif", "nvme-lab", "vtd-lab", "net-q35-lab"):
        journal = lire("types-" + profil + ".log")
        exiger("Finished" in journal and "SIGABRT" not in journal and "error[" not in journal, profil)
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
        exiger(sha256(bilan.encode()).hexdigest() == "a1df28d3d61df6aad8d3989c7bcde5fab159c34b21d2bdbecd2785cb3022507e", "relecture antérieure " + isa)
    print("Bilan antérieur revérifié. Aucune nouvelle VM.")
    exiger(lire("r05.log").splitlines() == [
        ligne for cpu in ("aarch64", "x86_64") for ligne in (
            cpu + " 52a257efaa4d2d2f01caa119df223ada261858c8585bbb3dbe38238eee3b0d7f",
            "R05 racine fenetres=3 couverture=1 omission=refus",
            "R05 pont fenetres=1 couverture=1 omission=refus",
            "R05 BAR0 mots=6 bits=64 octets=16384 admission=absente")], "géométrie figée")
    print("R05 Dynabook, 16 Kio concordants, deux omissions refusées par ISA, aucune admission")


if __name__ == "__main__":
    relire(Path(sys.argv[1]))
