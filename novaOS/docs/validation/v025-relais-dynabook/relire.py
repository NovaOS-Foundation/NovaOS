# SPDX-License-Identifier: MIT
"""Relire les seules preuves locales de réception. Aucun appel de firmware."""
import json
from pathlib import Path
import re
import sys


def exiger(condition, message):
    if not condition:
        raise ValueError(message)


def relais(journal):
    # Oracle extérieur. La production ne voit ni ces cas ni leurs résultats.
    attendus = {}
    for borne, groupes in enumerate((
        {
            "source de perimetre absente": "SansSource",
            "titulaires inconnus ou discordants": "SansTitulaire",
            "couverture de partage incomplete": "SansProprietaire Perimetre",
            "continuite NVMe inconnue ou discordante": "SansContinuite",
        }, {
            "recouvrement absent": "SansRecouvrement",
            "recouvrement absent ou discordant": "Lacune TrouDebut TrouFin MauvaisCouple",
            "perimetre froid discordant": "ClasseModifiee",
            "piece de continuite absente ou reutilisee": "Reemploi",
            "continuite froide rompue": "Rupture",
        }, {
            "registre protege discordant": "SubstitutionRegistre",
            "veto du domaine froid": "Dette",
            "Child ou SEND indisponible": "Sortie",
        }, {
            "continuite NVMe inconnue ou discordante": "NvmeRetour",
            "Child ou SEND indisponible": "SendRetour",
            "lien protege discordant": "LienRetour",
            "piece de continuite absente ou reutilisee": "ReemploiRetour",
        }, {None: "Conforme Dormante"},
    )):
        for motif, noms in groupes.items():
            issue = "Ok(())" if motif is None else f'Err("{motif}")'
            for nom in noms.split():
                attendus[nom] = (str([1] * borne + [0] * (4 - borne)), issue)
    exiger(len(attendus) == 22 and journal.count("relais cas=") == 44, "volume relais")
    blocs = re.split(r"^(aarch64|x86_64) [a-f0-9]{64}$", journal, flags=re.M)
    exiger(blocs[1::2] == ["aarch64", "x86_64"], "ordre des produits")
    for cpu, bloc in zip(blocs[1::2], blocs[2::2]):
        lignes = re.findall(r"relais cas=(\w+) bornes=(\[.*?\]) issue=(.+)$", bloc, re.M)
        exiger(len(lignes) == 22 and {n: (b, i) for n, b, i in lignes} == attendus, cpu)
        exiger(bloc.count("::relais_jusqu_au_retour_sans_effet ... ") == 1, "chemin")
    return "22 cas par ISA, 17 préparations, 9 confrontations, 6 décisions, 2 retours"


def relire(rep):
    def lire(nom):
        return (rep / nom).read_text(encoding="utf-8")

    ancien = json.loads(lire("base-recu.json"))
    candidat = json.loads(lire("recu.json"))
    for recu, os, noyau in (
        (ancien, "693c8e089a930a59eb09f3f2426a7953c90e2cbe", "90435b0556ae388681c90ea957f8511f334472bc"),
        (candidat, "757746937980616e709e1c93f32b44f936f42a47", "4589d816df5a367c1bf0b11b37342c5058dc6261"),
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
    for nom, n in (("froid", 17), ("reservation", 62), ("continuite", 1), ("cooperation", 70),
                   ("dmar", 1), ("perimetre", 1)):
        journal = lire(nom + ".log")
        exiger(journal.count("test result:") == 2 and
               journal.count(f"test result: ok. {n} passed; 0 failed;") == 2, nom)
    exiger("E0659" in lire("pre1.log") and "E0506" in lire("agent/p1.log"),
           "diagnostics initiaux absents")
    exiger(lire("pre2.log").count("relais cas=") == 34, "première jonction")
    for isa in ("arm64", "x86_64"):
        cinq = lire("5u-" + isa + ".log")
        for nom in ("dormante_sans_cession", "perimetre_commun", "journal_efi_reprises",
                    "heritage_independant_de_tes", "racine_partagee_lie_aussi_irq"):
            exiger(nom in cinq, nom)
        exiger("test result: ok." in cinq and "0 failed" in cinq, "5U")
    froid = lire("froid.log")
    print(relais(froid))
    relais(lire("pre3.log"))
    for original, mutation in (
        ("cas=Conforme ", "cas=Dormante "),
        ("cas=Dette bornes=[1, 1, 0, 0]", "cas=Dette bornes=[1, 1, 1, 0]"),
        ("lien protege discordant", "image concordante"),
        ("cas=TrouDebut ", "cas=TrouFin "),
    ):
        exiger(froid.count(original) == 2, "cible de mutation absente")
        try:
            relais(froid.replace(original, mutation, 1))
        except ValueError:
            continue
        raise ValueError("mutation acceptée " + original)
    produits = {p: h for h, p in (ligne.split("  ") for ligne in lire("produits").splitlines())}
    for cpu in ("aarch64", "x86_64"):
        exiger(len(re.findall("^" + cpu + r" \w+ E\d{4}$", froid, re.M)) == 7, cpu)
        exiger(froid.count(cpu + " " + produits["OS-build/froid/" + cpu]) == 1, cpu)
    for cas in ("admission_avant_gel_du_perimetre_partage", "pas_de_raccourci_vers_le_gel",
                "ensembles_froids_sans_anticiper_le_domaine_reseau",
                "commandes_et_repos_avant_le_relais"):
        exiger(froid.count("::" + cas + " ... ok") == 2, cas)
    exiger("Finished" in lire("types-verif.log") and "SIGABRT" not in lire("types-verif.log")
           and len(set(lire("exclusions.log").splitlines())) == 13, "typage du profil")
    exiger("48 sélecteurs" in lire("abi") and lire("abi").count("\nOK\n") == 2, "registre")
    constat = ('TGP archives DRHD=4 fonctions=21 unite=fed91000 partage=18 BME=10 IRQ=2 '
               'RMRR=0 source=false alias=false couverture=None NVMe=None epoque=None '
               'refus=Some("source de perimetre absente")')
    exiger(lire("perimetre.log").splitlines().count(constat) == 2, "diagnostic des acquisitions")
    exiger(lire("perimetre.log").count('TGP avant_installation=Err("source de perimetre absente") '
                                       'titulaires=0 ponts_unite=2 origine_commune=inconnue') == 2,
           "précontrôle archives")
    print(constat)
    donnees = lire("plateformes-arm64.log")
    exiger(donnees == lire("plateformes-x86_64.log"), "écart entre ISA")
    rapports = json.loads(donnees)
    trajets = json.loads(lire("trajets.log"))
    exiger(rapports["rapports_binaires_relus"] is True, "rapports absents")
    for isa in ("arm64", "x86_64"):
        suite = lire("plateformes-test-" + isa + ".log")
        exiger("Ran 9 tests" in suite and suite.endswith("OK\n"), isa)
    for famille, n in (("TGP", 40), ("ALX", 30)):
        p = rapports["plateformes"][famille]
        t = trajets[famille]
        exiger(p["admission"] is False and t["admission"] is False
               and p["refus_alias"] == n == len(t["trajets"])
               and all(x["verdict"] == "refus_alias_non_etablis" for x in t["trajets"]), famille)
        exiger(p["veto_gm107"] is (famille == "ALX") and
               ("GM107" in t["exclusions"]) == (famille == "ALX"), "GM107")
        print(famille, n, "refus sur alias, admission fermée")


if __name__ == "__main__":
    relire(Path(sys.argv[1]))
