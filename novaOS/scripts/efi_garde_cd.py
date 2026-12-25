"""Remplacer un chargeur EFI dans une copie de l'image FAT12 officielle vérifiée."""
from pathlib import Path
import struct
import sys


def remplacer(image, chargeur, nom=b"BOOTX64 EFI"):
    # Géométrie de l'image Limine contrôlée par SHA256SUMS dans iso.sh.
    secteur, spc, reserves, copies, entrees, total, _, secteurs_fat = struct.unpack_from("<HBHBHHBH", image, 11)
    if (secteur, spc, copies) != (512, 2, 2) or total * secteur != len(image) or not chargeur:
        raise ValueError("géométrie FAT12 inattendue ou chargeur vide")
    debut, taille_fat, taille = reserves * secteur, secteurs_fat * secteur, secteur * spc
    racine = debut + copies * taille_fat
    donnees = racine + entrees * 32
    fin = 2 + (len(image) - donnees) // taille
    fat = bytearray(image[debut:debut + taille_fat])

    def lire(n):
        return struct.unpack_from("<H", fat, n * 3 // 2)[0] >> 4 * (n & 1) & 0xfff

    def ecrire(n, v):
        mot, d = struct.unpack_from("<H", fat, n * 3 // 2)[0], 4 * (n & 1)
        struct.pack_into("<H", fat, n * 3 // 2, mot & ~(0xfff << d) | v << d)

    def chercher(ou, longueur, quoi):
        for p in range(ou, ou + longueur, 32):
            if image[p:p + 11] == quoi:
                return p
        raise ValueError(f"entrée absente : {quoi!r}")

    ou, longueur = racine, entrees * 32
    for dossier in (b"EFI        ", b"BOOT       "):
        p = chercher(ou, longueur, dossier)
        ou, longueur = donnees + (struct.unpack_from("<H", image, p + 26)[0] - 2) * taille, taille
    entree = chercher(ou, longueur, nom)
    n = struct.unpack_from("<H", image, entree + 26)[0]
    while 2 <= n < fin:
        suivant = lire(n)
        ecrire(n, 0)
        n = suivant
    if n < 0xff8:
        raise ValueError("chaîne FAT12 rompue")
    # D'un seul tenant : l'empreinte de configuration est ensuite inscrite
    # dans l'image brute, elle ne doit pas être coupée entre deux morceaux.
    besoin = -(-len(chargeur) // taille)
    for tete in range(2, fin - besoin + 1):
        if not any(lire(n) for n in range(tete, tete + besoin)):
            break
    else:
        raise ValueError("image EFI pleine")
    for n in range(tete, tete + besoin):
        ecrire(n, n + 1 if n + 1 < tete + besoin else 0xfff)
    at = donnees + (tete - 2) * taille
    image[at:at + besoin * taille] = chargeur.ljust(besoin * taille, b"\0")
    for i in range(copies):
        image[debut + i * taille_fat:debut + (i + 1) * taille_fat] = fat
    struct.pack_into("<HI", image, entree + 26, tete, len(chargeur))


if __name__ == "__main__":
    source, chargeur, sortie = map(Path, sys.argv[1:4])
    nom = sys.argv[4].encode("ascii") if len(sys.argv) > 4 else b"BOOTX64 EFI"
    contenu = bytearray(source.read_bytes())
    remplacer(contenu, chargeur.read_bytes(), nom)
    sortie.write_bytes(contenu)
