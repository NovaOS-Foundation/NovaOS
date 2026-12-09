# SPDX-License-Identifier: MIT
"""P25-1. Construction hors ligne sur fichier neuf et relecture indépendante."""
import argparse
import hashlib
import io
import json
import mmap
from pathlib import Path
import struct
import sys
import tarfile
import tomllib
import uuid
import zlib

ICI = Path(__file__).resolve().parent
NOVA = ICI.parents[1]
sys.path.insert(0, str(ICI.parent / "diagnostic-5n"))
from support import S, ESP, PART, RES, FAT, DATA, CLUSTERS, secteur_entree, require
from verifier5n import fat_files

TAILLE = 4_005_560_320
FIN = TAILLE // S - 1
TYPE = uuid.UUID("c12a7328-f81f-11d2-ba4b-00a0c93ec93b").bytes_le
BOOT = "EFI/BOOT/BOOTX64.EFI"
LABEL = "NOVAPASSIF"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def ordinaire(p):
    require(p.is_file() and not p.is_symlink(), "Fichier ordinaire requis")
    return p


def notices(crate):
    dep, = [x for x in tomllib.loads((ICI / "Cargo.lock").read_text())["package"]
            if x["name"] == "r-efi" and x["version"] == "6.0.0"]
    data = ordinaire(crate).read_bytes()
    require(sha(data) == dep["checksum"], "Archive r-efi")
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as t:
        auteur = t.extractfile("r-efi-6.0.0/AUTHORS").read()
    return ((NOVA / "LICENSE").read_bytes() + b"\nr-efi 6.0.0 (MIT)\n" + auteur)


def blocs(pe, legal):
    def guid(nom):
        return uuid.uuid5(uuid.NAMESPACE_URL, "urn:novaos:p25-1:" + sha(pe) + nom).bytes_le

    mbr = bytearray(S)
    struct.pack_into("<B3sB3sII", mbr, 446, 0, b"\0\x02\0", 238, b"\xff"*3, 1, FIN)
    mbr[510:] = b"\x55\xaa"
    table = struct.pack("<16s16sQQQ72s", TYPE, guid("esp"), ESP, ESP+PART-1, 0,
                        LABEL.encode("utf-16-le")).ljust(16384, b"\0")
    out = {0: mbr, 2: table, FIN-32: table}
    for ici, autre, t in ((1, FIN, 2), (FIN, 1, FIN-32)):
        h = bytearray(S)
        struct.pack_into("<8sIIIIQQQQ16sQIII", h, 0, b"EFI PART", 65536, 92, 0, 0,
                         ici, autre, 34, FIN-33, guid("disque"), t, 128, 128, zlib.crc32(table))
        struct.pack_into("<I", h, 16, zlib.crc32(h[:92]))
        out[ici] = h

    def rep(nom, c):
        return secteur_entree(nom, c, dossier=True)

    def liens(c, parent):
        return rep(b".          ", c) + rep(b"..         ", parent)

    def adresse(c):
        return ESP+DATA+c-2

    fat = [0xffffff8] + [0xfffffff]*4  # réservé, racine, EFI, BOOT

    def fichier(nom, contenu):
        c = len(fat)
        fin = c + (len(contenu)+S-1)//S
        require(c < fin <= CLUSTERS+2, "Capacité ESP")
        fat.extend(range(c+1, fin))
        fat.append(0xfffffff)
        out[adresse(c)] = contenu
        return secteur_entree(nom, c, len(contenu))

    label = LABEL.encode().ljust(11)
    out[adresse(4)] = liens(4, 3) + fichier(b"BOOTX64 EFI", pe)
    out[adresse(3)] = liens(3, 0) + rep(b"BOOT       ", 4)
    out[adresse(2)] = (label + b"\x08").ljust(32, b"\0") + rep(b"EFI        ", 3) + fichier(
        b"LICENCESTXT", legal)
    require(CLUSTERS >= 65525 and (CLUSTERS+2)*4 <= FAT*S, "FAT32")
    out[ESP+RES] = out[ESP+RES+FAT] = struct.pack(f"<{len(fat)}I", *fat)
    boot = bytearray(S)
    boot[:11] = b"\xeb\x58\x90NOVAOS  "
    struct.pack_into("<HBHBHHBHHHIIIHHIHH", boot, 11, S, 1, RES, 2, 0, 0, 248,
                     0, 63, 255, ESP, PART, FAT, 0, 0, 2, 1, 6)
    struct.pack_into("<BBBI", boot, 64, 128, 0, 41, zlib.crc32(label))
    boot[71:90] = label + b"FAT32   "
    boot[510:] = b"\x55\xaa"
    info = bytearray(S)
    info[:4], info[484:488], info[510:] = b"RRaA", b"rrAa", b"\x55\xaa"
    struct.pack_into("<II", info, 488, CLUSTERS+2-len(fat), len(fat))
    out[ESP] = out[ESP+6] = boot
    out[ESP+1] = out[ESP+7] = info
    return out


