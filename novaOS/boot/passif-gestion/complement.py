# SPDX-License-Identifier: MIT
"""Relire les seules pages P25-2B. Le texte est une projection, sans droit."""
import hashlib
import re
import sys


def exiger(ok, motif):
    if not ok:
        raise ValueError(motif)


def verifier(texte, refus=None):
    lignes = iter(s.rstrip(" ") for s in texte.replace("\r\n", "\n").split("\n") if s.strip(" "))
    corps = []
    i = 0
    while True:
        i += 1
        m = re.fullmatch(r"P25-2B  PAGE ([1-9][0-9]?)/([1-9][0-9]?)  ID ([A-F0-9]{12})  A8 FERME  PHOTO / 18 S", next(lignes, ""))
        exiger(m and int(m[1]) == i, "Titre ou ordre")
        if i == 1:
            total, ident = int(m[2]), m[3]
        exiger(i <= total <= 11 and (int(m[2]), m[3]) == (total, ident), "Pages mélangées")
        page = []
        for s in lignes:
            if s == f"PHOTO {i}/{total} PRETE":
                break
            exiger(s.isascii() and s.isprintable() and len(s) <= 78 and len(page) < 21, "Cadre")
            page.append(s)
        else:
            raise ValueError("Photo incomplète")
        if i == total:
            exiger(len(page) >= 3 and page.pop() == "FIN P25-2B / EXTINCTION DEMANDEE APRES CET ECRAN", "Fin absente")
            somme = page.pop()
        exiger(1 <= len(page) <= 19 and (i == total or len(page) == 19), "Pagination")
        corps.extend(page)
        if i == total:
            break
    h = hashlib.sha256("\n".join(corps).encode("ascii")).hexdigest().upper()
    exiger(next(lignes, None) is None and somme == "SHA256 "+h and ident == h[:12], "Somme ou fin incohérente")
    if refus is not None:
        exiger(corps == ["STOP "+refus], "Refus du banc absent")
    else:
        exiger(not any(s.startswith("STOP") for s in corps)
               and corps[0] == "PROFIL PCI D TECRA TGP 00:1F.6 SS 3100/0001"
               and corps[1] == "SEG 0000 ID 15FC8086 CLASSE/REV 02000020 SS BRUT 00013100"
               and corps[-2:] == ["FIN EXTRAIT CIBLE / ORIGINE NON AUTHENTIFIEE / AUCUN DROIT",
                                   "DEUX LECTURES CONCORDANTES / FIRMWARE A CONFIRMER"], "Refus ou extrait incomplet")
    return corps, h


def laboratoire(serie, nom):
    texte = re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", serie)
    debut = "NOVAOS P25-2B / OBSERVATION / A8 FERME"
    exiger(texte.count(debut) == 1, "Bannière")
    cas = dict(commun="PROFIL PCI ABSENT", M="HORS CIBLE DYNABOOK", D=None,
               X="POSITION DOUBLE", Y="SOUS-SYSTEME HORS CIBLE")
    xs, _ = verifier(texte.split(debut)[1], cas[nom])
    if nom == "D":
        m = re.fullmatch(r"NIC (\d+) BOOT - HANDLES (\d+) LIGNES (\d+) ZONE 47", xs[2])
        exiger(m and int(m[2]) >= 578 and int(m[3]) >= 1282, "Volume")
        s = " ".join(xs)
        exiger("EXTERIEUR PILOTES S OU B 1 " in s and "/X08/1/1/1/0" in s
               and "A0171001-" in s and "/10/1/PCI" in s and "/08/1/PCI" in s, "Relations")
        images = re.findall(r"B(\d+)=D\1=I(\d+)\.[0-9A-F]{8}\.R1", s)
        exiger(len(set(i for _, i in images)) < len(set(images)), "Partage d'image")
    return xs


if __name__ == "__main__":
    try:
        data = sys.stdin.buffer.read(24001)
        exiger(len(data) <= 24000, "Taille")
        xs, h = verifier(data.decode("ascii"))
        print("Transcription cohérente", h, xs[2])
        print("Revue des inconnues obligatoire. Aucune admission.")
    except ValueError as e:
        sys.exit("STOP "+str(e))
