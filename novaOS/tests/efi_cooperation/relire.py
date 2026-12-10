# SPDX-License-Identifier: MIT
"""Relire indépendamment chaque trace privée. Aucun verdict déduit du seul statut EFI."""
import ast
import hashlib
import json
from pathlib import Path
import sys
import struct


def exiger(ok, motif):
    if not ok:
        raise ValueError(motif)


def objet(paires):
    exiger(len(dict(paires)) == len(paires), "clé répétée")
    return dict(paires)


def lire(p):
    return json.loads(p.read_text(), object_pairs_hook=objet)


def sha(d):
    return hashlib.sha256(d).hexdigest()


def parcours(texte, cas, images):
    it = iter(texte.splitlines())

    def ligne(cle):
        s = next(it, "")
        prefixe, _, valeur = s.partition(" ")
        exiger(prefixe == cle, cle)
        return valeur

    def egal(cle, attendu):
        exiger(ligne(cle) == attendu, cle)

    def bind():
        h, a, lo, hi = (int(x, 16) for x in ligne("BIND").split())
        exiger(h == a != 0 and 0 < lo < hi, "binding/image")
        return h, lo, hi

    def opens(i):
        j, s = ligne("OPEN").split(" ", 1)
        exiger(int(j) == i, "protocole")
        return ast.literal_eval(s)

    egal("DEBUT", str(cas))
    egal("IMAGE", images["BUS"])
    bus = bind()
    egal("IMAGE", images["NIC"])
    nic = bind()
    exiger(images["BUS"] != images["NIC"] and
           (bus[2] <= nic[1] or nic[2] <= bus[1]), "images distinctes")
    r, n, e, x = map(int, ligne("CIBLE").split())
    b, d = bus[0], nic[0]
    exiger(len({r, n, e, x, b, d, 0}) == 7, "handles distincts")
    page = int(ligne("RESERVE"))
    exiger(page > 0 and page % 4096 == 0, "page réservée")
    nombre = sum(s.startswith("BLOCK ") for s in texte.splitlines())
    exiger(nombre > 0 and nombre % 3 == 0, "inventaire Block IO")

    def disque():
        v = sorted((int(ligne("BLOCK")), opens(9)) for _ in range(nombre//3))
        exiger(len({h for h, _ in v}) == len(v), "voisins distincts")
        return v

    voisin = disque()
    for avant in [True, False]:
        if not avant:
            egal("STOP", "1 0")
            egal("STOP", f"0 {2**63+7 if cas == 1 else 0}")
            statut = int(ligne("DISCONNECT"))
            exiger(statut == (2**63+14 if cas == 1 else 0), "statut déconnexion")
        exiger(disque() == voisin and bind() == bus and bind() == nic, "conservation")
        exiger(opens(0) == sorted([(b, r, 16, 1), (b, n, 8, 1)]), "racine")
        gestion = [(d, n, 16, 1)] if avant or cas == 1 else []
        enfants = [(d, e, 8, 1)] if avant else []
        droits = [(d, x, 16, 1)] if avant or cas in (1, 2) else []
        exiger(opens(1) == sorted(gestion + enfants) and opens(3) == droits, "droits")
        egal("ETAT", "1 1 2 1 1 [0, 0]" if avant else
             f"0 0 {len(gestion)} {len(droits)} 1 [1, 1]")
        if avant:
            exiger(opens(2) == [], "enfant terminal")
    essais = []
    for i in range([1, 0, 0, 2, 1, 2][cas]):
        k, n, taille, digest = ligne("MAP").split()
        raw = bytes.fromhex(ligne("RAW"))
        exiger(len(raw) == int(n) > 0 and int(taille) >= 40 and len(raw) % int(taille) == 0
               and sha(raw) == digest, "carte brute")
        plages = []
        for off in range(0, len(raw), int(taille)):
            genre, base, pages = struct.unpack_from("<I4xQ8xQ", raw, off)
            fin = base + pages*4096
            if base < page+4096 and page < fin:
                plages.append(genre == 2 and base <= page and page+4096 <= fin)
        exiger(plages == [True], "EfiLoaderData")
        refus = cas >= 3 and i == 0
        if refus:
            egal("INVALIDATION", "")
        else:
            egal("APRES", "CPL0 BS_NUL PAGE_INTACTE")
        egal("EXIT", f"{k} {2**63+2 if refus else 0} {int(not refus)}")
        essais.append((int(k), digest))
    if len(essais) == 2:
        exiger(all(a != b for a, b in zip(*essais)), "carte et clé renouvelées")
    if cas == 4:
        egal("PERTE", "ROUTE RAM RESTAUREE")
    dettes = [int(cas in (1, 2))]*5
    egal("RAM", f"voisin=conserve perte={int(cas == 4)} dettes={dettes}")
    if cas == 5:
        egal("CONTRE", "CARTE")
        egal("DIVERGENCE", "")
    accepte = cas in (0, 3)
    if accepte:
        etat = ligne("KERNEL").split()
        exiger(etat[:2] == ["garde=fermee", "etapes=11"] and len(etat) == 3 and
               etat[2].startswith("intervalles=") and int(etat[2].split("=")[1]) >= 5, "garde")
    egal("RETENU", str(page))
    egal("FIN", ("FERME" if accepte else "REFUS")+" RETENUE SANS_LIVE")
    exiger(next(it, None) is None, "suite imprévue")
    return dict(cas=cas, statut=statut, cartes=len(essais), voisins=len(voisin), ferme=accepte)


def verifier(root, images):
    c = lire(root/"controle.json")
    exiger(c["verrou"]["liberation"], "verrou")
    exiger(c["retrait_sous_verrou"] and c["original"] == c["original_final"], "magasin")
    precedent = c["original"]
    bases = c["final"]["bases"]
    exiger({"PK", "KEK", "db", "dbx"} <= bases.keys(), "bases")
    bilan = []
    exiger(len(c["passages"]) == 6, "nombre de passages")
    for i, p in enumerate(c["passages"]):
        brut = (root/str(i)/"trace").read_bytes()
        exiger(p["profil"] == str(i) and p["sortie"] == 33 and p["trace"] == sha(brut)
               and p["image"] == images[str(i)]["image"], "entrées")
        exiger(p["avant"]["fichier"] == precedent and
               p["avant"]["bases"] == p["apres"]["bases"] == bases, "chaîne")
        init = {"certdb":"04000000", "VendorKeysNv":"01"}
        exiger(p["avant"]["exceptions"] == (init if i else {}) and
               p["apres"]["exceptions"] == init, "variables autorisées")
        precedent = p["apres"]["fichier"]
        texte = brut.decode("ascii")
        resultat = parcours(texte, i, images)
        # Chaque omission d'une ligne de preuve doit être détectée.
        lignes = texte.splitlines()
        for j in range(len(lignes)):
            try:
                parcours("\n".join(lignes[:j]+lignes[j+1:]), i, images)
            except ValueError:
                continue
            raise ValueError(f"omission admise {i}/{j}")
        if i == 1:
            for faux in (0, 2**63+7):
                modifie = texte.replace(f"DISCONNECT {2**63+14}", f"DISCONNECT {faux}")
                try:
                    parcours(modifie, i, images)
                except ValueError as exc:
                    exiger(str(exc) == "statut déconnexion", "autre cause")
                else:
                    raise ValueError("confusion entre Stop et DisconnectController")
        resultat.update(trace=sha(brut), omissions=len(lignes))
        bilan.append(resultat)
    exiger(precedent == c["final"]["fichier"], "dernière copie")
    print(json.dumps(bilan, indent=2))


if __name__ == "__main__":
    verifier(Path(sys.argv[1]), lire(Path(sys.argv[2])))
