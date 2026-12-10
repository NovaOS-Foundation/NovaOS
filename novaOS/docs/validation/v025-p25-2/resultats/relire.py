# SPDX-License-Identifier: MIT
"""Contrôle du texte photographié. Une somme valide ne lève jamais STOP."""
from pathlib import Path
import hashlib
import sys
import uuid

ici = Path(__file__).resolve().parent
sys.path.insert(0, str(ici.parent))
from transcription import verifier, exiger

M = "D112A45A863CD7FEBC7194E10C16250143704EEA461F74CAF367468C7F785993"
D = "AB4291C852B4156C999B16A0BE52F2C02911D983771074A24248ABF8A00D158F"


def controle(texte, attendu):
    if attendu == M:
        lignes, h = verifier(texte)
        exiger(h == M and len(lignes) == 133, "MSI")
    else:
        exiger(attendu == D, "Campagne")
        try:
            verifier(texte)
        except ValueError:
            pass
        else:
            raise ValueError("STOP accepté")
        pages = iter(texte.splitlines())
        lignes = []
        for i in range(1, 11):
            exiger(next(pages, "") == f"P25-2  PAGE {i}/10  ID {D[:12]}  A8 FERME  PHOTO / 18 S STOP TRONQUE", "Titre")
            lignes.extend(next(pages, "") for _ in range(16))
            if i == 10:
                exiger(next(pages, "") == "SHA256 "+D and
                       next(pages, "") == "FIN P25-2 / EXTINCTION DEMANDEE APRES CET ECRAN", "Fin")
            exiger(next(pages, "") == f"PHOTO {i}/10 PRETE", "Page")
        exiger(next(pages, None) is None and lignes[-1] == "STOP TRONQUE / INEXPLOITABLE", "Troncature")
        exiger(hashlib.sha256("\n".join(lignes).encode("ascii")).hexdigest().upper() == D, "Somme")
    # Les chemins FV de ces seuls écrans sont reconstructibles. Vérifier
    # aussi les octets EFI des noeuds, indépendamment de la somme des pages.
    chemin = b""
    n = 0
    for s in lignes:
        if s.startswith(("FICHIER FV ", "VOLUME FV ")):
            chemin += bytes((4, 6 if s.startswith("FICHIER") else 7, 20, 0))
            chemin += uuid.UUID(s.split()[-1]).bytes_le
        elif s.startswith("PATH SHA256 "):
            exiger(hashlib.sha256(chemin + bytes.fromhex("7fff0400")).hexdigest().upper() == s.split()[-1], "Chemin FV")
            chemin = b""
            n += 1
    exiger(not chemin and n == (14 if attendu == M else 6), "Nombre de chemins")
    return len(lignes)


if __name__ == "__main__":
    for nom, h in (("M", M), ("D", D)):
        texte = (ici/(nom+".txt")).read_text("ascii")
        print(nom, controle(texte, h), h, "réserves" if nom == "M" else "STOP partiel")
        for faux in (texte.replace(" N1", " N2", 1), texte.split("\n", 1)[1], texte+texte,
                     texte.replace("PHOTO 2/", "PHOTO 3/"), texte.replace(h, "0"*64)):
            try:
                controle(faux, h)
            except ValueError:
                continue
            raise ValueError("Altération acceptée")
