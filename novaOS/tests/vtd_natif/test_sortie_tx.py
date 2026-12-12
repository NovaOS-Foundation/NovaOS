# SPDX-License-Identifier: MIT
"""Contre-lectures en mémoire, à partir des huit séries Q35 non modifiées."""
from pathlib import Path
import re
import sys
from oem_avis_q35 import relire, verifier, TX_SORTIE


def controler(serie):
    cas = serie.parent.name
    texte = serie.read_text(errors="replace").replace("\r", "")
    j = relire(texte, cas)
    lignes = texte.splitlines()
    n = 0

    def refuser(ls):
        nonlocal n
        try:
            relire("\n".join(ls), cas)
        except ValueError:
            n += 1
            return
        raise AssertionError((cas, n))

    def indice(prefixe):
        indices = [i for i, ligne in enumerate(lignes) if ligne.startswith(prefixe)]
        verifier(len(indices) == 1, prefixe)
        return indices[0]

    for motif in ("LIEN reprise prematuree refusee ", "OEM IPC purge ", "OEM IPC tiers apres purge ", "OEM readmission refusee ",
                  "LIEN nouvelle attribution refusee ", "OEM collecte ", "TX collecte ",
                  "TX case phase=depot ", "TX case phase=apres_collecte ", "TX case phase=final ",
                  "TX bilan ", "OEM bilan ", f"PROC pid={j['pid']} "):
        i = indice(motif)
        refuser(lignes[:i]+lignes[i+1:])
        refuser(lignes[:i+1]+lignes[i:])
    for prefixe, champ, valeur in (
        ("TX case phase=apres_collecte ", r"valeur=\d+", "valeur=7"),
        ("TX bilan ", r"journal=\[.*", "journal=[2, 2, 2, 1, 1, 1]"),
        ("TX collecte ", r"inc=\d+", "inc=0"),
        ("OEM IPC tiers apres purge ", "reception=vide", "reception=avis"),
        ("OEM bilan ", "voisin=true", "voisin=false"),
        ("OEM bilan ", "rendu=false", "rendu=true"),
        ("OEM IPC purge ", "recus=2", "recus=3")):
        i = indice(prefixe)
        refuser(lignes[:i]+[re.sub(champ, valeur, lignes[i])]+lignes[i+1:])
    autre = lignes.copy()
    i, k = indice("TX case phase=depot "), indice(f"PROC pid={j['pid']} ")
    autre[i], autre[k] = autre[k], autre[i]
    refuser(autre)
    if j["pair"] is not None:
        i = indice("TX pair ")
        refuser(lignes[:i]+lignes[i+1:])
        refuser(texte.replace(j["pair"], "0"*16).splitlines())
    print(cas, n, "mutations refusées")


if __name__ == "__main__":
    for nom in TX_SORTIE:
        for famille in ("tgp", "alx"):
            controler(Path(sys.argv[1]) / (nom+"-"+famille) / "serie.log")
