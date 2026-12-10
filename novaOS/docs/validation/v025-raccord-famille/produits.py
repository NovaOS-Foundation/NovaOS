# SPDX-License-Identifier: MIT
"""Comparer les segments réellement chargeables et les produits sans symboles."""
from pathlib import Path
import hashlib
import json
import struct
import sys


def sha(b):
    return hashlib.sha256(b).hexdigest()


def elf(p):
    data = p.read_bytes()
    if data[:6] != b"\x7fELF\x02\x01":
        raise ValueError(p)
    machine, = struct.unpack_from("<H",data,18)
    entree, ph = struct.unpack_from("<QQ",data,24)
    pas,n = struct.unpack_from("<HH",data,54)
    if pas != 56:
        raise ValueError(p)
    segments = []
    for i in range(n):
        typ,droits,off,v,a,taille,memoire,align = struct.unpack_from("<IIQQQQQQ",data,ph+i*pas)
        if typ == 1:
            if off+taille>len(data) or taille>memoire:
                raise ValueError(p)
            segments.append([droits,off,v,a,taille,memoire,align,sha(data[off:off+taille])])
    if not segments:
        raise ValueError(p)
    return (machine,entree,segments),sha(data)


def comparer(b):
    resultat = {}
    for nom in ("products/arm","products/x86","products/q35","products/modele.elf",
                "OS-build/passif/photo-decodeurs","OS-build/passif/live-admission-a8"):
        t,c = [b/n/nom for n in ("corrigeBuild","candidatBuild")]
        a,h = elf(t)
        x,k = elf(c)
        u,v = (t,c) if nom.endswith(".elf") else (t.with_suffix(".stripped"),c.with_suffix(".stripped"))
        if a != x or u.read_bytes()!=v.read_bytes():
            raise ValueError(nom)
        resultat[nom] = dict(temoin=h,candidat=k,charge=a,sans_symboles=sha(v.read_bytes()))
    return resultat


if __name__=="__main__":
    print(json.dumps(comparer(Path(sys.argv[1])),indent=2,sort_keys=True))
