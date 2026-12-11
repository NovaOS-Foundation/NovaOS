# SPDX-License-Identifier: MIT
"""Mesurer les six ELF et vérifier les deux positions de diagnostic Q35."""
from pathlib import Path
import json
import struct
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "v025-raccord-famille"))
from produits import elf, sha


def positions(src, dst, old, new):
    # Le témoin et le candidat sont produits au même emplacement.
    # Contrôler tous les octets du produit sans symboles, y compris les
    # segments de données. Aucune exclusion générale de la section rodata.
    if len(src) != len(dst) or old[:2] != new[:2]:
        raise ValueError("taille ou entrée Q35")
    if [v[:-1] for v in old[2]] != [v[:-1] for v in new[2]]:
        raise ValueError("géométrie Q35")
    offsets = [i for i, (x, y) in enumerate(zip(src, dst)) if x != y]
    if len(offsets) != 2:
        raise ValueError(offsets[:8])
    name = b"kernel/src/hardware/physical_dma/port_oem.rs"
    result = []
    for pos, lines in zip(offsets, ((446, 457, 37), (491, 502, 45))):
        for buf, line in zip((src, dst), lines[:2]):
            ptr, n, row, col = struct.unpack_from("<QQII", buf, pos-16)
            base, = (off+ptr-va for flags, off, va, _, size, _, _, _ in old[2]
                     if flags == 4 and va <= ptr and ptr+n <= va+size
                     and off <= pos-16 and pos+8 <= off+size)
            if (buf[base:base+n], row, col) != (name, line, lines[2]):
                raise ValueError(pos)
        result.append([pos, *lines])
    return result


def compare(b):
    out = {}
    for nom in ("products/arm", "products/x86", "products/q35", "products/modele.elf",
                "OS-build/passif/photo-decodeurs", "OS-build/passif/live-admission-a8"):
        t, c = [b/n/nom for n in ("corrigeBuild", "candidatBuild")]
        l, h = elf(t)
        v, k = elf(c)
        u, w = (t, c) if nom.endswith(".elf") else (t.with_suffix(".stripped"), c.with_suffix(".stripped"))
        x, y = u.read_bytes(), w.read_bytes()
        diff = []
        if l != v or x != y:
            if nom != "products/q35" or elf(u)[0] != l or elf(w)[0] != v:
                raise ValueError(nom)
            diff = positions(x, y, l, v)
        out[nom] = dict(temoin=h, candidat=k, segments=l == v, sans_symboles=x == y,
                        sha_temoin=sha(x), sha_candidat=sha(y), positions=diff)
    return out


if __name__ == "__main__":
    print(json.dumps(compare(Path(sys.argv[1])), sort_keys=True, indent=2))
