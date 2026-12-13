# SPDX-License-Identifier: MIT
"""Disque éphémère du seul modèle USB Q35. Aucun chemin de périphérique en entrée."""
from contextlib import contextmanager
import hashlib
import os
from pathlib import Path
import stat
import struct
import sys
import zlib

from construire_unique import structure, UNIQUE
from lire_amovible import EFI, OCTETS, extraire, exiger

ICI = Path(__file__).resolve().parent
sys.path.insert(0,str(ICI.parent/"diagnostic-5n"))
from support import ESP, PART, S, gpt, guid, notices, volume
from verifier5n import fat_files

NOM = "amovible.raw"


def contenu(pe):
    exiger(len(pe)==37888 and hashlib.sha256(pe).hexdigest()==UNIQUE and structure(pe)==49152,
           "Édition EFI")
    # Conserver les bornes du support passif 5N. Une seule entrée,
    # aucun volume de journal et des GUID déterministes propres au lot.
    total = OCTETS//S
    blocs = gpt(total)
    table = bytearray(blocs[2])
    table[128:] = bytes(len(table)-128)
    table[16:32] = guid("lab7-NOVAOS")
    for pos in (1,total-1):
        entete = blocs[pos]
        blocs[struct.unpack_from("<Q",entete,72)[0]] = table
        entete[56:72] = guid("lab7-disque")
        struct.pack_into("<I",entete,88,zlib.crc32(table))
        entete[16:20] = bytes(4)
        struct.pack_into("<I",entete,16,zlib.crc32(entete[:92]))
    secteurs,_ = volume(ESP,"NOVAOS",pe)
    for k,data in secteurs.items():
        exiger(k not in blocs and ESP <= k and k*S+len(data) <= (ESP+PART)*S,"Étendue ESP")
        blocs[k] = data
    fin = 0
    for k,data in sorted(blocs.items()):
        exiger(len(data)>0 and fin <= k*S < k*S+len(data) <= OCTETS,"Étendue disque")
        fin = k*S+len(data)
    return blocs


def repertoire(d):
    exiger(d.name == "produit" and d.parent.name == "OS-build" and
           d.parents[2].name == "NovaOS" and d.parents[3].name == "OS-build" and
           d.resolve(strict=True)==d and d.is_dir() and not d.stat().st_mode & 0o077,
           "Sortie privée")
    exiger(not any(os.path.lexists(d/n) for n in ("laboratoire.iso","cd","diagnostic.efi")),
           "Sélection incompatible")


@contextmanager
def ouvrir(d,nom,taille):
    repertoire(d)
    exiger(nom in (NOM,"BOOTX64.EFI"),"Nom")
    p = d/nom
    st = p.lstat()
    exiger(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_size==taille and
           st.st_uid==os.getuid() and st.st_dev==d.stat().st_dev and
           (nom!=NOM or stat.S_IMODE(st.st_mode)==0o400),"Fichier ambigu")
    with os.fdopen(os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),"rb") as f:
        exiger(os.path.samestat(st,os.fstat(f.fileno())),"Ouverture")
        yield f
        exiger(os.path.samestat(st,p.lstat()) and p.stat().st_nlink==1 and
               p.stat().st_size==taille and st.st_mtime_ns==p.stat().st_mtime_ns,"Substitution")


def construire(d):
    repertoire(d)
    exiger(not os.path.lexists(d/NOM) and not os.path.lexists(d/"support.json"),"Sortie occupée")
    with ouvrir(d,"BOOTX64.EFI",37888) as f:
        blocs = contenu(f.read())
    # Exclusivité même en cas d'apparition d'un autre fichier après les vérifications.
    with (d/NOM).open("xb") as f:
        f.truncate(OCTETS)
        for k,data in sorted(blocs.items()):
            f.seek(k*S)
            exiger(f.write(data)==len(data),"Écriture incomplète")
        f.flush()
        os.fchmod(f.fileno(),0o400)
    with ouvrir(d,NOM,OCTETS) as f:
        return controler(f)


def controler(f):
    # pread préserve le curseur du descripteur transmis en lecture seule.
    data = os.pread(f.fileno(),OCTETS,0)
    fichiers = extraire(data)
    exiger(fat_files(data,(ESP*S,PART*S),"NOVAOS")==fichiers and
           fichiers["LICENCES.TXT"]==notices(),"Désaccord du lecteur passif")
    pe = fichiers[EFI]
    exiger(structure(pe)==49152 and data.count(pe)==1,"Réextraction")
    exiger(hashlib.sha256(data).hexdigest()=="67150890450aeee2f323102f11b120b69d5ae8ff042437eb98d912bfccc7253f",
           "Disque hors édition")
    return dict(unique=hashlib.sha256(pe).hexdigest(), taille=len(pe), charge=structure(pe),
                notices=hashlib.sha256(fichiers["LICENCES.TXT"]).hexdigest(),
                disque=hashlib.sha256(data).hexdigest(), octets=len(data),
                esp=hashlib.sha256(data[ESP*S:(ESP+PART)*S]).hexdigest())
