# SPDX-License-Identifier: MIT
"""Relire les essais Darwin du parcours PCI et du voisin NVMe sans ouvrir le moindre périphérique."""
from hashlib import sha256
import json
from pathlib import Path
import re
from runpy import run_path
import sys

ICI = Path(__file__).resolve().parent
ancien = run_path(str(ICI.parent / "v025-affectation-nvme/relire.py"))
exiger = ancien["exiger"]
OS = "a24d033596c36f292681db9c143de7fc53dcf73e"
NOYAU = "9c6c996a22343a7ec6fb8ca0547d6c2ee98f5629"


def verifier_parcours(journal):
    groupes = (
        ("None", "Conforme"),
        ("Some(Parcours)", "Tardif Tronque Emplacement"),
        ("Some(Incertitude)", "Incertain VoisinIncertain"),
        ("Some(Projection)", "ParentOmis Translation TranslationRacine Taille Identite"),
        ("Some(Periode)", "SansEpoque Epoque"),
        ("Some(SansAffectation)", "SansStockage"),
        ("Some(Titres(Absente))", "SansTitres"),
        ("Some(Route)", "SansRoute"),
    )
    local = {
        "ParentOmis": "route BAR0 incomplete", "Incertain": "corroboration NVMe incertaine",
        "Translation": "titre BAR0 ambigu", "TranslationRacine": "translation PCI incertaine",
        "Emplacement": "decodeur vif sans borne",
    }
    couples = {}
    appels = 0
    for motif, noms in groupes:
        for cas in noms.split():
            for cible, rang in (("Entree", 0), ("Retour", 3)):
                n = 4 if motif == "None" else rang + 1
                bornes = [1] * 4 if motif == "None" else [1] * rang + [0] * (4 - rang)
                issue = "Ok(())" if motif == "None" else 'Err("reference NVMe absente")'
                premier = f'Some("{local[cas]}")' if cas in local else "None"
                apres = "false" if cas == "Emplacement" else "true"
                cle = f"geometrie NVMe cas={cas} rang={rang} local={premier} apres={apres}"
                couples[cle] = (f"projection NVMe cas={cas} cible={cible} appels={n} "
                                f"motif={motif} bornes={bornes} issue={issue}")
                appels += n
    exiger(len(couples) == 32 and appels == 83, "cardinalité")
    filiation = {
        "Complet local=None global=Some(SansAffectation)",
        'Parent local=Some("fonction PCI absente") global=Some(Projection)',
        'SansPont local=Some("route BAR0 incomplete") global=Some(Parcours)',
        'SansRacine local=Some("route BAR0 incomplete") global=Some(Projection)',
        'Derniere local=Some("alias BAR0") global=Some(Projection)',
    }
    blocs = re.split(r"^(aarch64|x86_64) [a-f0-9]{64}$", journal, flags=re.M)
    exiger(blocs[1::2] == ["aarch64", "x86_64"] and not re.search(
        r"(geometrie|projection|filiation) NVMe ", blocs[0]), "architectures")
    for cpu, bloc in zip(blocs[1::2], blocs[2::2]):
        lignes = re.findall(r"(geometrie NVMe .+)\n(projection NVMe .+)$", bloc, re.M)
        exiger(len(lignes) == bloc.count("geometrie NVMe ") == bloc.count("projection NVMe ") == 32
               and dict(lignes) == couples, "ordre ou motifs " + cpu)
        parents = re.findall(r"filiation NVMe cas=(.+)$", bloc, re.M)
        exiger(len(parents) == bloc.count("filiation NVMe ") == 5 and set(parents) == filiation,
               "filiation " + cpu)
        for test in ("appel_pi_separe_de_la_position ... ok", "filiation_et_couvertures_independantes ... ",
                     "parcours_global_avant_reference ... "):
            exiger(bloc.count("::projection::" + test) == 1, test)


