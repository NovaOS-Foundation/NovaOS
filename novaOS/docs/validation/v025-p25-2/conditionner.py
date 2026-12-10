# SPDX-License-Identifier: MIT
"""Conditionner uniquement le fichier image de laboratoire dans un dossier neuf."""
import gzip
import hashlib
import json
from pathlib import Path
import sys


def conditionner(src, dst):
    brut = src / "commun.raw"
    if any(dst.iterdir()) or not brut.is_file() or brut.is_symlink():
        raise ValueError("Sortie non vide ou image indirecte")
    resultat = json.loads((src / "images.json").read_text())["commun"]
    archive = dst / "P25-2.img.gz"
    with brut.open("rb") as lecture, archive.open("xb") as fichier:
        with gzip.GzipFile(filename="", mode="wb", fileobj=fichier,
                           compresslevel=6, mtime=0) as flux:
            while bloc := lecture.read(4 << 20):
                flux.write(bloc)
    somme = hashlib.sha256()
    taille = 0
    with gzip.open(archive) as flux:
        while bloc := flux.read(4 << 20):
            somme.update(bloc)
            taille += len(bloc)
    if (somme.hexdigest(), taille) != (resultat["image"], resultat["octets"]):
        raise ValueError("Décompression non conforme")
    with archive.open("rb") as fichier:
        resultat.update(gzip=hashlib.file_digest(fichier, "sha256").hexdigest(),
                        compressed=archive.stat().st_size)
    (dst / "identite.json").write_text(json.dumps(resultat, indent=2)+"\n")
    (dst / "SHA256SUMS").write_text(resultat["gzip"]+"  P25-2.img.gz\n"
                                   + resultat["image"]+"  P25-2.img\n")


if __name__ == "__main__":
    conditionner(*map(Path, sys.argv[1:]))