def verifier_pe(pe):
    require(pe[:2] == b"MZ" and b"/Users/" not in pe, "PE ou chemin privé")
    o, = struct.unpack_from("<I", pe, 60)
    def entier(i, n=4):
        return int.from_bytes(pe[o+i:o+i+n], "little")
    require(len(pe) >= o+264 and pe[o:o+4] == b"PE\0\0" and entier(4, 2) == 0x8664
            and entier(8) == 0 and entier(24, 2) == 0x20b and entier(92, 2) == 10
            and entier(132) == 16 and all(entier(136+8*i, 8) == 0 for i in (1, 4, 6)),
            "EFI x64 non signé sans import ni débogage")


def verifier(p, attendu=None):
    require(ordinaire(p).stat().st_size == TAILLE, "Taille du disque")
    with p.open("rb") as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as d:
        require(d[450] == 238 and d[510:512] == b"\x55\xaa"
                and struct.unpack_from("<II", d, 454) == (1, FIN), "MBR")
        tables = []
        for ici, autre, t in ((1, FIN, 2), (FIN, 1, FIN-32)):
            h = bytearray(d[ici*S:ici*S+92])
            crc, = struct.unpack_from("<I", h, 16)
            h[16:20] = bytes(4)
            require(h[:8] == b"EFI PART" and zlib.crc32(h) == crc
                    and struct.unpack_from("<II", h, 8) == (65536, 92)
                    and struct.unpack_from("<4Q", h, 24) == (ici, autre, 34, FIN-33), "En-tête GPT")
            a = d[t*S:t*S+16384]
            require(struct.unpack_from("<QIII", h, 72) == (t, 128, 128, zlib.crc32(a))
                    and a[:16] == TYPE and struct.unpack_from("<3Q", a, 32) == (ESP, ESP+PART-1, 0)
                    and not any(a[128:]), "Partition ESP unique")
            tables.append((h[56:72], a))
        require(tables[0] == tables[1], "Miroir GPT")
        files = fat_files(d, (ESP*S, PART*S), LABEL)
        require(set(files) == {BOOT, "LICENCES.TXT"}, "Contenu ESP")
        verifier_pe(files[BOOT])
        digest = sha(d)
        require(attendu is None or digest == attendu, "SHA-256 intégral")
        return dict(image=digest, octets=len(d), fichiers={k: sha(v) for k, v in files.items()})


def creer(p, pe, legal):
    verifier_pe(pe)
    with p.open("xb") as f:
        for i, data in sorted(blocs(pe, legal).items()):
            require(f.tell() <= i*S, "Chevauchement")
            f.seek(i*S)
            f.write(data)
        require(f.tell() == TAILLE, "Fin du miroir")
    r = verifier(p)
    require(r["fichiers"] == {BOOT: sha(pe), "LICENCES.TXT": sha(legal)}, "Relecture ESP")
    return r


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    modes = cli.add_subparsers(dest="mode", required=True)
    c = modes.add_parser("creer")
    c.add_argument("pe", type=Path)
    c.add_argument("crate", type=Path)
    c.add_argument("image", type=Path)
    v = modes.add_parser("verifier")
    v.add_argument("image", type=Path)
    v.add_argument("sha256")
    a = cli.parse_args()
    resultat = (creer(a.image, ordinaire(a.pe).read_bytes(), notices(a.crate))
                if a.mode == "creer" else verifier(a.image, a.sha256))
    print(json.dumps(resultat, indent=2))
