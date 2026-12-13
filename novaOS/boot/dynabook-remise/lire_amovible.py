# SPDX-License-Identifier: MIT
"""Contre-lecture indépendante, uniquement pour le profil brut Q35 du lot 7."""
from hashlib import sha256
import struct
import uuid
import zlib

SECTEUR = 512
OCTETS = 68 << 20
EFI = "EFI/BOOT/BOOTX64.EFI"
FICHIERS = {
    EFI: (37888, "6adc8ad9fd10c121cea8777977a5e41490bf75464f22e529836e33131dd97b8b"),
    "LICENCES.TXT": (278433, "cb3cccc75709db3704a1e401a96c4243d142d3afb77b220f4faad2703df156a3")
}


def exiger(condition, motif):
    if not condition:
        raise ValueError(motif)


def tables(data):
    s = SECTEUR
    exiger(len(data) == OCTETS, "Capacité")
    total = len(data)//s
    exiger(data[:446] == bytes(446) and data[446:458] == bytes.fromhex("00000200eeffffff01000000")
           and int.from_bytes(data[458:462],"little") == total-1 and data[462:s] == bytes(48)+b"\x55\xaa",
           "MBR protecteur")
    versions = []
    for ici, autre, rang in ((1,total-1,2),(total-1,1,total-33)):
        e = bytearray(data[ici*s:(ici+1)*s])
        sig, rev, n, crc, reserve, lba, miroir, bas, haut, uid, pos, nb, pas, somme = \
            struct.unpack_from("<8sIIIIQQQQ16sQIII",e)
        e[16:20] = bytes(4)
        exiger((sig,rev,n,reserve,lba,miroir,bas,haut,pos,nb,pas) ==
               (b"EFI PART",65536,92,0,ici,autre,34,total-34,rang,128,128)
               and uuid.UUID(bytes_le=uid) == uuid.UUID("ac49e907-7145-55bf-87fd-97feb396a878")
               and not any(e[n:]) and crc == zlib.crc32(e[:n]),"En-tête GPT")
        table = data[pos*s:pos*s+nb*pas]
        exiger(zlib.crc32(table) == somme,"CRC GPT")
        versions.append(table)
    table, seconde = versions
    exiger(table == seconde and not any(table[128:]),"Miroir ou autre partition")
    typ, uid, debut, fin, attributs, nom = struct.unpack_from("<16s16sQQQ72s",table)
    exiger(uuid.UUID(bytes_le=typ) == uuid.UUID("c12a7328-f81f-11d2-ba4b-00a0c93ec93b") and
           uuid.UUID(bytes_le=uid) == uuid.UUID("28a2294a-a4ad-57f2-8d41-465152152291") and
           (debut,fin,attributs) == (2048,69631,0) and
           nom == "NOVAOS".encode("utf-16le").ljust(72,b"\0"),"ESP")
    return debut,fin+1


def extraire(data):
    """Lire les chemins courts exacts, la chaîne de chacun et tous les octets libres."""
    s = SECTEUR
    debut, fin = tables(data)
    def secteur(i):
        return data[(debut+i)*s:(debut+i+1)*s]
    def vide(a,b):
        exiger(0 <= a <= b <= len(data) and data.count(0,a,b) == b-a,"Espace libre")
    b = secteur(0)
    exiger(b == secteur(6) and b[:11]==b"\xeb\x58\x90NOVAOS  " and
           struct.unpack_from("<HBHBHHBHHHIIIHHIHH",b,11) ==
           (s,1,32,2,0,0,248,0,63,255,debut,fin-debut,520,0,0,2,1,6)
           and not any(b[52:64]) and b[64:67]==b"\x80\x00\x29" and
           int.from_bytes(b[67:71],"little")==zlib.crc32(b"NOVAOS     ") and
           b[71:90]==b"NOVAOS     FAT32   " and not any(b[90:510]) and b[510:]==b"\x55\xaa",
           "BPB FAT32")
    depart = 32+2*520
    capacite = fin-debut-depart
    exiger(65525 <= capacite <= s*520//4-2,"Taille FAT32")
    fat = data[(debut+32)*s:(debut+32+520)*s]
    exiger(fat == data[(debut+552)*s:(debut+depart)*s] and
           struct.unpack_from("<II",fat) == (0xffffff8,0xfffffff),"Miroirs FAT")
    def lire(cluster):
        return struct.unpack_from("<I",fat,cluster*4)[0]
    def position(cluster):
        return (debut+depart+cluster-2)*s
    suivant = 2
    def chaine(premier,taille):
        nonlocal suivant
        n = (taille+s-1)//s
        exiger(premier == suivant and n and premier+n <= capacite+2,"Affectation FAT")
        for i in range(premier,premier+n):
            exiger(lire(i) == (i+1 if i+1 < premier+n else 0xfffffff),"Chaîne FAT")
        suivant += n
        pos = position(premier)
        vide(pos+taille,position(suivant))
        return bytes(data[pos:pos+taille])
    def entree(rep,i,nom,dossier=True,fichier=None):
        ligne = rep[32*i:32*i+32]
        taille = 0 if dossier else FICHIERS[fichier][0]
        exiger(ligne[:11] == nom and ligne[11] == (16 if dossier else 32) and
               ligne[12:20] == bytes(4)+b"!\0!\0" and ligne[22:26]==b"\0\0!\0" and
               int.from_bytes(ligne[28:],"little")==taille,"Entrée FAT")
        return (int.from_bytes(ligne[20:22],"little")<<16) | int.from_bytes(ligne[26:28],"little")
    racine = chaine(2,s)
    exiger(racine[:32]==b"NOVAOS     \x08"+bytes(20),"Label")
    rep = racine
    parent = 0
    for i,nom in ((1,b"EFI        "),(2,b"BOOT       ")):
        cluster = entree(rep,i,nom)
        rep = chaine(cluster,s)
        exiger(entree(rep,0,b".          ")==cluster and entree(rep,1,b"..         ")==parent,
               "Filiation")
        parent = cluster
        exiger(not any(rep[96:]),"Autre entrée")
    exiger(not any(racine[96:]),"Autre entrée")
    fichiers = {}
    for rep,i,nom,chemin in ((rep,2,b"BOOTX64 EFI",EFI),(racine,2,b"LICENCESTXT","LICENCES.TXT")):
        n,attendu = FICHIERS[chemin]
        contenu = chaine(entree(rep,i,nom,False,chemin),n)
        exiger(sha256(contenu).hexdigest()==attendu,chemin)
        fichiers[chemin] = contenu
    exiger(not any(fat[4*suivant:]),"Chaîne orpheline")
    info = secteur(1)
    exiger(info == secteur(7) and info[:4]==b"RRaA" and not any(info[4:484]) and
           info[484:488]==b"rrAa" and struct.unpack_from("<II",info,488)==(capacite+2-suivant,suivant)
           and info[496:]==bytes(14)+b"\x55\xaa","FSInfo")
    for a,b in ((34,debut),(debut+2,debut+6),(debut+8,debut+32)):
        vide(a*s,b*s)
    vide(position(suivant),len(data)-33*s)
    return fichiers
