# SPDX-License-Identifier: MIT
"""Comparer les neuf fournisseurs en vérifiant chaque preuve liée à l'intégrateur."""
import json
import subprocess
import sys
from pathlib import Path


def verifier(repo, recu, revision):
    def objet(type_git, nom):
        return subprocess.check_output(
            ["git", "--no-replace-objects", "-C", repo, "cat-file", type_git, nom]).hex()

    r = dict(recu)
    if r.pop("novaOS") != revision or len(r) != 9:
        raise ValueError("Révision de l'assemblage")
    for nom in ("novaNet", "novaAuth", "novaKeyStore"):
        r[nom] = dict(r[nom])
        if r[nom].pop("novaOS") != revision:
            raise ValueError(nom)
    for nom in ("novaDrivers", "novaAuth", "novaKeyStore"):
        r[nom] = dict(r[nom])
        h = r[nom]["history"]
        if set(h) != {"commit", "trees"} or h["commit"] != objet("commit", revision):
            raise ValueError("Objet du commit " + nom)
        if "." not in h["trees"]:
            raise ValueError("Racine absente")
        for chemin, contenu in h["trees"].items():
            ref = revision + ":" + ("" if chemin == "." else chemin)
            if contenu != objet("tree", ref):
                raise ValueError("Arbre différent " + chemin)
        # Garder aussi la liste exacte des chemins dans la comparaison.
        r[nom]["history"] = sorted(h["trees"])
    return r


if __name__ == "__main__":
    repo, *fichiers = map(Path, sys.argv[1:])
    if len(fichiers) < 2:
        raise SystemExit("provenance.py DEPOT RECU1 RECU2 [RECU3]")
    resultats = []
    for p in fichiers:
        recu = json.loads(p.read_bytes())
        resultats.append(verifier(repo, recu, recu["novaOS"]))
        print(recu["novaOS"])
    if any(v != resultats[0] for v in resultats[1:]):
        raise ValueError("Écart de composition fournisseur")
