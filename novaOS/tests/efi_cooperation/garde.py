# SPDX-License-Identifier: MIT
"""Q35 seul. Support Block I/O en RAM, deux EDU et VT-d. Aucun disque PCI."""
import json
from pathlib import Path
import struct
import sys
import retrait

CAS = (3, 0, 1, 11, 4, 13, 15)


def compacter(image, sortie):
    brut = image.read_bytes()
    retrait.require(len(brut) == 68 << 20, "Taille GPT")
    index = bytearray(len(brut)//1024)
    blocs = bytearray()
    for pos in range(0, len(brut), 4096):
        page = brut[pos:pos+4096]
        if any(page):
            blocs.extend(page)
            struct.pack_into("<I", index, pos//1024, len(blocs)//4096)
    sortie.write_bytes(index + blocs)


def executer(matrice):
    import laboratoire
    root = retrait.OUT
    preuve = json.loads((root/"garde.json").read_text())
    tailles = [4096, 16384, 32768, 65536, 131072] if matrice else [384]*len(CAS)
    profils = [3]*len(tailles) if matrice else CAS
    images = [(root/f"garde-{i}.efi",preuve["images"][str(i)]["pe"]) for i in profils]
    laboratoire.campagne(root/("grande" if matrice else "garde"),images,tailles,vtd=True)


if __name__ == "__main__":
    retrait.require(sys.argv[1:] in (["construire"], ["executer"], ["matrice"]), "Action")
    if sys.argv[1] == "construire":
        retrait.construire(garde=(CAS,compacter))
    else:
        executer(sys.argv[1] == "matrice")
