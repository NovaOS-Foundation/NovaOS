# SPDX-License-Identifier: MIT
"""Projection minimale des deux lectures R05 validées. Aucun titre matériel."""
import json
from pathlib import Path
import sys

import rejouer_remise as r


def sid(bdf):
    segment, bus, df = bdf.split(":")
    dev, fn = df.split(".")
    r.exiger(segment == "0000" and int(dev, 16) < 32 and int(fn, 16) < 8, "Adresse")
    return int(bus, 16) * 256 + int(dev, 16) * 8 + int(fn, 16)


def produire(d):
    refs = json.loads((r.PRE / "unites.json").read_bytes())
    bilan = [r.analyser(d, ref) for ref in refs]
    attendu = r.PRE.parent / "v025-remise-ethernet/relecture.json"
    r.exiger(bilan == json.loads(attendu.read_bytes()), "Provenance R05")
    for ref, nom in zip(refs, ("ALX", "TGP"), strict=True):
        brut = (d / (str(ref["source"]) + ".bin")).read_bytes()
        rows = r.relire.decoder(brut)["enregistrements"]
        groupes, = [x["groupes"] for x in rows if x["type"] == "cartes_natives"]
        fs = [x for x in rows if x["type"] == "fonction_native"]
        mots = {x["bdf"]: r.mots(x) for x in fs}
        vus = []
        print(nom)
        for g in sorted(groupes, key=lambda x: x["base"]):
            if g["cible"] == "MCHBAR":
                r.exiger(not g.get("fonctions_declarees"), "MCHBAR inattendu")
                continue
            r.exiger(g["cible"] == "DRHD", "Type de carte inconnu")
            print("DRHD", g["base"])
            for b in sorted(g.get("fonctions_declarees", [])):
                vus.append(b)
                w = mots[b]
                pont = f"{w[24] & 0xffffff:06x}" if w[8] >> 16 == 0x0604 else "-"
                print(f"{sid(b):04x} {w[0]:08x} {w[8]:08x} {int(bool(w[4] & 4))} {pont}")
        r.exiger(len(vus) == len(fs) and sorted(vus) == sorted(mots), "Population")


if __name__ == "__main__":
    produire(Path(sys.argv[1]))
