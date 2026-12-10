# SPDX-License-Identifier: MIT
"""Figer le texte lu par zsh et vérifier le manifeste de la recette avant et après."""
import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile

ICI = Path(__file__).resolve().parent


def vérifier():
    lignes = (ICI/"SHA256SUMS").read_text().splitlines()
    attendus = {p.name for p in ICI.iterdir() if p.name != "SHA256SUMS"}
    fichiers = {}
    for ligne in lignes:
        somme, nom = ligne.split("  ",1)
        if nom not in attendus or nom in fichiers or (ICI/nom).is_symlink():
            raise ValueError(nom)
        brut = (ICI/nom).read_bytes()
        if hashlib.sha256(brut).hexdigest()!=somme:
            raise ValueError(nom)
        fichiers[nom] = brut
    if fichiers.keys()!=attendus:
        raise ValueError("manifeste incomplet")
    return fichiers


def exécuter(texte,nom,args):
    subprocess.run(["zsh","-c",texte.decode(),nom,*args],check=True)


def régression():
    # Uniquement une copie synthétique. Le fichier change pendant la première
    # commande. La suite doit toujours provenir des octets vérifiés en entrée.
    with tempfile.TemporaryDirectory() as d:
        p = Path(d)/"essai.zsh"
        fin = Path(d)/"fin"
        p.write_text('set -eu\ncase "$1" in\n essai) print "exit 93" >"$0";;\n *) exit 4;;\nesac\nprint termine >"$2"\n')
        exécuter(p.read_bytes(),str(p),["essai",str(fin)])
        if p.read_text()!="exit 93\n" or fin.read_text()!="termine\n":
            raise ValueError("fin de recette perdue")


if __name__=="__main__":
    avant = vérifier()
    nom,*args = sys.argv[1:]
    try:
        if nom=="test" and not args:
            régression()
        elif nom in ("preparer","hotes","invite","temoins","rejouer","comparer"):
            exécuter(avant[nom+".zsh"],str(ICI/(nom+".zsh")),args)
        else:
            raise ValueError(nom)
    finally:
        if vérifier()!=avant:
            raise ValueError("recette modifiée pendant la campagne")