def contredire(journal):
    changements = (
        ("Tardif rang=0 local=None", "Tardif rang=0 local=Some(erreur)"),
        ("Tronque rang=3 local=None apres=true", "Tronque rang=3 local=None apres=false"),
        ("Emplacement rang=0", "Emplacement rang=3"),
        ("Incertain cible=Entree appels=1 motif=Some(Incertitude)", "Incertain cible=Entree appels=1 motif=None"),
        ("VoisinIncertain rang=0", "Incertain rang=0"),
        ('Translation rang=0 local=Some("titre BAR0 ambigu")', 'Translation rang=0 local=None'),
        ("TranslationRacine cible=Retour", "Translation cible=Retour"),
        ("Taille cible=Retour appels=4 motif=Some(Projection)", "Taille cible=Retour appels=4 motif=Some(Titres)"),
        ("projection NVMe cas=Epoque cible=Retour", "projection NVMe cas=Epoque cible=Entree"),
        ("SansStockage cible=Entree appels=1", "SansStockage cible=Entree appels=0"),
        ("SansTitres cible=Retour appels=4", "SansTitres cible=Retour appels=3"),
        ("projection NVMe cas=SansRoute cible=Retour appels=4 motif=Some(Route)",
         "projection NVMe cas=SansRoute cible=Retour appels=4 motif=Some(Projection)"),
        ("projection NVMe cas=Conforme cible=Entree appels=4 motif=None bornes=[1, 1, 1, 1]",
         "projection NVMe cas=Conforme cible=Entree appels=4 motif=None bornes=[1, 1, 1, 0]"),
        ('Parent local=Some("fonction PCI absente")', 'Parent local=None'),
        ('SansPont local=Some("route BAR0 incomplete")', 'SansPont local=None'),
        ("SansRacine local=", "SansPont local="),
        ('Derniere local=Some("alias BAR0")', "Derniere local=None"),
    )
    for source, autre in changements:
        exiger(source in journal, "mutation sans cible " + source)
        try:
            verifier_parcours(journal.replace(source, autre, 1))
        except ValueError:
            continue
        raise ValueError("mutation acceptée " + source)
    print(len(changements), "mutations du raccord rejetées")


