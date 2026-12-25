# Chargeur ARM : carte mémoire complète

Limine 10.8.5 compte les zones de mémoire, puis réserve la place de leur copie.
Cette réserve peut couper une zone en deux ou en trois : la copie perd alors ses
dernières entrées et la fin de la RAM n'est pas visible du noyau, qui refuse de
démarrer. Sur `-cpu max`, environ un démarrage sur deux était touché.

`limine.patch` réserve d'abord la taille maximale admise, puis compte les zones
et contrôle ce nombre. C'est le correctif qualifié pour le
[profil de lancement de la v0.24.0](../../docs/limine-passage-relais-qemu-v0.24.0.md),
désormais employé par l'image ARM ordinaire.

`third_party/limine-arm/BOOTAA64.EFI` est ce chargeur, construit par
`chargeur.sh archive dossier-neuf` depuis l'archive amont vérifiée. Deux
constructions dans des dossiers différents donnent le même fichier (clang/LLVM 23.1.7,
LLD 23.1.1 fourni avec Rust stable). `scripts/iso.sh` contrôle son empreinte et le
place dans l'ISO sous le nom `LIMINE.EFI`, derrière le relais BootID. Les binaires
officiels de `third_party/limine` ne changent pas.
[Licence](../../licenses/limine-bootloader.txt)

## Point ouvert sur x86_64

Le chargeur x86_64 (`third_party/limine-garde`) contient le même code amont et
n'est pas corrigé. Aucun blocage n'y a été observé. Le corriger change l'image des
PC : à traiter avec le prochain essai sur machine physique.
