#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Clé USB de démarrage du PC : partitions NOVAOS, NOVALOGS, NOVACOMPTES et NOVAFICHIERS.

Usage : cle.py ISO_x86_64 IMAGE_NEUVE [MIO [LIBRES]]

Pour les essais seulement. MIO : taille du volume des fichiers, 64 sinon, de 8 à 256.
LIBRES : volume rempli d'avance, à ce nombre de pages de 4 Kio près.

L'ISO vient de `scripts/iso.sh` ; ses fichiers de démarrage scellés sont repris à
l'octet près. NOVALOGS a le format de la phase 6C : huit dossiers BOOT de fichiers
préalloués, lisibles par macOS et Windows. NOVACOMPTES reçoit les comptes de NovaOS,
sans système de fichiers : une image neuve n'en contient aucun, et recopier une image
sur la clé efface ceux qui y étaient. NOVAFICHIERS est un volume NovaFS vierge, pour les
fichiers des comptes ; `volume/` le formate, il faut donc cargo. L'image est reproductible et n'ouvre
aucun périphérique. Son identité GPT dépend de son contenu : NovaOS n'écrit son
journal que sur le disque dont l'identité est celle de son propre démarrage.
"""
import hashlib
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import uuid
import zlib

ICI = Path(__file__).resolve().parent
sys.path[:0] = [str(ICI), str(ICI.parent / "diagnostic-5n")]
import support  # noqa: E402
from esp_installation import nom_long, secteur_entree  # noqa: E402
from implantation import PROFIL  # noqa: E402
from support import ESP, LOG, S  # noqa: E402

CONF = b"LIMINE~1CON"
COMPTES = LOG + support.PART
EMPLACEMENT = 256 * 1024
# Aligné sur 1 Mio. NovaOS accepte de 8 à 256 Mio.
FICHIERS = -(-(COMPTES + 2 * EMPLACEMENT // S) // (support.MIO // S)) * (support.MIO // S)
FICHIERS_MIO = 64
LIBRES = []
TOTAL = FICHIERS + (FICHIERS_MIO + 1) * support.MIO // S
TYPE_FICHIERS = uuid.UUID("5c1d8a77-0f3e-4b62-9a40-6e6f76616663")
TYPE_COMPTES = uuid.UUID("9f0c6d2e-51b7-4c3a-8e14-6e6f76616370")
# Partition neuve de `novaos_comptes::image_vierge`, seule à permettre le premier compte.
VIERGE = "a08d0821cacff96b8fa33837f9663538d51a52b3672f0ba7e4138c64c4b6d3e2"


def comptes_vierges():
    corps = bytes(33)
    empreinte = hashlib.sha256(b"NovaAuth/comptes/5" + struct.pack("<QQ", 0, len(corps)) + corps).digest()
    b = (b"NVCPT005" + struct.pack("<QI", 0, len(corps)) + empreinte + corps).ljust(2 * EMPLACEMENT, b"\0")
    support.require(hashlib.sha256(b).hexdigest() == VIERGE, "Partition des comptes hors format")
    return b


def fichiers_vierges(disque):
    """Volume lié à cette clé : NovaOS refuse celui d'une autre."""
    with tempfile.TemporaryDirectory() as t:
        # Hors de novaOS : sa configuration de cargo vise le noyau.
        env = {"CARGO_TARGET_DIR": t, **os.environ}
        volume = subprocess.run(["cargo", "run", "--quiet", "--release", "--locked", "--manifest-path", str(ICI / "volume/Cargo.toml"), "--",
                                 disque.hex(), str(FICHIERS_MIO * 256), *LIBRES], cwd=t, env=env, check=True, stdout=subprocess.PIPE).stdout
    support.require(len(volume) == FICHIERS_MIO * support.MIO, "Volume des fichiers incomplet")
    return volume


def extraire(iso, dossier):
    subprocess.run(["xorriso", "-osirrox", "on", "-indev", str(iso), "-extract", "/", str(dossier)],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)


