#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Ne conserver que les preuves du banc terminé. Refuser tout écrasement."""
from pathlib import Path
import json
import shutil
import sys

source,destination=map(Path,sys.argv[1:3])
destination.mkdir(exist_ok=True)
def garder(p):
    q=destination/p.relative_to(source)
    if p.is_symlink() or not p.is_file():
        raise ValueError(p)
    if q.exists():
        if q.read_bytes()!=p.read_bytes():
            raise ValueError(q)
        return
    q.parent.mkdir(parents=True,exist_ok=True)
    with q.open("xb") as f:
        f.write(p.read_bytes())
    if q.read_bytes()!=p.read_bytes():
        raise ValueError(q)

for nom in sys.argv[3:]:
    if "/" in nom or not nom.startswith("suite_"):
        raise ValueError(nom)
    garder(source/(nom.split("-")[0]+".json"))
    racine=source/nom
    c=racine/"controle.json"
    d=json.loads(c.read_bytes())
    if not (d["verrou"]["liberation"] and d["retrait_sous_verrou"] and
            d["original"]==d["original_final"]):
        raise ValueError("fermeture du banc")
    garder(c)
    for i in range(len(d["passages"])):
        p=racine/str(i)
        for f in p.iterdir():
            if f.name in ("trace","serie.log","qemu.log","unite.log") or f.suffix in (
                    ".voisin",".json",".gz",".bloc"):
                garder(f)
