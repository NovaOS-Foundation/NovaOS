# SPDX-License-Identifier: MIT
"""Relire la seule collecte privée P25-2B du 10 décembre. Aucune admission."""
from collections import Counter, defaultdict
from graphlib import TopologicalSorter
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI.parents[3] / "boot/passif-gestion"))
from complement import verifier, exiger

SOMME = "3010CC3C87765AAE65EBE1018A10D4465459C8734C5CFB61B1DCB42D80F38C65"
FICHIER = "01a57a7f1989887c5b8d873bfab34991b5925845f46901e3f83909bf583f038c"


def relations(section, n):
    motif = r"(\d+)(S?B?)>A(\d+)>(\d+|-)(S?B?)/(\d+)/(\d+)/(G\d+|PCI|PATH|ROOT)\b"
    items = re.findall(motif, section)
    exiger(len(items) == len(set(items)) == n, "Relations absentes ou répétées")
    return items


def lire(texte):
    lignes, h = verifier(texte)
    exiger(h == SOMME and len(lignes) == 159, "Autre collecte")
    exiger(sha256(texte.encode("ascii")).hexdigest() == FICHIER, "Fichier non canonique")
    exiger(lignes[2:4] == [
        "NIC 82 BOOT 72 HANDLES 578 LIGNES 1282 ZONE 46",
        "RACINES 1 GESTIONS 1 STOCKAGE 7 AGENTS 28",
    ], "Population")
    direct, reste = "\n".join(lignes).split("ZONE HORS TEST RESTANT 155 ")
    zone, reste = reste.split("EXTERIEUR PILOTES S OU B 10 ")
    externe, reste = reste.split("COMPTES 1153 INCONNUS 0 ")
    guid = dict(re.findall(r"^G(\d+)=([0-9A-F-]{36})$", externe, re.M))
    exiger(len(guid) == 33 and guid["6"] == "A19832B9-AC25-11D3-9A2D-0090273FC14D",
           "Dictionnaire SNP")
    nic = relations(direct, 14)
    forts = relations(zone, 155)
    voisins = relations(externe, 10)
    pci = [(a, c, t, int(n)) for u, _, a, c, _, t, n, g in nic if u == "82" and g == "PCI"]
    exiger(pci == [
        ("117", "61", "08", 1), ("117", "82", "10", 1), ("139", "61", "02", 1),
        ("141", "82", "02", 1), ("578", "-", "01", 39),
    ], "PCI")
    exiger(all(a == "139" and g == "PATH" and t == "04" and "S" in m
               for u, m, a, c, f, t, n, g in voisins), "Voisins détaillés")

    # Une ligne 08 part de l'hôte du protocole. Une ligne 10 ne crée pas d'enfant.
    parents = defaultdict(set)
    exclusifs = []
    comptes = Counter()
    sommes = Counter()
    arcs = 0
    for u, m, a, c, f, t, n, g in nic + forts:
        if u == "406" and c != "82":
            continue  # Gestion de la racine hors zone.
        comptes[a, t] += 1
        sommes[a, t] += int(n)
        if t == "08":
            parents[int(c)].add(int(u))
            arcs += int(u != "406")
        if t == "30":
            exiger(g == "G6", "Interface exclusive")
            exclusifs.append((int(u), int(a)))
    ordre = list(TopologicalSorter(parents).static_order())
    exiger(ordre[:2] == [406, 82] and len(ordre) == 47 and parents[61] == {82}, "Composante")
    exiger(exclusifs == [(19, 137), (36, 162)], "Exclusivités SNP")

    stats = re.findall(r"A(\d+)/([XZ])(\d+)/(\d+)/(\d+)/(\d+)/(\d+)", reste)
    local = {(a, t): (int(k), int(n)) for a, z, t, k, n, _, _ in stats if z == "Z"}
    exiger(sum(int(r[3]) for r in stats) == 1153, "Total lignes")
    exiger({k: v for k, v in local.items() if k[1] != "04"} ==
           {k: (v, sommes[k]) for k, v in comptes.items() if k[1] != "04"}, "Zone hors TEST")
    images = dict(re.findall(r"^I(\d+)/[^\n]*?/([A-F0-9-]{36})$", reste, re.M))
    groupes = defaultdict(list)
    for a, d, i in re.findall(r"B(\d+)=D(\d+)=I(\d+)\.[0-9A-F]{8}\.R1\b", reste):
        exiger(a == d and i in images, "Binding")
        groupes[i].append(int(a))
    exiger(groupes["162"] == [137, 162] and groupes["117"] == [117], "Partage")
    exiger(len(images) == 22 and sum(map(len, groupes.values())) == 25, "Images")
    exiger(images["162"] == guid["30"] and images["117"] == "493618A1-35EE-47FC-BC7A-76F150BE202A",
           "Identifiants déclarés")
    return dict(
        sha256=h, lignes=len(lignes), pci=sum(r[3] for r in pci), arcs_08_zone=arcs,
        feuilles=sorted(set(ordre) - set.union(*parents.values())),
        parents_multiples={k: sorted(v) for k, v in parents.items() if len(v) > 1},
        images_partagees={i: v for i, v in groupes.items() if len(v) > 1},
        snp_exclusifs=exclusifs, lignes_zone=sum(v[0] for v in local.values()),
        tests_path_A139=sum(int(r[6]) for r in voisins),
        exterieur_marque=[r for r in stats if r[1] == "X" and r[5:] != ("0", "0")],
    )


if __name__ == "__main__":
    with Path(sys.argv[1]).open("rb") as f:
        texte = f.read(24001).decode("ascii")
    resultat = lire(texte)
    pages = re.split(r"(?m)(?=^P25-2B  PAGE )", texte)[1:]
    exiger(len(pages) == 9, "Neuf photos attendues")
    essais = [
        texte.replace("63S/04/2/", "63S/04/1/"), texte.replace("PAGE 3/", "PAGE 2/"),
        texte.replace("PHOTO 5/9 PRETE", ""), texte.replace(SOMME, "0"*64),
        texte.split("FIN P25-2B")[0], texte+texte, "".join(reversed(pages)),
        texte.replace(SOMME[:12], "0"*12, 1),
    ]
    essais.extend("".join(pages[:i] + pages[i+1:]) for i in range(len(pages)))
    for autre in essais:
        try:
            lire(autre)
        except ValueError:
            continue
        raise ValueError("Altération acceptée")
    print(json.dumps(dict(resultat, alterations_refusees=len(essais)), indent=2, sort_keys=True))
