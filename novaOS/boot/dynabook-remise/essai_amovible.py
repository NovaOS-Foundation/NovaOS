# SPDX-License-Identifier: MIT
"""Relecture et mutations Darwin. Aucune commande QEMU ou écriture sur le disque testé."""
from pathlib import Path
import hashlib
import json
import os
import struct
import sys
import tempfile
import zlib

from amovible import NOM, OCTETS, S, contenu, construire, controler, ouvrir, repertoire
from lire_amovible import EFI, exiger, extraire


def alterer(original, motif, geste):
    copie = bytearray(original)
    geste(copie)
    try:
        extraire(copie)
    except ValueError as e:
        exiger(str(e)==motif,f"Premier refus {e}, attendu {motif}")
        print("refus", motif)
        return
    raise RuntimeError("Copie acceptée "+motif)


def muter(data):
    esp = 2048*S
    fat = esp+32*S
    racine = esp+1072*S
    pe = racine+3*S
    def octet(i):
        def modifier(v):
            v[i] ^= 1
        return modifier
    def gpt(v, double):
        for h,t in ((S,2*S),(OCTETS-S,OCTETS-33*S)):
            if double:
                v[t+128:t+256] = v[t:t+128]
            elif h==S:
                v[t+16] ^= 1
            struct.pack_into("<I",v,h+88,zlib.crc32(v[t:t+16384]))
            v[h+16:h+20] = bytes(4)
            struct.pack_into("<I",v,h+16,zlib.crc32(v[h:h+92]))
    def deux_fat(i):
        def modifier(v):
            for pos in (fat,fat+520*S):
                struct.pack_into("<I",v,pos+i*4,i)
        return modifier
    cas = [
        ("Capacité",lambda v:v.pop()),("MBR protecteur",octet(446+16)),
        ("En-tête GPT",octet(S+16)),("En-tête GPT",octet(OCTETS-S+32)),
        ("CRC GPT",octet(2*S)),("CRC GPT",octet(OCTETS-33*S)),
        ("Miroir ou autre partition",lambda v:gpt(v,False)),
        ("Miroir ou autre partition",lambda v:gpt(v,True)),
        ("BPB FAT32",octet(esp+6*S)),("FSInfo",octet(esp+7*S+488)),
        ("Miroirs FAT",octet(fat+520*S+20)),("Chaîne FAT",deux_fat(5)),
        ("Chaîne orpheline",deux_fat(3000)),("Autre entrée",octet(racine+96)),
        ("Entrée FAT",octet(racine+2*S+64)),("Filiation",octet(racine+2*S+32+26)),
        ("Affectation FAT",octet(racine+2*S+64+26)),
        (EFI,octet(pe)),(EFI,octet(pe+37887)),("LICENCES.TXT",octet(pe+37888)),
        ("Espace libre",octet(34*S)),("Espace libre",octet(esp+10*S)),
        ("Espace libre",octet(esp+67584*S-1)),("Espace libre",octet(OCTETS-34*S))]
    for motif,geste in cas:
        alterer(data,motif,geste)
    return len(cas)


def sorties(d):
    def refus(motif,essai):
        try:
            essai()
        except ValueError as e:
            exiger(str(e)==motif,"Motif de sortie")
            print("refus",motif)
            return
        raise RuntimeError("Sortie acceptée")
    refus("Sortie occupée",lambda:construire(d))
    # Les sentinelles sont les seuls objets temporaires de ce test, sous OS-build.
    with tempfile.TemporaryDirectory(dir=d.parent) as tmp:
        p = Path(tmp)/"OS-build/NovaOS/essai/OS-build/produit"
        p.mkdir(mode=0o700,parents=True)
        x = p/NOM
        x.write_bytes(b"ancien")
        refus("Sortie occupée",lambda:construire(p))
        exiger(x.read_bytes()==b"ancien","Ancien remplacé")
        x.unlink()
        x.symlink_to("absent")
        refus("Sortie occupée",lambda:construire(p))
        x.unlink()
        y = p/"support.json"
        y.write_bytes(b"ancien")
        refus("Sortie occupée",lambda:construire(p))
        y.unlink()
        (p/"cd").mkdir()
        refus("Sélection incompatible",lambda:construire(p))
        (p/"cd").rmdir()
        alias = p.parents[2]/"alias"
        alias.symlink_to(p.parents[1])
        refus("Sortie privée",lambda:repertoire(alias/"OS-build/produit"))
        x.write_bytes(b"ambigu")
        os.link(x,y)
        x.chmod(0o400)
        def lire():
            with ouvrir(p,NOM,6):
                raise RuntimeError("Ouverture ambiguë")
        refus("Fichier ambigu",lire)
    return 7


def main(d):
    with ouvrir(d,NOM,OCTETS) as f:
        recu = controler(f)
        exiger(recu==json.loads((d/"support.json").read_text()),"Reçu")
        original = f.read()
        fichiers = extraire(original)
        with ouvrir(d,"BOOTX64.EFI",37888) as pe:
            exiger(pe.read()==fichiers[EFI],"Extraction exacte")
        # Deuxième production indépendante du fichier de sortie, uniquement en mémoire.
        copie = bytearray(OCTETS)
        for k,bloc in contenu(fichiers[EFI]).items():
            copie[k*S:k*S+len(bloc)] = bloc
        exiger(copie==original,"Reconstruction")
        del copie
        print("disque",recu["disque"],"ESP",recu["esp"])
        for nom,brut in fichiers.items():
            print(nom,len(brut),hashlib.sha256(brut).hexdigest())
        n = muter(original)
        m = sorties(d)
        exiger(controler(f)==recu,"Intégrité après mutations")
        print("copies",n,"sorties",m,"original intact")


if __name__=="__main__":
    exiger(len(sys.argv)==2 and not sys.flags.optimize,"Arguments")
    main(Path(sys.argv[1]))
