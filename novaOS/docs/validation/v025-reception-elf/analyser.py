# SPDX-License-Identifier: MIT
"""Recette en lecture seule. Les deux arborescences contiennent des ELF non modifiés."""
import hashlib
import json
from pathlib import Path
import struct
import sys

def sha(buf):
    return hashlib.sha256(buf).hexdigest()

def lire(p):
    data = p.read_bytes()
    if data[:7] != b"\x7fELF\x02\x01\x01":
        raise ValueError(p)
    _, typ, isa, _, start, ph, sh, _, _, step, count, size, nsec, index = struct.unpack_from(
        "<16sHHIQQQIHHHHHH", data)
    if step != 56 or not count or ph + step * count > len(data):
        raise ValueError(p)
    sections = []
    if nsec:
        if size != 64 or index >= nsec or sh + size * nsec > len(data):
            raise ValueError(p)
        sec = [struct.unpack_from("<IIQQQQIIQQ", data, sh + size*i) for i in range(nsec)]
        pos, nb = sec[index][4:6]
        noms = data[pos:pos+nb]
        for name, kind, flags, addr, off, nb, *_ in sec:
            if flags & 2 and kind != 8 and nb:
                sections.append((off, off+nb, noms[name:].split(b"\0", 1)[0].decode()))
    segments = []
    for i in range(count):
        kind, flags, off, va, pa, filesz, memsz, align = struct.unpack_from(
            "<IIQQQQQQ", data, ph + i*step)
        if kind != 1:
            continue
        if not (off+filesz <= len(data) and filesz <= memsz):
            raise ValueError(p)
        segments.append(dict(ph=i, flags=flags, offset=off, va=va, pa=pa, filesz=filesz,
                             memsz=memsz, align=align, sha256=sha(data[off:off+filesz])))
    if not segments:
        raise ValueError(p)
    return dict(sha256=sha(data), type=typ, isa=isa, entry=start, load=segments), data, sections

def comparer(x, y):
    (a, u, sa), (b, v, sb) = lire(x), lire(y)
    detail = []
    for i in range(max(len(a["load"]),len(b["load"]))):
        if i >= min(len(a["load"]),len(b["load"])):
            detail.append(dict(index=i, absent="avant" if i >= len(a["load"]) else "apres"))
            continue
        g, d = a["load"][i], b["load"][i]
        gauche = u[g["offset"]:g["offset"]+g["filesz"]]
        droite = v[d["offset"]:d["offset"]+d["filesz"]]
        nombre = 0
        plages = 0
        fin = -2
        debut = None
        par_section = {}
        exemples = []
        if gauche != droite:
            for j in range(max(len(gauche), len(droite))):
                if j < min(len(gauche),len(droite)) and gauche[j] == droite[j]:
                    continue
                if debut is None:
                    debut = j
                if j != fin+1:
                    plages += 1
                    if len(exemples) < 12:
                        exemples.append([j,gauche[j:j+8].hex(),droite[j:j+8].hex()])
                nombre += 1
                fin = j
                def section(h, s):
                    if j >= h["filesz"]:
                        return "absent"
                    return next((nom for lo,hi,nom in s if lo <= h["offset"]+j < hi), "hors-section")
                k = section(g,sa) + "/" + section(d,sb)
                par_section[k] = par_section.get(k,0)+1
        detail.append(dict(index=i, attributs=[k for k in g if k not in ("sha256","ph") and g[k]!=d[k]],
                           octets=nombre, plages=plages, debut=debut, fin=fin if nombre else None,
                           sections=par_section, exemples=exemples))
    return dict(avant=a, apres=b, comparaison=detail)

if __name__ == "__main__":
    avant, apres, historique = map(Path, sys.argv[1:])
    resultats = {}
    for nom, ref in json.loads(historique.read_bytes()).items():
        if Path(nom).is_absolute() or ".." in Path(nom).parts:
            raise ValueError(nom)
        x, y = avant/nom, apres/nom
        r = comparer(x,y)
        for f, cote, cle in ((x,"avant","temoin"), (y,"apres","candidat")):
            z = f if f.suffix == ".elf" else f.with_suffix(".stripped")
            r[cote]["sha_produit"] = sha(z.read_bytes())
            r[cote]["brut_historique"] = r[cote]["sha256"] == ref[cle]
            r[cote]["produit_historique"] = r[cote]["sha_produit"] == ref["sha_"+cle]
        resultats[nom] = r
    print(json.dumps(resultats, indent=2, sort_keys=True))
