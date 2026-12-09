# SPDX-License-Identifier: MIT
"""Relire des captures déjà autorisées. Aucun périphérique, aucun titre de remise."""
import argparse
from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import struct
import sys
import zipfile


def require(ok, label):
    if not ok:
        raise ValueError(label)


def word(v):
    require(type(v) is int and 0 <= v < 0xffffffff, "mot absent ou hors plage")
    return v


def lgmr(v):
    # 631120 §2.1.12, D31:F0 seulement. Ne pas appliquer au registre MSG.
    require(word(v) & 0xfffe == 0, "bits réservés LGMR")
    if not v & 1:
        return None
    base = v & 0xffff0000
    return base, base + 65536


def overlap(a, b):
    return a[0] < b[1] and b[0] < a[1]


def msix(bar, ctl, table, pba):
    # Limité au BAR0 déjà attribué. Aucun accès à la table ou au PBA.
    require(0 <= bar[0] < bar[1] <= 1 << 64, "BAR")
    require(0 <= ctl < 65536 and not ctl & 0x3800, "contrôle MSI-X")
    count = (ctl & 2047) + 1
    zones = []
    for reg, length in [(table, 16 * count), (pba, 8 * ((count + 63) // 64))]:
        require(word(reg) & 7 == 0, "BIR différent de BAR0")
        a = bar[0] + reg
        require(a + length <= bar[1], "hors BAR0")
        zones.append((a, a + length))
    require(not overlap(*zones), "table et PBA superposés")
    return zones


def caps(w):
    require(w[4] & (1 << 20), "liste PCI absente")
    i = w[52] & 255
    seen, out = set(), {}
    while i:
        require(64 <= i <= 252 and not i % 4 and i not in seen, "chaîne PCI")
        seen.add(i)
        h = word(w[i])
        k = h & 255
        if k in (1, 5, 17):
            require(k not in out, "capacité répétée")
            out[k] = (i, h >> 16)
        i = (h >> 8) & 255
    return out


def mcfg(path, table):
    # Vérifier le manifeste privé avec le lecteur existant, sans publier son journal.
    with redirect_stdout(StringIO()):
        dmar = table(path)[4:]
    with zipfile.ZipFile(path) as z:
        data = z.read("ACPI/MCFG.bin")
    require(len(data) == 60 and data[:4] == b"MCFG" and sum(data) % 256 == 0
            and int.from_bytes(data[4:8], "little") == len(data), "MCFG unique")
    base, seg, lo, hi, reserved = struct.unpack_from("<QHBBI", data, 44)
    require(not (seg or lo or reserved or base % (1 << 20)) and
            base + ((hi + 1) << 20) <= 1 << 64, "géométrie ECAM")
    # Recouper les bases et INCLUDE_PCI_ALL uniquement, pas l'identité des démarrages.
    units = {}
    i = 48
    while i < len(dmar):
        kind, n = struct.unpack_from("<HH", dmar, i)
        require(n >= 4 and i + n <= len(dmar), "longueur DMAR")
        if kind == 0:
            require(n >= 16, "DRHD")
            segment, addr = struct.unpack_from("<HQ", dmar, i + 6)
            require(segment == 0 and addr not in units, "segment ou doublon")
            units[addr] = bool(dmar[i + 4] & 1)
        i += n
    return base, hi, units


def region(a):
    return [hex(x) for x in a]


def read(root, records, oem):
    sys.path.insert(0, str(root / "novaOS/tests/ethernet_pci"))
    from decodeurs_observes import CAS, intervalle, mots, relire, sid
    from relire_dmar_prive import table
    result = {}
    for n, digest, family, nic, ident in CAS:
        raw = (records / f"{n}.bin").read_bytes()
        require(sha256(raw).hexdigest() == digest and raw == (records / f"{n+1}.bin").read_bytes(),
                "paire passive différente")
        rows = relire.decoder(raw)["enregistrements"]
        conf, units = {}, {}
        for x in rows:
            if x["type"] == "fonction_native":
                require(x["bdf"] not in conf, "fonction répétée")
                conf[x["bdf"]] = mots(x)
            if x["type"] == "unite_native":
                addr = int(x["base"], 16)
                require(addr not in units, "unité répétée")
                v = x["lecture_passive"]
                c, e, g = (v[k] for k in ("CAP", "ECAP", "GSTS"))
                units[addr] = dict(version=hex(v["VER"]), cap=hex(c), ecap=hex(e), gsts=hex(g),
                    low=bool(c & 32), high=bool(c & 64), drd=bool(c >> 55 & 1),
                    dwd=bool(c >> 54 & 1), ir=bool(e & 8), qi=bool(e & 2),
                    abort_dma=bool(e >> 52 & 1), tes=bool(g >> 31 & 1),
                    ires=bool(g >> 25 & 1), pmen=None)
        intel = family == "TGP"
        path = oem / ("dynabook-tecra-a50-j.zip" if intel else "msi-ge62-6qc.zip")
        base, hi, reported = mcfg(path, table)
        require(units.keys() == reported.keys() and
                [k for k in reported if reported[k]] == [0xfed91000], "répartition DRHD")
        groups, = [x["groupes"] for x in rows if x["type"] == "cartes_natives"]
        group, = [g for g in groups if g["cible"] == "DRHD" and nic in g["fonctions_declarees"]]
        peers = group["fonctions_declarees"]
        require(int(group["base"], 16) == 0xfed91000 and len(peers) == len(set(peers))
                and set(peers) <= conf.keys(), "unité partagée")
        w = conf[nic]
        bar, = [intervalle(x) for x in rows if x["type"] == "descripteur"
                and x["contexte"].get("bdf") == nic and x["contexte"]["index_bar"] == 0]
        require(w[0] == ident and w[8] & 255 == (32 if intel else 16)
                and (w[16] & ~15) == bar[0] and (intel or w[20] == 0), "identité et BAR")
        cap = caps(w)
        off, ctl = cap[5]
        require((ctl >> 1 & 7) <= 5, "taille MSI")
        def loc(bdf, reg):
            require(bdf in conf and sid(bdf) >> 8 <= hi and 0 <= reg < 4096, "repère ECAM")
            return hex(base + (sid(bdf) << 12) + reg)
        r = result[family] = dict(admission=False, source=digest, bar0=region(bar),
            different_acquisitions=True, mcfg=[hex(base), hi], shared=len(peers),
            masters=sum(bool(conf[b][4] & 4) for b in peers),
            units={hex(k): v for k, v in sorted(units.items())},
            msi_offset=hex(off), msi_capacity=1 << ((ctl >> 1) & 7), msi_enabled=bool(ctl & 1),
            pmcsr_offset=hex(cap[1][0]+4), intx_disabled=bool(w[4] & 1024))
        if intel:
            lpc = "0000:00:1f.0"
            spi = conf["0000:00:1f.5"]
            require(conf[lpc][0] == 0xa0828086 and spi[0] == 0xa0a48086 and spi[4] & 2
                    and spi[16] == 0xfe010000 and bar == (0x84400000, 0x84420000)
                    and 17 not in cap and "0000:58:00.0" in peers, "profil TGP")
            aperture = (spi[16], spi[16]+4096)
            require(not overlap(aperture, bar), "SPI")
            # Les deux valeurs sont les seules bases LGMR alignées en conflit.
            require(0x98 not in conf[lpc], "nouvelle donnée LGMR à examiner")
            r.update(spi=region(aperture), lgmr=None, lgmr_mcfg_locator=loc(lpc, 0x98),
                     lgmr_conflicting_enabled_words=[hex(a | 1) for a in range(*bar, 65536)])
        else:
            gpu = conf["0000:01:00.0"]
            require(gpu[0] == 0x139b10de and gpu[0x600] & 65535 == 11
                    and gpu[0x604] == 0x02410001 and {"0000:01:00.0","0000:00:17.0"} <= set(peers),
                    "GM107 et SATA")
            pos, control = cap[17]
            require(pos == 0xd8 and control == 15 and not ({pos+4, pos+8} & w.keys()),
                    "disposition MSI-X à revoir")
            r.update(msix_count=16, msix_enabled=False, table=None, pba=None,
                     msix_mcfg_locators=[loc(nic, pos+i) for i in (4,8)],
                     gm107_vsec=dict(offset="0x600",identifier=1,revision=1,bytes=36,semantics=None))
        require(not r["admission"], "lecture seule")
    return result


def number(s):
    return int(s, 0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    a = sub.add_parser("archives")
    for arg in ("assembly", "records", "oem"):
        a.add_argument(arg, type=Path)
    a = sub.add_parser("lgmr", help="Calcul local sur les dimensions historiques TGP uniquement")
    a.add_argument("value", type=number)
    a = sub.add_parser("msix", help="Calcul local pour la seule géométrie E2400 observée")
    a.add_argument("table", type=number)
    a.add_argument("pba", type=number)
    args = parser.parse_args()
    if args.action == "archives":
        result = read(args.assembly, args.records, args.oem)
    elif args.action == "lgmr":
        z = lgmr(args.value)
        result = dict(admission=False, historical_geometry_only=True,
                      window=region(z) if z else None, intersects_bar=bool(z and overlap(z, (0x84400000,0x84420000))))
    else:
        z = msix((0xdf100000,0xdf140000), 15, args.table, args.pba)
        # NovaDrivers 3a67502f, lecture_bornee.rs, Mac::Alx.pages().
        # Le partage de page compte même si aucun mot lu ne touche la table.
        passive = (0xdf101000, 0xdf102000)
        pages = [(a & ~4095, (b + 4095) & ~4095) for a, b in z]
        result = dict(admission=False, historical_geometry_only=True,
                      table=region(z[0]), pba=region(z[1]), passive_page=region(passive),
                      table_shares_passive_page=overlap(pages[0], passive),
                      pba_shares_passive_page=overlap(pages[1], passive))
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
