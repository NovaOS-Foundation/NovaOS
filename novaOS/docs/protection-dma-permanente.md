# Protection DMA permanente (PC x86_64)

État : branche de développement, essayée sous QEMU. Un essai sur PC, le 24 décembre
2026, non réussi : gel pendant la pose.

Une carte (réseau, USB, disque, carte branchée à chaud) peut lire et écrire la
mémoire sans passer par le processeur. NovaOS l'interdit par défaut à chaque
démarrage et n'ouvre à une carte que les pages utiles à son pilote.

## Déroulement

1. **Chargeur**, juste après la sortie du firmware : les ponts puis les cartes
   perdent l'accès direct à la mémoire, et les unités VT-d interdisent toute la
   mémoire vive. [Garde DMA](../boot/garde-dma/README.md)
2. **Noyau**, avant l'ordonnanceur et les autres processeurs : lecture de la
   table DMAR, coupure des cartes, puis racine NovaOS vide sur toutes les
   unités. Les interruptions envoyées par les cartes sont aussi refusées.
3. **Pilote** : il prend le domaine de sa seule carte, y pose ses pages avec un
   droit de lecture, d'écriture ou les deux. Le pilote USB pose tout avant
   d'ouvrir l'accès ; le disque pose et retire ses pages domaine ouvert, une
   requête à la fois. Avant de croire une réponse, le pilote vérifie que VT-d
   n'a rien refusé à la carte. Chaque refus reste attribué à la bonne carte.
4. **Fermeture** : le domaine est retiré même si la carte garde le bus, ne
   répond plus ou a disparu. Les pages ne retournent au noyau qu'une fois la
   carte coupée et la fin des accès confirmée. Sinon elles restent bloquées, et
   la carte fermée, jusqu'au redémarrage. Seule exception : si une requête du
   disque tarde, il garde l'accès à ses propres pages, réservées, jusqu'à la
   reprise.

Concernés : le profil ordinaire et la clé diagnostic `--journal-usb`. Les profils
d'essai I219 gardent leur propre protection.

L'écran intégré garde uniquement la plage que le firmware lui réserve.

## Si VT-d est absent ou inutilisable

NovaOS démarre, mais toutes les cartes PCI trouvées restent coupées : ni disque
ni clé USB. Les ponts sont coupés aussi. Le journal l'indique
(`GARDE DMA absente`). Laisser une carte libre
exposerait toute la mémoire. Une carte qui refuse la coupure arrête alors le
démarrage ; avec VT-d, elle est simplement bloquée.

## Pont hôte et pont LPC/eSPI

NovaOS n'écrit jamais la commande PCI du pont hôte (classe 0600) ni du pont
LPC/eSPI (classe 0601) du bus 0. Le second relie le PC à son microcontrôleur
interne. Aucun des deux ne reçoit de titre : VT-d refuse leurs accès, comme ceux
de toute carte, car ils relèvent de l'unité qui couvre les autres fonctions PCI.
La même classe annoncée sur un autre bus n'est pas exemptée par le noyau.

Le 24 décembre 2026, un essai sur le Dynabook s'est figé pendant la pose de la
protection. Cette écriture était prévue à ce moment, et aucune version essayée
avant sur ce PC ne la faisait. Le lien avec le gel n'est pas prouvé.

La clé diagnostic affiche chaque étape de la pose avant de l'exécuter. Après un
gel, la ligne « -- », si elle porte un texte, donne la lecture en cours. Sinon,
c'est la ligne au plus grand numéro. Après un arrêt, la cause suit cette ligne.

## Limites

- Il reste une courte fenêtre entre la sortie du firmware et la coupure.
- Une carte peut encore parler directement à une autre sous le même pont.
- Une carte hostile qui sature le journal des refus peut faire refuser l'écriture
  sur la clé USB. Elle n'obtient aucun accès pour autant.
- NVMe et SATA n'ont pas de pilote ordinaire : ces disques restent bloqués.
- Une seule interruption de carte est acheminée à la fois.
- Un contrôleur USB limité à 32 bits est refusé.
- Une unité VT-d qui ne sait pas confirmer la fin des accès est refusée : même
  effet que sans VT-d.
- Un écran sans plage réservée par le firmware reste fermé (`ecrans=0`).
- Une clé USB qui refuse de vider son cache est admise, mais l'écran signale que
  la durabilité n'est pas prouvée.
- La clé est reconnue par son port, sa taille et ses partitions, pas par
  l'identifiant unique de sa partition.
- Une table DMAR qui désigne une carte par son pont la laisse bloquée.
- Sans VT-d, rien ne borne le pont hôte ni le pont LPC/eSPI, laissés tels quels.
- Sans VT-d, l'écran intégré est coupé lui aussi. L'effet sur l'image n'est pas
  connu sur un vrai PC.

ARM (QEMU `virt`) garde sa protection existante par virtio-iommu.