def relire(rep):
    def lire(nom):
        return (rep / nom).read_text(encoding="utf-8")

    def composants(nom, os, noyau):
        recu = json.loads(lire(nom))
        exiger(len(recu) == 10 and recu["novaOS"] == os
               and recu["novaKernel"]["commit"] == noyau, nom)
        return {k: v["commit"] for k, v in recu.items() if k != "novaOS"}

    base = composants("base-recu.json", "fe8067642d11a8932d8bce67c84d3703b677904e", "d6e0c8ec45e78f32f8a75e7744ee221a2e83a993")
    exiger(composants("recu.json", OS, NOYAU) == dict(base, novaKernel=NOYAU), "composition")
    avant, apres = ({p: s for s, p in (l.split("  ") for l in lire(n).splitlines())}
                    for n in ("verrous", "verrous-final"))
    exiger(len(avant) == 9 and avant.keys() == apres.keys() and
           {k for k in avant if avant[k] != apres[k]} == {"components/novakernel.lock.json"}, "verrous")
    # Les six sources NovaOS et la source fournisseur sont celles éprouvées
    # ensemble dans la dernière présérie et réassemblées depuis Git.
    for nom in ("raccords.sha256", "noyau.sha256"):
        lignes = lire(nom).splitlines()
        exiger(len(lignes) == (6 if nom.startswith("raccords") else 1), nom)
        for ligne in lignes:
            exiger(ligne in lire("pre3.log").splitlines()[:7], ligne)
    premier = lire("pre1.log")
    exiger('left: Some("titre BAR0 ambigu")' in premier and
           'right: Some("translation PCI incertaine")' in premier and
           "40 passed; 1 failed;" in premier, "première divergence du témoin")
    for nom, n in (("froid", 20), ("reservation", 62), ("continuite", 1), ("cooperation", 70),
                   ("emprunt", 42), ("pre2", 42), ("pre3", 42)):
        journal = lire(nom + ".log")
        exiger(journal.count("test result:") == 2 and
               journal.count(f"test result: ok. {n} passed; 0 failed;") == 2, nom)
    courant = lire("emprunt.log")
    for nom in ("pre2.log", "pre3.log", "emprunt.log"):
        verifier_parcours(lire(nom))
    contredire(courant)
    for cle in ("titres", "affectation", "mutations", "contredire"):
        ancien[cle](courant)
    print("Par ISA, 32 parcours, 83 emprunts, 2 retours complets, 15 refus en entrée et 15 au retour")
    print("Cinq filiations dont une complète sans stockage actuel. Index PI et position vérifiés séparément.")
    for cle in ("relais", "voisin"):
        print(ancien["ancien"]["historique"][cle](lire("froid.log")))

    produits = {p: s for s, p in (l.split("  ") for l in lire("produits").splitlines())}
    exiger(len(produits) == 12 and all(re.fullmatch("[a-f0-9]{64}", s)
                                      for s in produits.values()), "produits")
    for cpu in ("aarch64", "x86_64"):
        for mode, nombre in (("continuite", 2), ("froid", 7), ("emprunt", 11)):
            journal = lire(mode + ".log")
            exiger(len(re.findall("^" + cpu + r" \w+ E\d{4}$", journal, re.M)) == nombre, cpu)
            exiger(journal.splitlines().count(cpu + " " + produits[f"OS-build/{mode}/{cpu}"]) == 1, cpu)
        cinq = lire(f"5u-{cpu}.log")
        exiger("test result: ok. 25 passed; 0 failed;" in cinq, "5U " + cpu)
        for test in ("exclusions_avant_et_apres_traduction", "refus_si_sata_change",
                     "racine_partagee_lie_aussi_irq", "dormante_sans_cession"):
            exiger(test in cinq, test)
        exiger(courant.count(cpu + " projection_perimee E0505") == 1, "emprunt périmé " + cpu)
        amont = lire(f"amont-{cpu}.log")
        exiger("test result: ok. 24 passed; 0 failed;" in amont and
               "arbre_imbrique_et_dernier_octet ... ok" in amont, "tests amont " + cpu)
    exiger(lire("cooperation.log").count("voisin_depuis_remise_jusqu_au_rendu ... ok") == 2,
           "voie de référence")
    for test in ("avant_controleur", "fermeture_et_quarantaine", "retrait_sans_confusion_de_bail"):
        exiger(courant.count("::titulaire_" + test + " ... ok") == 2, test)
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
        exiger(sha256(bilan.encode()).hexdigest() == "b92370e4a5d1453c3bc09e47144d84bc9c46ad41c72d2ba4a41701d3d7686fe1", "relecture antérieure " + isa)
    print("Bilan antérieur revérifié. Aucune nouvelle VM.")
    cible = ("R05 projection segment=0 nvme=22528 pont=232 index_pi=0 offset=16 mots=6 octets=16384 "
             "local=accord visite_absente=8 rejeu_global=incomplet periode=absente stockage=absent reference=refus")
    attendu = [
        "R05 source=5725 sha256=52a257efaa4d2d2f01caa119df223ada261858c8585bbb3dbe38238eee3b0d7f "
        "fonctions=21 projection_sha256=07f848fdeb24b4c92b8428ca85fb03957df30ebc64917c2ec7e49502d0594342",
        "R05 bilan_archive fonctions=21 unites=4 retraits=8857 incertain=False",
        "R05 copies_refusees=14 textes_refuses=6",
        "aarch64 " + cible, "x86_64 " + cible,
    ]
    for nom in ("pre2-r05.log", "pre3-r05.log", "r05.log"):
        exiger(lire(nom).splitlines() == attendu, nom)
    print("R05 5725 seul, géométrie locale de 16 Kio concordante. Visite de 00:01.0 non attestée.")
    print("14 copies et 6 contradictions de trace rejetées. Aucune référence actuelle de stockage.")


if __name__ == "__main__":
    relire(Path(sys.argv[1]))
