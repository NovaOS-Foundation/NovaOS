# SPDX-License-Identifier: MIT
"""Relire les seules preuves locales de réception. Aucun appel de firmware."""
import json
from pathlib import Path
import re
import sys


def exiger(condition, message):
    if not condition:
        raise ValueError(message)


def relire(rep):
    def lire(nom):
        return (rep / nom).read_text(encoding="utf-8")

    ancien = json.loads(lire("base-recu.json"))
    candidat = json.loads(lire("recu.json"))
    for recu, os, noyau in (
        (ancien, "fab3f42da583c0a664b2cf02cfd54fe81a64f55d", "4dec9206961e1ce57b4f006e70539a66006f75be"),
        (candidat, "1a999eeb3f3a59524fd7f4518cfa9d3e3883e70a", "90435b0556ae388681c90ea957f8511f334472bc"),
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
    for nom, n in (("froid", 14), ("continuite", 1), ("cooperation", 70),
                   ("dmar", 1), ("perimetre", 1)):
        journal = lire(nom + ".log")
        exiger(journal.count("test result:") == 2 and
               journal.count(f"test result: ok. {n} passed; 0 failed;") == 2, nom)
    exiger("E0659" in lire("pre1.log") and "left: (None, None)" in lire("pre2.log")
           and "barres du partage incompatibles" in lire("agent/direct1.log"),
           "premiers écarts")
    exiger(lire("agent/direct2.log").count("test result: ok. 1 passed") == 1, "correction")
    froid = lire("froid.log")
    produits = {p: h for h, p in (ligne.split("  ") for ligne in lire("produits").splitlines())}
    for cpu in ("aarch64", "x86_64"):
        exiger(len(re.findall("^" + cpu + r" \w+ E\d{4}$", froid, re.M)) == 7, cpu)
        exiger(froid.count(cpu + " " + produits["OS-build/froid/" + cpu]) == 1, cpu)
    for cas in ("admission_avant_gel_du_perimetre_partage", "pas_de_raccourci_vers_le_gel"):
        exiger(froid.count("::" + cas + " ... ok") == 2, cas)
    exiger("Finished" in lire("types-verif.log") and "SIGABRT" not in lire("types-verif.log")
           and len(set(lire("exclusions.log").splitlines())) == 13, "typage du profil")
    exiger("48 sélecteurs" in lire("abi") and lire("abi").count("\nOK\n") == 2, "registre")
    constat = ('TGP archives DRHD=4 fonctions=21 unite=fed91000 partage=18 BME=10 IRQ=2 '
               'RMRR=0 source=false alias=false couverture=None NVMe=None epoque=None '
               'refus=Some("source de perimetre absente")')
    exiger(lire("perimetre.log").splitlines().count(constat) == 2, "diagnostic des acquisitions")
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
