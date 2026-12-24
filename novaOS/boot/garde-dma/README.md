# Garde DMA avant ExitBootServices

`nova_garde_pmr.h` et `limine.patch` ajoutent à Limine 10.8.5 l'armement des
régions protégées VT-d (PMR) de toutes les unités, entre `GetMemoryMap` et
`ExitBootServices`. Rien n'est fait si le noyau ne demande pas la garde
(`garde-dma-pmr` dans NovaKernel). Le noyau installe ensuite sa traduction en
refus par défaut, puis seulement rend les PMR.

## Système ordinaire

Le noyau ordinaire fait la même demande en révision 1. Le chargeur suit alors
le seul ordre éprouvé sur le Dynabook (sortie du firmware, cartes coupées,
unités armées), sans repère à l'écran, sans pause et sans arrêt. Rien n'est
écrit avant la sortie du firmware. Tous les bus sont recensés, même sans pont
connu, et seuls les ponts hôte et ISA, dont la commande PCI n'est jamais écrite, sont laissés de côté. Si
une étape échoue (table absente, unité illisible, plage refusée, carte qui garde
son bit), les autres cartes sont coupées, les autres unités armées quand c'est
possible, et le compte rendu porte l'état 3 au lieu de 2 : le noyau pose de toute façon sa propre protection, et
l'indique dans son journal (`protegee_des_le_chargeur`).

`third_party/limine-garde/BOOTX64.EFI` est ce chargeur, construit par
`chargeur.sh archive source`. Deux constructions dans des dossiers différents
donnent le même fichier. `scripts/efi_garde_cd.py` le place dans l'image EFI de
l'ISO. Les binaires officiels de `third_party/limine` ne changent pas.

Il reste une fenêtre entre la sortie du firmware et la coupure des cartes.

## Modes d'essai

Les plages du firmware sont toujours reprogrammées : sur le Dynabook TECRA
A50-J elles sont vides, et poser `PMEN.EPM` seul ne protégerait rien.

La limite basse posée sur une unité propre à l'écran s'arrête sous la plage
réservée (RMRR) de cet écran, et cette unité est armée en dernier. Une unité
partagée avec d'autres périphériques dans cette situation est refusée.

Options pour l'image d'essai, choisies par la ligne de commande et
refusées par tout noyau construit sans `releve-i219`. La cible `prise-i219`
(prise de la carte sans DMA, avec un seul message pour `interruption-i219`) n'accepte que la dernière :

| Option | Effet | Reste ouvert avant le relais du noyau |
|---|---|---|
| aucune | toutes les unités, avant la sortie du firmware | la plage réservée de l'écran |
| `garde-ecran-exempte` | l'unité propre à l'écran n'est pas armée | le DMA de l'affichage |
| `garde-apres-sortie` | en plus, armement juste après la sortie | tous les périphériques, un court instant |
| `garde-cartes-coupees` | sortie du firmware, puis bus mastering coupé (ponts d'abord), puis toutes les unités armées | tous les périphériques, jusqu'à la coupure ; l'écran intégré, jusqu'à l'armement |

Sur le Dynabook, armer avant la sortie fige le firmware dans
`ExitBootServices` (essai du 23/12/2026). `garde-cartes-coupees` a réussi sur
la machine le même jour : c'est le seul ordre accepté par `prise-i219`. La variante `b` de l'imitateur reproduit ce gel sous QEMU.

Les autres options servent à localiser une panne. Elles ne sont pas admises
dans un système livré.

- `nova_releve.h` : relevé affiché avant toute écriture (lecture seule), puis
  un carré par étape. `NOVA_RELEVE_LABO` est réservé au banc QEMU.
- `chargeur.sh archive source` : construction depuis l'archive vérifiée.
- `test_hote.c` : unités simulées (`cc -std=gnu11 -fsanitize=address,undefined`).
- `imitateur/` : premier étage EFI réservé au banc QEMU Q35. Il reproduit le
  comportement VT-d relevé sur le Dynabook. Ne jamais le placer sur une clé.

Le premier essai sur le Dynabook
(22/12/2026) a donné un écran noir, le second un gel dans `ExitBootServices`,
le troisième (23/12/2026) a réussi en lecture seule, le quatrième a pris puis
rendu la carte réseau, le cinquième y a ajouté une seule interruption. Le profil
`lien-i219` lit l'état du câble pendant la prise, sans interruption ni trame.

`trame-i219` envoie ensuite une seule trame de 60 octets, réception arrêtée.
VT-d n'accorde à la carte que deux pages, l'anneau en écriture et la trame en
lecture, à des adresses où ne se trouve ni mémoire ni carte. Le bus mastering
n'est ouvert que pour cet envoi. Tout est ensuite retiré, vidé et vérifié.

`refus-i219` n'accorde que l'anneau. La trame est à une adresse interdite, où ne
se trouve ni mémoire ni carte : VT-d doit refuser sa lecture et le noter. La
carte reste ensuite fermée jusqu'à l'arrêt complet.

`reception-i219` attend au contraire une seule trame du câble, émission arrêtée.
Un seul descripteur est offert, le tampon n'est accordé qu'en écriture et rien
n'est lu avant le retrait des pages. Le contenu est alors jugé sur une copie,
comme une donnée hostile. Tout refus de VT-d laisse la carte fermée jusqu'à
l'arrêt complet.

`ecriture-i219` fait la même réception sans accorder le tampon : VT-d doit
refuser l'écriture et la noter. Une clé ne porte qu'un seul de ces essais.
