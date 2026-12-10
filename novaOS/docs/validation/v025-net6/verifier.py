# SPDX-License-Identifier: MIT
"""Relire les pièces privées du 10 décembre sans démarrage ni accès firmware."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ici = Path(__file__).resolve().parent
tests = ici.parents[2] / "tests/vtd_natif"


def exiger(ok, objet):
    if not ok:
        raise ValueError(str(objet))


def lire(p):
    return json.loads(p.read_bytes())


def egal(p, donnees):
    exiger(p.read_bytes() == donnees, p)


def relire(*args):
    return subprocess.check_output([sys.executable, "-B", *args])


def verifier(a):
    f, i, g = (a / n for n in ("f", "i", "g"))
    recette = ici / "campagne.py"
    egal(ici / "resultats.json", relire(recette, "relire", f))
    egal(ici / "trace.json", relire(ici / "controle.py", f, i))
    egal(ici / "temoins.json", relire(recette, "relire-temoins", g))
    c = f / "complet/preuves"
    r = relire(tests / "test_relire_bail.py", c)
    egal(f / "negatifs5", r)
    exiger(r.decode().strip().endswith("30 altérations refusées"), "lot 5")
    for racine in (f, i):
        p = racine / "tardif/preuves"
        r = relire(tests / "test_relire_tardif.py", p, c)
        exiger(len(r.splitlines()) == 42, p)
        if racine == f:
            egal(f / "negatifs6", r)
    for p, n in ((c, 12), (f / "matrice/preuves", 10), (f / "tardif/preuves", 3),
                 (i / "tardif/preuves", 3), (g / "q35", 1)):
        j = lire(p / "retrait.json")
        exiger(j["copie_supprimee"] and j["verrou_libere"] and len(j["controles"]) == n, p)
    for mode in ("nvme", "ahci"):
        j = lire(g / f"suite_{mode}-campagne/controle.json")
        exiger(j["original"] == j["original_final"] and j["retrait_sous_verrou"]
               and j["verrou"]["liberation"] and len(j["passages"]) == 8, mode)
    arm = lire(g / "arm/controle.json")
    exiger(arm["retrait"] and arm["avant"] == arm["apres"] and arm["verrou"]["liberation"], "ArmVirt")
    exiger(arm["recu"] == hashlib.sha256((g / "tech.json").read_bytes()).hexdigest(), "reçu")
    for nom, nombres in (("chaine", [2]), ("communs", [9]), ("abi", [9, 5])):
        s = (g / nom).read_text()
        exiger(s.strip().endswith("OK") and s.splitlines().count("OK") == len(nombres)
               and all(f"Ran {n} tests in " in s for n in nombres), nom)
    exiger("257 fonctions, 17 domaines, 48 sélecteurs, 12 paire(s)" in s, "registre")
    trajets = lire(g / "trajets.json")
    for famille, n in (("ALX", 30), ("TGP", 40)):
        j = trajets[famille]
        exiger(j["admission"] is False and len(j["trajets"]) == n
               and all(v["verdict"] == "refus_alias_non_etablis" for v in j["trajets"]), famille)
    for isa in ("aarch64", "x86_64"):
        for nom, n in (("driver_resources", 11), ("tables", 1), ("net2", 2),
                       ("auto_tests", 16), ("config_tests", 9), ("tcp_tests", 15),
                       ("udp_tests", 10), ("socle", 7), ("remise", 5), ("unite", 51)):
            exiger(f"test result: ok. {n} passed; 0 failed" in (g / f"{nom}-{isa}").read_text(),
                   (nom, isa))
    for n in (48, 8):
        exiger((g / "host.log").read_text().count(f"test result: ok. {n} passed; 0 failed") == 2, n)
    print("Mesures F/I/G, contre-épreuves, témoins, retraits et contrôles conformes.")


if __name__ == "__main__":
    verifier(Path(sys.argv[1]).resolve())
