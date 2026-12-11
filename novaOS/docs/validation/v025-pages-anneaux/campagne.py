# SPDX-License-Identifier: MIT
"""Rejouer les recettes historiques figées, en spécialisant seulement les entrées revues."""
from pathlib import Path
import hashlib
import os
import subprocess
import sys

ICI = Path(__file__).resolve().parent
SOURCE = ICI.parent/"v025-anneaux-invites"
REV = "1f4961b3ebfb762e209aab41d3193f0fd9019887"
KERNEL = "fe9c48d1a1f8d05d3f32aa0ac161600309d32844"
DRIVERS = "a06e57caa4de18776c406208b76339e7399a2721"
NET = "2ec802c3eac30bafda509eaa32a383b2714567de"


def somme(b):
    return hashlib.sha256(b).hexdigest()


def sources():
    m = (SOURCE/"SHA256SUMS").read_bytes()
    if somme(m)!="68700daeaf1bcb8c3dc120f8b1f18b790d953f1c0fed3b9e43b87692a4763f14":
        raise ValueError("manifeste historique")
    textes = {}
    for ligne in m.decode().splitlines():
        h, nom = ligne.split("  ",1)
        p = SOURCE/nom
        b = p.read_bytes()
        if p.is_symlink() or nom in textes or somme(b)!=h:
            raise ValueError(nom)
        textes[nom] = b
    return textes


def changer(s,a,b):
    if s.count(a)!=1:
        raise ValueError(a)
    return s.replace(a,b)


def commande(nom, args):
    if (nom,*args) not in {
        ("preparer",), ("hotes",), ("temoins",), ("rejouer","stockage"), ("rejouer","carte"),
        ("invite","net3","campagne"), ("invite","net4","campagne"), ("invite","net4","campagne4g")
    }:
        raise ValueError("profil")
    avant = sources()
    local = (ICI/"campagne.py").read_bytes()
    env = changer(avant["env.zsh"].decode(),"cac662c34a73ac439cf387af4ed9ce9aa67074cd",REV)
    texte = changer(avant[nom+".zsh"].decode(),"source novaOS/docs/validation/v025-anneaux-invites/env.zsh",env)
    if nom=="invite":
        texte = changer(texte,"$S/$I/relire.py","$S/$V/lire_pages.py")
    if nom=="rejouer":
        texte = texte.replace("$I/temoins.py","novaOS/docs/validation/v025-pages-anneaux/temoins.py")
    if not os.environ["LOT"] or os.environ["LOT"] in (".",".."):
        raise ValueError("nom de campagne")
    try:
        subprocess.run(["zsh","-c",texte,nom,*args],check=True)
    finally:
        if sources()!=avant or (ICI/"campagne.py").read_bytes()!=local:
            raise ValueError("entrée modifiée")


if __name__=="__main__":
    commande(sys.argv[1], sys.argv[2:])
