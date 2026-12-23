# Protection DMA permanente (PC x86_64)

État : branche de développement, essayée sous QEMU seulement. Aucun essai sur PC.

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
   droit de lecture, d'écriture ou les deux, puis ouvre l'accès. Avant de croire
   une réponse, il vérifie que VT-d n'a rien refusé à la carte.
4. **Fermeture** : carte coupée, domaine retiré, fin des accès confirmée. Les
   pages ne retournent au noyau qu'ensuite. Sans confirmation, elles restent
   bloquées jusqu'au redémarrage.

L'écran intégré garde uniquement la plage que le firmware lui réserve.

## Si VT-d est absent ou inutilisable

NovaOS démarre, mais toutes les cartes PCI trouvées restent coupées : ni disque
ni clé USB. Le journal l'indique (`GARDE DMA absente`). Laisser une carte libre
exposerait toute la mémoire. Une carte qui refuse la coupure arrête alors le
démarrage ; avec VT-d, elle est simplement bloquée. Les ponts hôte et ISA des
puces Intel gardent leur bit câblé et sont ignorés.

## Limites

- Il reste une courte fenêtre entre la sortie du firmware et la coupure.
- Une carte peut encore parler directement à une autre sous le même pont.
- NVMe et SATA n'ont pas de pilote ordinaire : ces disques restent bloqués.
- Une seule interruption de carte est acheminée à la fois.
- Un contrôleur USB limité à 32 bits est refusé.
- Une table DMAR qui désigne une carte par son pont la laisse bloquée.
- Sans VT-d, l'écran intégré est coupé lui aussi. L'effet sur l'image n'est pas
  connu sur un vrai PC.

ARM (QEMU `virt`) garde sa protection existante par virtio-iommu.
