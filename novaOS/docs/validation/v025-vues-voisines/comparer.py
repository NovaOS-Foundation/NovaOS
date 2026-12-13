# SPDX-License-Identifier: MIT
"""Comparer hors ligne le produit READ historique aux octets de la reconstruction."""
from collections import Counter
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
from struct import unpack_from
import sys

REFERENCE = "d015012f4dd6095b2959912c4309cd660eec1bd56ae9db4a3fa6e4e50e0ff9ff"
ENTETE = rb"\x7fELF\x02\x01\x01"
OBJETS = ("storage-media.bin", "shell.elf", "head.elf", "mkdir.elf", "cp.elf",
          "mv.elf", "more.elf", "wc.elf", "vi.elf")


def exiger(condition, message):
    if not condition:
        raise ValueError(message)


def empreinte(donnees):
    return sha256(donnees).hexdigest()


def sections(elf):
    exiger(re.match(ENTETE, elf) and unpack_from("<H", elf, 18)[0] == 62, "ELF x86_64")
    debut = unpack_from("<Q", elf, 40)[0]
    pas, nombre, index = unpack_from("<HHH", elf, 58)
    exiger(pas == 64 and 0 < index < nombre and debut + pas * nombre <= len(elf), "sections")
    table = [unpack_from("<IIQQQQIIQQ", elf, debut + i * pas) for i in range(nombre)]
    i, n = table[index][4:6]
    noms = elf[i:i + n]
    resultat = {}
    for nom, nature, _, _, pos, longueur, *_ in table:
        if nature == 8 or not longueur:  # SHT_NOBITS ou section vide
            continue
        cle = noms[nom:noms.index(b"\0", nom)].decode("ascii")
        exiger(cle not in resultat and pos + longueur <= len(elf), "section " + cle)
        resultat[cle] = (pos, pos + longueur)
    return resultat


def objets(elf, debut, fin):
    # Ces ELF locaux se terminent par leur table de sections. La comparaison
    # exige aussi l'identité de chaque objet modifié avec une sortie entière.
    plages = []
    for m in re.compile(ENTETE).finditer(elf, debut, fin):
        i = m.start()
        if i + 64 > fin or unpack_from("<H", elf, i + 18)[0] != 62:
            continue
        pos = unpack_from("<Q", elf, i + 40)[0]
        pas, n, index = unpack_from("<HHH", elf, i + 58)
        j = i + pos + n * pas
        if pas == 64 and 0 < index < n and j <= fin:
            exiger(not plages or plages[-1][1] <= i, "objets superposés")
            plages.append((i, j))
    return plages


def comparer(archive, candidat):
    avant = gzip.decompress((archive / "charge.elf.gz").read_bytes())
    apres = candidat.read_bytes()
    exiger(empreinte(avant) == REFERENCE and len(avant) == len(apres), "charge historique")
    table = sections(avant)
    exiger(table == sections(apres), "disposition de la charge")
    i, j = table[".text"]
    exiger(avant[i:j] == apres[i:j], "texte du noyau")
    rapport = dict(avant=REFERENCE, candidat=empreinte(apres), taille=len(apres),
                   texte=empreinte(apres[i:j]), longueur_texte=j - i)
    debut, fin = table[".rodata"]
    plages = objets(avant, debut, fin)
    exiger(plages == objets(apres, debut, fin), "disposition interne")
    racine = candidat.parent / "cargo/x86_64-unknown-none/release/build"

    def lire(nom):
        chemin, = racine.glob("novaos-*/out/" + nom)
        return chemin.read_bytes()

    acteurs = json.loads((archive / "positions.json").read_bytes())
    exiger(set(acteurs) == {"manager", "driver", "block", "client"}, "acteurs READ")
    rapport["acteurs"] = {}
    for nom, (i, n) in acteurs.items():
        charge = lire("nvme_" + nom + ".bin")
        exiger(debut <= i < i + n <= fin and charge == avant[i:i+n] == apres[i:i+n], nom)
        rapport["acteurs"][nom] = [i, n, empreinte(charge)]
    sorties = {nom: lire(nom) for nom in OBJETS}
    ecarts = []
    curseur = 0
    for i, j in plages:
        exiger(avant[curseur:i] == apres[curseur:i], "écart hors objet")
        curseur = j
        x, y = avant[i:j], apres[i:j]
        if x != y:
            nom, = [cle for cle, contenu in sorties.items() if y == contenu]
            ecarts.append(dict(nom=nom, position=i, taille=j-i, avant=empreinte(x),
                               apres=empreinte(y), ecart=sum(a != b for a, b in zip(x, y))))
    exiger(avant[curseur:] == apres[curseur:], "écart final hors objet")
    comptes = Counter(obj["nom"] for obj in ecarts)
    exiger(all(n <= (4 if nom == "storage-media.bin" else 1)
               for nom, n in comptes.items()), "multiplicité des objets")
    return dict(rapport, objets=len(plages), differences=ecarts,
                total=sum(x["ecart"] for x in ecarts))


if __name__ == "__main__":
    print(json.dumps(comparer(*map(Path, sys.argv[1:])), indent=2, sort_keys=True))
