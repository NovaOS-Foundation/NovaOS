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


def optionnel(mots, offset):
    return hex(mots[offset]) if offset in mots else None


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
        if nom == "TGP":
            h, spi = config["0000:00:00.0"], config["0000:00:1f.5"]
            exiger((h[0], h[8]) == (0x9a148086, 0x06000001)
                   and (spi[0], spi[8], spi[4]&0xffff, spi[16])
                   == (0xa0a48086, 0x0c800020, 0x402, 0xfe010000), "Profil SPI fixe")
            for rid in ("0000:00:15.0", "0000:00:15.2"):
                w = config[rid]
                exiger((w[4]&6, w[16], w[20]) == (4, 4, 0), "Base non affectée")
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
        ligne(sid(bdf), len(config))
        bilan["hors_classes_partage"] = []
        bilan["ecarts_bases"] = {}
        for k, w in sorted(config.items()):
            classe = w[8] >> 8
            entete = w[12] >> 16 & 127
            exiger(entete == int(k in ponts), "Type d'en-tête")
            if classe not in (0x020000, 0x060400, 0x010601, 0x010802, 0x0c0330):
                bilan["hors_classes_partage"].append(k)
            ligne(sid(k), classe)
            if k in ponts:
                ligne(w[24] >> 8 & 255, w[24] >> 16 & 255)
            ligne(*(w[i] for i in range(16, 24 if entete else 40, 4)))
            plages = list(filter(None, (intervalle(x) for x in ds if x["contexte"].get("bdf") == k)))
            ligne(len(plages))
            for lo, hi in plages:
                ligne(lo, hi-lo)
            if nom == "TGP" and sid(k) in (0xa8, 0xaa, 0xfd):
                bilan["ecarts_bases"][k] = dict(mse=bool(w[4]&2), bme=bool(w[4]&4),
                    bar0=[hex(w[16]), hex(w[20])], pi=list(map(plage, plages)))
        ligne(len(ponts))
        for k, w in sorted(ponts.items()):
            fenetres = list(pont(w))
            exiger(all(map(incluse, fenetres)), "Décodage de pont hors racine")
            # Diagnostic structurel uniquement. Un en-tête rencontré après
            # un refus du lecteur strict ne vaut pas validation de la chaîne.
            chaine = []
            offset = 0x100
            while offset:
                exiger(0x100 <= offset <= 0xffc and offset % 4 == 0 and
                       offset not in chaine and w[offset] not in (0, 0xffffffff), "Chaîne observée")
                chaine.append(offset)
                offset = w[offset] >> 20
            detail = dict(entetes={hex(i): hex(w[i]) for i in chaine}, fenetres=list(map(plage, fenetres)), mem=bool(w[4]&2))
            if w[0] in (0xa1108086, 0xa1138086):
                exiger(w[0x100] >> 20 == 0x140 and w[0x140] == 0x2201000d, "Chaîne ACS")
                detail.update(cap=hex(w[0x144]), ctl=hex(w[0x148]), suivant=hex(w[0x220]))
            if nom == "TGP":
                exiger(0x220 in chaine and w[0x220] & 0xffff == 13, "En-tête ACS")
                detail.update(mot_224=hex(w[0x224]), mot_228=optionnel(w, 0x228))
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
        lignes = [x for x in trace.splitlines() if x.startswith(("PLACEMENT ", "PONT ", "BAR ", "EXCLUSION "))]
        exiger("1 passed; 0 failed" in trace and len(lignes) == 22, "Lecture incomplète")
        lectures.append(lignes)
    exiger(lectures[0] == lectures[1], "Divergence entre hôtes")
    print(json.dumps(dict(releves=bilan, relecture=lectures[0]), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
