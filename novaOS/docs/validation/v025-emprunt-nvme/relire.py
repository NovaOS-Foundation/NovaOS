# SPDX-License-Identifier: MIT
"""Relire les seules preuves locales de réception. Aucun appel de firmware."""
import json
from pathlib import Path
import re
import sys
from runpy import run_path


def exiger(condition, message):
    if not condition:
        raise ValueError(message)


historique = run_path(str(Path(__file__).resolve().parents[1] / "v025-voisin-froid/relire.py"))


def emprunt(journal):
    # Valeurs du jeu PCI et de la table DMAR Q35 du banc hôte.
    indisponibles = (
        "Retire Vide Quarantaine Fermeture EnFile Proprietaire Epoque Memoire "
        "Longueur Partiel SansBail SansMemoire SansContexte MauvaisSid SansUnite "
        "PublicationAncienne MauvaiseAdresse"
    )
    attendus = dict.fromkeys(indisponibles.split(), "None")
    for cas, actif in (("Prepare", "false"), ("Actif", "true")):
        attendus[cas] = (
            "Some(FaitsEmprunt { bail: (83, 7), "
            f"pci: ({0xc0_0000_0000}, 16384), mapping: ({0xffff_c900_0014_4000}, 8192), "
            f"identite: (0, 48, {0x0010_1b36}, {0x010802}), unite: ({0xfed9_0000}, 48), "
            f"did: Some(1), route: None, actif: {actif}, titres: false }})"
        )
    suffixe = ' reference=false issue=Err("reference NVMe absente") preparations=0'
    exiger(len(attendus) == 19 and journal.count("emprunt NVMe cas=") == 38, "volume emprunt")
    blocs = re.split(r"^(aarch64|x86_64) [a-f0-9]{64}$", journal, flags=re.M)
    exiger(blocs[1::2] == ["aarch64", "x86_64"], "ISA")
    for cpu, bloc in zip(blocs[1::2], blocs[2::2]):
        lignes = re.findall(r"emprunt NVMe cas=(\w+) faits=(.+)$", bloc, re.M)
        exiger(len(lignes) == 19 and dict(lignes) == {c: f + suffixe for c, f in attendus.items()},
               "faits ou décision " + cpu)
        exiger(bloc.count("::emprunt_nvme_partiel_refuse_avant_preparation ... ") == 1, cpu)
        for sonde in ("domaine_emprunte", "bail_emprunte"):
            exiger(journal.splitlines().count(f"{cpu} {sonde} E0506") == 1, sonde)


def relire(rep):
    def lire(nom):
        return (rep / nom).read_text(encoding="utf-8")

    ancien = json.loads(lire("base-recu.json"))
    candidat = json.loads(lire("recu.json"))
    for recu, os, noyau in (
        (ancien, "88b85e481612dbfa1a51fcccc06cfe0019c0eae4", "d4efd1dc4a90b3fe6a98ae231a30e9e24cde44c3"),
        (candidat, "d7c4906696b72900cb7dca11f6df4078fb39fd57", "ef70e4e4ce7614cf43fd6e49e8433cf14bc1a556"),
    ):
        exiger(len(recu) == 10 and recu["novaOS"] == os
               and recu["novaKernel"]["commit"] == noyau, "filiation")
    # Certains reçus consignent aussi la révision changeante de l'intégrateur.
    exiger(ancien.keys() == candidat.keys() and
           {k for k in ancien if k != "novaOS" and ancien[k]["commit"] != candidat[k]["commit"]}
           == {"novaKernel"}, "fournisseur étranger")
    avant, apres = ({p: h for h, p in (l.split("  ") for l in lire(n).splitlines())}
                    for n in ("verrous", "verrous-final"))
    exiger(len(avant) == 9 and avant.keys() == apres.keys() and
           {k for k in avant if avant[k] != apres[k]} == {"components/novakernel.lock.json"},
           "verrous")
    for nom, n in (("froid", 20), ("reservation", 62), ("continuite", 1), ("cooperation", 70),
                   ("emprunt", 29), ("pre1", 23), ("pre2", 29), ("pre3", 29)):
        journal = lire(nom + ".log")
        exiger(journal.count("test result:") == 2 and
               journal.count(f"test result: ok. {n} passed; 0 failed;") == 2, nom)
    for nom in ("pre1", "pre2", "pre3", "emprunt", "froid"):
        journal = lire(nom + ".log")
        if nom != "froid":
            emprunt(journal)
        for controle in ("relais", "voisin"):
            resultat = historique[controle](journal)
            if nom == "emprunt":
                print(resultat)
    courant = lire("emprunt.log")
    for nom in ("drhd_q35_une_unite_portee_non_ambigue", "profil_nvme_q35_ferme_et_bar_64_du_firmware",
                "emprunt_conditions_independantes_sur_le_temoin_complet",
                "emprunt_limites_du_contexte_et_du_bail", "epuisement_des_epoques_sans_recyclage"):
        exiger(courant.count("::" + nom + " ... ok") == 2, nom)
    exiger(lire("cooperation.log").count("voisin_depuis_remise_jusqu_au_rendu ... ok") == 2,
           "voie historique absente")
    for original, mutation in (
        ("emprunt NVMe cas=Prepare ", "emprunt NVMe cas=Retire "),
        ("emprunt NVMe cas=Quarantaine ", ""),
        ("bail: (83, 7)", "bail: (83, 8)"),
        ("824633720832, 16384", "0, 16384"),
        ("18446683600571351040, 8192", "18446683600571351040, 16384"),
        ("did: Some(1)", "did: None"),
        ("route: None", "route: Some((0, 83, 0))"),
        ("titres: false", "titres: true"),
        ("reference=false issue=", "reference=true issue="),
        ('"reference NVMe absente") preparations=0', '"reference NVMe absente") preparations=1'),
        ("aarch64 bail_emprunte E0506", "aarch64 bail_emprunte E0308"),
    ):
        exiger(original in courant, "mutation absente")
        try:
            emprunt(courant.replace(original, mutation, 1))
        except ValueError:
            continue
        raise ValueError("mutation acceptée " + original)
    produits = {p: h for h, p in (ligne.split("  ") for ligne in lire("produits").splitlines())}
    exiger(len(produits) == 10, "produits")
    for mode, nombre in (("froid", 7), ("emprunt", 9)):
        journal = lire(mode + ".log")
        for cpu in ("aarch64", "x86_64"):
            exiger(len(re.findall("^" + cpu + r" \w+ E\d{4}$", journal, re.M)) == nombre, cpu)
            exiger(journal.splitlines().count(cpu + " " + produits[f"OS-build/{mode}/{cpu}"]) == 1, cpu)
    print("19 refus par ISA dont 2 emprunts partiels, aucune préparation, 11 mutations rejetées")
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
        print(famille, n, "refus sur alias, admission fermée")


if __name__ == "__main__":
    relire(Path(sys.argv[1]))
