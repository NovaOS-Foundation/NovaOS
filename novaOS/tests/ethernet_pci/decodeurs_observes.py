# SPDX-License-Identifier: MIT
"""Projection ciblée de deux relevés passifs. Ne jamais produire de titre Live."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from population_partage import sid
from rejouer_remise import exiger, mots, relire

CAS = (
    (5736, "73e35283b168a5e75f555bc0070eade0e7d56d6a984c0dede63d3604a7c49e23",
     "TGP", "0000:00:1f.6", 0x15fc8086),
    (5739, "3f7edcfead95ccf2adcff815226bb607e4474f0e4e259b36e0412f64733bf925",
     "ALX", "0000:03:00.0", 0xe0a11969),
)


def intervalle(d):
    c = d["champs"]
    a, n = c["minimum"], c["longueur"]
    exiger(int(d["statut_efi"], 16) == 0 and c["translation_brute"] == 0, "PI non admis")
    if n == a == c["maximum"] == 0:
        return None
    exiger(n > 0 and a > 0 and (a | n) % 4096 == 0 and a+n <= 2**64
           and a+n-1 == c["maximum"], "Bornes PI")
    return a, a+n


def pont(w):
    # Limites inclusives alignées au Mio. La partie haute n'est significative
    # que pour le type préchargeable 64 bits. Conserver même les fenêtres inactives.
    for offset in (32, 36):
        v = w[offset]
        mode = v & 15
        exiger(mode == (v >> 16 & 15) and mode in ((0,) if offset == 32 else (0, 1)), "Type")
        a, b = (v & 0xfff0) << 16, (v & 0xfff00000) + 0x100000
        if mode:
            a += w[40] << 32
            b += w[44] << 32
        if a < b:
            yield a, b


def plage(ab):
    return [hex(x) for x in ab]


def projeter(dossier):
    resultat, flux = {}, []
    for n, digest, nom, bdf, ident in CAS:
        a, b = [(dossier / f"{i}.bin").read_bytes() for i in (n, n+1)]
        exiger(a == b and sha256(a).hexdigest() == digest, "Paire optique différente")
        rows = relire.decoder(a)["enregistrements"]
        ds = [x for x in rows if x["type"] == "descripteur" and x["champs"]["espace"] == 0]
        zones = sorted(filter(None, (intervalle(x) for x in ds if x["contexte"]["protocole"] == "racine")))
        exiger(zones and all(x[1] <= y[0] for x, y in zip(zones, zones[1:])), "Fenêtres racine")
        def incluse(z):
            return sum(a <= z[0] < z[1] <= b for a, b in zones) == 1
        bar, = [intervalle(x) for x in ds if x["contexte"].get("bdf") == bdf
                and x["contexte"].get("index_bar") == 0]
        fs = [x for x in rows if x["type"] == "fonction_native"]
        config = {x["bdf"]: mots(x) for x in fs}
        exiger(len(config) == len(fs) and config[bdf][0] == ident and incluse(bar)
               and config[bdf][16] & ~15 == bar[0], "BAR et identité")
        groupes, = [x["groupes"] for x in rows if x["type"] == "cartes_natives"]
        unite, = [g for g in groupes if g["cible"] == "DRHD" and bdf in g["fonctions_declarees"]]
        voisins = unite["fonctions_declarees"]
        etat, = [x["lecture_passive"] for x in rows if x["type"] == "unite_native"
                 and x["champ_natif"] == unite["base"]]
        ponts = {k: v for k, v in config.items() if v[8] >> 8 == 0x060400}
        bilan = dict(rapport=digest, racines=list(map(plage, zones)), bar=plage(bar),
                     fonctions=len(config), unite=len(voisins), bme=sum(bool(config[k][4]&4) for k in voisins),
                     gsts=hex(etat["GSTS"]), plmr=bool(etat["CAP"]&32), phmr=bool(etat["CAP"]&64),
                     ponts={}, admission=False)
        def ligne(*valeurs):
            flux.append(" ".join(f"{x:x}" for x in valeurs))
        ligne(bar[0], bar[1]-bar[0], len(zones))
        for lo, hi in zones:
            ligne(lo, hi-lo)
        ligne(len(ponts))
        for k, w in sorted(ponts.items()):
            fenetres = list(pont(w))
            exiger(all(map(incluse, fenetres)), "Décodage de pont hors racine")
            detail = dict(fenetres=list(map(plage, fenetres)), mem=bool(w[4]&2))
            if w[0] in (0xa1108086, 0xa1138086):
                exiger(w[0x100] >> 20 == 0x140 and w[0x140] == 0x2201000d, "Chaîne ACS")
                detail.update(cap=hex(w[0x144]), ctl=hex(w[0x148]), suivant=hex(w[0x220]))
            bilan["ponts"][k] = detail
            # Rejeu privé uniquement. Ne publier aucun mot brut des captures.
            ligne(sid(k), len(w))
            for o, v in sorted(w.items()):
                ligne(o, v)
        resultat[nom] = bilan
    return resultat, ("\n".join(flux)+"\n").encode()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("rapports", type=Path)
    parser.add_argument("hotes", type=Path)
    args = parser.parse_args()
    bilan, flux = projeter(args.rapports)
    lectures = []
    for arch, isa in (("aarch64", "-arm64"), ("x86_64", "-x86_64")):
        trace = subprocess.check_output(["/usr/bin/arch", isa, args.hotes/arch/"validation",
            "--ignored", "--exact", "fin_bail::partage::decodeurs_observes", "--nocapture"], input=flux).decode()
        lignes = [x for x in trace.splitlines() if x.startswith(("PLACEMENT ", "PONT "))]
        exiger("1 passed; 0 failed" in trace and len(lignes) == 19, "Lecture incomplète")
        lectures.append(lignes)
    exiger(lectures[0] == lectures[1], "Divergence entre hôtes")
    print(json.dumps(dict(releves=bilan, relecture=lectures[0]), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
