# SPDX-License-Identifier: MIT
"""Relire une transcription ASCII privée sur stdin, sans journal ni accès matériel."""
import hashlib
import re
import sys


def exiger(valide, motif):
    if not valide:
        raise ValueError(motif)


def verifier(texte):
    pages = [s.rstrip(" ") for s in texte.replace("\r\n", "\n").split("\n") if s.strip(" ")]
    exiger(all(s.isascii() and s.isprintable() and len(s) <= 78 for s in pages), "ASCII ou largeur")
    lignes = []
    i = 0
    while True:
        i += 1
        exiger(pages, "Page absente")
        m = re.fullmatch(r"P25-2  PAGE ([1-9][0-9]?)/([1-9][0-9]?)  ID ([A-F0-9]{12})  A8 FERME  PHOTO / 18 S", pages.pop(0))
        exiger(m and int(m[1]) == i, "Titre, ordre ou troncature")
        if i == 1:
            total, ident = int(m[2]), m[3]
        exiger(i <= total <= 10 and (int(m[2]), m[3]) == (total, ident), "Mélange de pages")
        fin = f"PHOTO {i}/{total} PRETE"
        exiger(fin in pages, "Photo incomplète")
        k = pages.index(fin)
        corps, pages = pages[:k], pages[k+1:]
        if i == total:
            exiger(len(corps) >= 3 and corps.pop() == "FIN P25-2 / EXTINCTION DEMANDEE APRES CET ECRAN", "Fin absente")
            somme = corps.pop()
        exiger(1 <= len(corps) <= 16 and (i == total or len(corps) == 16), "Lignes manquantes")
        lignes.extend(corps)
        if i == total:
            break
    h = hashlib.sha256("\n".join(lignes).encode("ascii")).hexdigest().upper()
    exiger(not pages and somme == "SHA256 "+h and ident == h[:12], "Somme ou fin incohérente")
    exiger(not any(s.startswith("STOP") for s in lignes), "Refus affiché")
    exiger(lignes[0].startswith("PROFIL PCI ") and
           lignes[-2:] == ["ORIGINE BINAIRE NON AUTHENTIFIEE / AUCUN DROIT",
                           "DEUX LECTURES CONCORDANTES / FIRMWARE A CONFIRMER"], "Relevé incomplet")
    return lignes, h


if __name__ == "__main__":
    try:
        texte = sys.stdin.buffer.read(20001)
        exiger(len(texte) <= 20000, "Taille excessive")
        lignes, h = verifier(texte.decode("ascii"))
        print("Transcription cohérente uniquement", h, lignes[0])
        print(*[s for s in lignes if s.startswith("RESERVE ")], sep="\n")
        print("Revue obligatoire. Aucune admission.")
    except ValueError as e:
        sys.exit("STOP "+str(e))
