# SPDX-License-Identifier: MIT
"""Relire la qualification et altérer uniquement des copies en mémoire."""
from collections import Counter
import json
from pathlib import Path
import re
import sys

from controle import (CAPTURE, FRONTIERES, NATIF, PASSE, SOLDE, dependances, exiger,
                      verifier, verifier_elf, verifier_mir)


def refus(fonction, donnees, motif):
    try:
        fonction(donnees)
    except ValueError as refus_obtenu:
        exiger(str(refus_obtenu) == motif, "Refus inattendu " + str(refus_obtenu))
        print("Rejet attendu", motif)
        return
    raise ValueError("Écart non détecté " + motif)


def mutations(a, preuve):
    lignes = preuve["lignes"]
    for champ, motif in (("Gel<'_>>::None", "Gel absent"),
                         ("Adresse>::None", "Titulaire d’alias inconnu"),
                         ("Emprunt<'_>>::None", "Emprunt absent"),
                         ("Vec::<natif::Unite>::new()", "Registre initial"),
                         ("delegation exclusive absente", "Veto avant lecture")):
        copie = [[f, l.replace(champ, "substitution")] for f, l in lignes]
        refus(verifier_mir, copie, motif)
    for nom in FRONTIERES:
        refus(verifier_mir, lignes + [["fn main_thread", "_9 = " + nom + "()"]],
              "Appel direct " + nom)
    refus(verifier_mir, lignes + [["fn autre", "_8 = natif::Unite { ... }"]], "Construction d’unité")
    for e in preuve["elf"].values():
        refus(verifier_elf, dict(e, references=[SOLDE, CAPTURE]), "Référence annotée de UNITES")
        refus(verifier_elf, dict(e, symboles=e["symboles"] + [NATIF + "::installer"]), "Symboles")
        appels = [l for l in e["appels"] if l != [CAPTURE, PASSE]]
        refus(verifier_elf, dict(e, appels=appels), "Appel manquant " + PASSE)
    for source in ("hardware/nvme_domain.rs", "hardware/physical_dma/banc_q35.rs",
                   "tests/vtd_natif/invite_oem.rs"):
        dep = (a / "live.d").read_text().replace(": ", ": /copie/" + source + " ", 1)
        refus(dependances, dep, "Inclusion " + source)


def campagne(a):
    for nom, n, ignores in (("emprunt", 61, 2), ("cooperation", 70, 2)):
        log = (a / (nom + ".log")).read_text()
        exiger(log.count("test result:") == 2 and
               log.count(f"test result: ok. {n} passed; 0 failed; {ignores} ignored;") == 2, nom)
        tests = re.findall(r"^test (\S+) \.\.\. (?!ignored)", log, re.M)
        exiger(len(tests) == 2 * n and Counter(tests[:n]) == Counter(tests[n:]), "Parité " + nom)
        if nom == "emprunt":
            for cas in ("titulaire_affectation_et_priorite", "titulaire_passe_revoquee_ou_etrangere",
                        "titulaire_consommation_obligatoire_et_controle_du_retour"):
                exiger(log.count("::" + cas + " ... ok") == 2, cas)
            sondes = [re.findall("^" + cpu + r" (\S+ E\d{4})$", log, re.M)
                      for cpu in ("aarch64", "x86_64")]
            exiger(sondes[0] == sondes[1] and len(sondes[0]) == 16
                   and "affectation_echappee E0521" in sondes[0], "Emprunts")
    groupes = []
    for cpu in ("aarch64", "x86_64"):
        log = (a / ("5u-" + cpu + ".log")).read_text()
        exiger("14 passed; 0 failed; 0 ignored;" in log, "Contrôles 5U")
        groupes.append(re.findall(r"^test (tests::\S+) \.\.\. ok$", log, re.M))
    exiger(len(groupes[0]) == 14 and groupes[0] == groupes[1] and
           "tests::couverture_declaree_sans_autorite_sur_les_alias" in groupes[0]
           and "tests::groupes::hpet_borne_au_groupe_alias_et_controles_acs_du_chemin" in groupes[0],
           "Groupes et couverture")
    dossiers = json.loads((a / "trajets.log").read_text())
    for nom, n in (("TGP", 40), ("ALX", 30)):
        d = dossiers[nom]
        exiger(d["admission"] is False and len(d["trajets"]) == n
               and all(t["verdict"] == "refus_alias_non_etablis" for t in d["trajets"])
               and ("GM107" in d["exclusions"]) == (nom == "ALX"), nom)
    abi = (a / "abi").read_text()
    exiger("48 sélecteurs" in abi and abi.count("\nOK\n") == 2, "ABI")
    print("Par ISA, 145 réussites et 16 refus de compilation attendus. Dossiers 40 + 30. ABI 48.")


if __name__ == "__main__":
    archive = Path(sys.argv[1])
    donnees = json.loads((archive / "constat.json").read_text())
    verifier(archive, donnees)
    mutations(archive, donnees)
    campagne(archive)