def demarrage(racine):
    """Volume FAT32 de démarrage, un secteur par cluster, fichiers contigus."""
    blocs, table = {}, [0x0FFFFFF8, 0x0FFFFFFF]

    def fichier(nom, data):
        premier, n = len(table), -(-len(data) // S)
        support.require(data and premier + n <= support.CLUSTERS + 2, "Partition de démarrage pleine")
        table.extend(range(premier + 1, premier + n))
        table.append(0x0FFFFFFF)
        blocs[ESP + support.DATA + premier - 2] = data
        return secteur_entree(nom, premier, len(data))

    def dossier(nom, cluster):
        return bytes(secteur_entree(nom, cluster, dossier=True))

    table += [0x0FFFFFFF] * 4  # racine, EFI, EFI/BOOT, boot
    licences = b"".join(p.name.encode() + b"\n" + p.read_bytes() + b"\n" for p in sorted((racine / "licenses").glob("*.txt")))
    liens = lambda c, parent: dossier(b".          ", c) + dossier(b"..         ", parent)  # noqa: E731
    repertoires = [
        bytes(secteur_entree(b"NOVAOS     ", 0)[:11]) + b"\x08" + bytes(20) + dossier(b"EFI        ", 3) + dossier(b"BOOT       ", 5)
        + nom_long("limine.conf", CONF) + fichier(CONF, (racine / "limine.conf").read_bytes()) + fichier(b"LICENCESTXT", licences),
        liens(3, 0) + dossier(b"BOOT       ", 4),
        liens(4, 3) + fichier(b"BOOTX64 EFI", (racine / "EFI/BOOT/BOOTX64.EFI").read_bytes()),
        liens(5, 0) + fichier(b"NOVAOS  ELF", (racine / "boot/novaos.elf").read_bytes()),
    ]
    for i, r in enumerate(repertoires):
        blocs[ESP + support.DATA + i] = r
    # Secteurs d'amorce, FSInfo et tables : ceux du volume NOVALOGS, à leur place.
    modele, _ = support.volume(ESP, "NOVAOS")
    info = bytearray(modele[ESP + 1])
    struct.pack_into("<II", info, 488, support.CLUSTERS - len(table) + 2, len(table))
    for b, d in ((0, modele[ESP]), (6, modele[ESP]), (1, info), (7, info)):
        blocs[ESP + b] = d
    fat = struct.pack(f"<{len(table)}I", *table)
    blocs[ESP + support.RES] = blocs[ESP + support.RES + support.FAT] = fat
    return blocs


def composer(iso):
    with tempfile.TemporaryDirectory() as t:
        extraire(iso, Path(t) / "iso")
        blocs = demarrage(Path(t) / "iso")
    h = hashlib.sha256()
    for lba in sorted(blocs):
        h.update(struct.pack("<Q", lba) + bytes(blocs[lba]))
    # Version 8 d'un GUID : contenu libre, ici l'empreinte du démarrage.
    disque = bytearray(h.digest()[:16])
    disque[7], disque[8] = disque[7] & 15 | 0x80, disque[8] & 63 | 0x80
    blocs.update(support.volume(LOG, "NOVALOGS", journaux=PROFIL)[0])
    blocs[COMPTES] = comptes_vierges()
    blocs[FICHIERS] = fichiers_vierges(disque)
    gpt = {lba: bytearray(b) for lba, b in support.gpt(TOTAL).items()}
    for lba in (2, TOTAL - 33):
        struct.pack_into("<16s16sQQQ72s", gpt[lba], 256, TYPE_COMPTES.bytes_le, support.guid("NOVACOMPTES"), COMPTES,
                         COMPTES + 2 * EMPLACEMENT // S - 1, 0, "NOVACOMPTES".encode("utf-16-le"))
        struct.pack_into("<16s16sQQQ72s", gpt[lba], 384, TYPE_FICHIERS.bytes_le, support.guid("NOVAFICHIERS"), FICHIERS,
                         FICHIERS + FICHIERS_MIO * support.MIO // S - 1, 0, "NOVAFICHIERS".encode("utf-16-le"))
    for lba, b in gpt.items():
        if b[:8] == b"EFI PART":
            b[56:72] = disque
            b[16:20] = bytes(4)
            struct.pack_into("<I", b, 88, zlib.crc32(gpt[2]))
            struct.pack_into("<I", b, 16, zlib.crc32(b[:92]))
        blocs[lba] = b
    image = bytearray(TOTAL * S)
    for lba, b in blocs.items():
        image[lba * S:lba * S + len(b)] = b
    return image


if __name__ == "__main__":
    if not 3 <= len(sys.argv) <= 5 or not all(n.isdecimal() for n in sys.argv[3:]):
        sys.exit(__doc__)
    if sys.argv[3:]:
        FICHIERS_MIO, LIBRES = int(sys.argv[3]), sys.argv[4:]
        support.require(8 <= FICHIERS_MIO <= 256, "Volume des fichiers hors limites")
        TOTAL = FICHIERS + (FICHIERS_MIO + 1) * support.MIO // S
    image = composer(Path(sys.argv[1]))
    with open(sys.argv[2], "xb") as f:
        f.write(image)
    print(hashlib.sha256(image).hexdigest(), sys.argv[2])
