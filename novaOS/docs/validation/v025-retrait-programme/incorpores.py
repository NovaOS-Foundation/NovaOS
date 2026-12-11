# SPDX-License-Identifier: MIT
"""Compter les octets distincts dans les intervalles ELF64 incorporés, sans transformation."""
import json
from pathlib import Path
import struct
import sys


def intervalles(data, segment):
    debut = segment["offset"]
    fin = debut + segment["filesz"]
    if fin > len(data):
        raise ValueError("segment incomplet")
    resultats = []
    i = debut
    while (i := data.find(b"\x7fELF\x02\x01\x01", i, fin)) >= 0:
        genre = struct.unpack_from("<H", data, i + 16)[0]
        if genre not in (2, 3):
            i += 1
            continue
        table = struct.unpack_from("<Q", data, i + 40)[0]
        pas, nombre = struct.unpack_from("<HH", data, i + 58)
        borne = i + table + pas * nombre
        if not (pas == 64 and nombre and table >= 64 and borne <= fin):
            raise ValueError(("table ELF", i))
        resultats.append((i, borne))
        i = borne
    return resultats


def comparer(ancien, nouveau, segments):
    bilan = {}
    for nom, mesure in segments.items():
        if nom == "products/modele.elf":
            continue
        if Path(nom).is_absolute() or ".." in Path(nom).parts:
            raise ValueError(nom)
        x, y = (d.joinpath(nom).read_bytes() for d in (ancien, nouveau))
        g, d = (mesure[c]["load"][2] for c in ("avant", "apres"))
        plages = intervalles(x, g)
        if not plages or plages != intervalles(y, d):
            raise ValueError(("intervalles non comparables", nom))
        ecarts = [sum(a != b for a, b in zip(x[i:j], y[i:j], strict=True)) for i, j in plages]
        total = mesure["comparaison"][2]["octets"]
        if sum(ecarts) > total:
            raise ValueError(nom)
        bilan[nom] = dict(intervalles=len(plages), differents=sum(bool(n) for n in ecarts),
                          internes=sum(ecarts), autres=total-sum(ecarts))
    return bilan


if __name__ == "__main__":
    x, y, s = map(Path, sys.argv[1:])
    print(json.dumps(comparer(x, y, json.loads(s.read_bytes())), indent=2, sort_keys=True))
