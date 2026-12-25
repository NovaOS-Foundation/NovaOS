# SPDX-License-Identifier: MIT
"""Relire les essais Darwin des titres NVMe sans ouvrir le moindre périphérique."""
from hashlib import sha256
import json
from pathlib import Path
import re
from runpy import run_path
import sys

ICI = Path(__file__).resolve().parent
ancien = run_path(str(ICI.parent / "v025-emprunt-nvme/relire.py"))
exiger = ancien["exiger"]
OS = "167197f5939bb5747178172b6b13dc9d818074f4"
NOYAU = "928ee657524def2ff503b43b5205fc005991c4f9"
SONDE = "93a9a5339fb91ba48bb3884deea31de469970b0f4c2078696eebb3e25a62d25f"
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
        exiger(bloc.count("::titres_nvme_q35_avant_route ... titres NVMe cas=") == 1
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


def relire(rep):
    def lire(nom):
        return (rep / nom).read_text(encoding="utf-8")

    def composants(nom, os, noyau):
        recu = json.loads(lire(nom))
        exiger(len(recu) == 10 and recu["novaOS"] == os
               and recu["novaKernel"]["commit"] == noyau, nom)
        return {k: v["commit"] for k, v in recu.items() if k != "novaOS"}

    base = composants("base-recu.json", "6b938cf6a6ec2e390bcf92b182fd14b79304c66f", "9abc9382443319f1e8ba5dac765bf50184740447")
    exiger(composants("recu.json", OS, NOYAU) == dict(base, novaKernel=NOYAU), "composition")
    avant, apres = ({p: s for s, p in (l.split("  ") for l in lire(n).splitlines())}
                    for n in ("verrous", "verrous-final"))
    exiger(len(avant) == 9 and avant.keys() == apres.keys() and
           {k for k in avant if avant[k] != apres[k]} == {"components/novakernel.lock.json"}, "verrous")
    probe = "  novaOS/tests/vtd_natif/avant_titres.rs"
    exiger(sha256((ICI.parents[2] / "tests/vtd_natif/avant_titres.rs").read_bytes()).hexdigest() == SONDE
           and all(SONDE + probe in lire(n).splitlines() for n in ("avant.log", "pre1.log", "raccords.sha256")),
           "identité de la sonde")
    exiger("titres avec route references=[true, true, true, true, true, true]" in lire("avant.log")
           and "test result: FAILED. 32 passed; 1 failed;" in lire("avant.log"), "contre-exemple absent")
    for nom, n in (("froid", 20), ("reservation", 62), ("continuite", 1), ("cooperation", 70),
                   ("emprunt", 36), ("pre1", 36)):
        journal = lire(nom + ".log")
        exiger(journal.count("test result:") == 2 and
               journal.count(f"test result: ok. {n} passed; 0 failed;") == 2, nom)
    titres(lire("pre1.log"))
    courant = lire("emprunt.log")
    titres(courant)
    print("Par ISA, 1 absence et 10 listes invalides avant la route, 3 refus sur la route")
    print("136 partitions complètes, 136 sans route, 136 omissions de dernière page")
    for cle in ("relais", "voisin"):
        print(ancien["historique"][cle](lire("froid.log")))
    contredire(courant)

    produits = {p: s for s, p in (l.split("  ") for l in lire("produits").splitlines())}
    exiger(len(produits) == 12 and all(re.fullmatch("[a-f0-9]{64}", s)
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
        exiger(sha256(bilan.encode()).hexdigest() == "917376e691d36b23d4992976e236ed2140055a11078369d01b243342626db9fc", "relecture antérieure " + isa)
    print("Q35 antérieur, quatre journaux relus. Aucune nouvelle VM.")


if __name__ == "__main__":
    relire(Path(sys.argv[1]))
