# Protection DMA permanente (PC x86_64)

État : version 0.25.3, essayée sous QEMU et sur deux PC. Le 24 décembre
2026, deux essais de la clé diagnostic ont figé pendant la pose. Le troisième,
après correction, a réussi : quatre unités VT-d actives, journal écrit et relu
sur la clé USB. Le même jour, le noyau ordinaire a démarré jusqu'à son invite sur
ce PC, et la clé diagnostic a réussi sur un second PC (deux unités VT-d).
Le 25 décembre, le noyau 0.25.3 a de nouveau démarré sur le premier PC, sans
accès refusé. Le noyau ordinaire n'a pas été essayé sur le second. Les accès d'une
carte hostile ou branchée à chaud n'ont été essayés que sous QEMU.

Une carte (réseau, USB, disque, carte branchée à chaud) peut lire et écrire la
mémoire sans passer par le processeur. NovaOS l'interdit par défaut à chaque
démarrage et n'ouvre à une carte que les pages utiles à son pilote.

## Déroulement

1. **Chargeur**, juste après la sortie du firmware : les ponts puis les cartes
   perdent l'accès direct à la mémoire, et les unités VT-d interdisent toute la
   mémoire vive. [Garde DMA](../boot/garde-dma/README.md)
2. **Noyau**, avant l'ordonnanceur et les autres processeurs : lecture de la
   table DMAR, coupure des cartes, puis racine NovaOS vide sur toutes les
   unités. Les interruptions envoyées par les cartes sont aussi refusées. Juste
   avant, le noyau masque toutes les entrées de l'IOAPIC (voir plus bas).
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
exposerait toute la mémoire. Une carte ou un pont qui refuse la coupure arrête
alors le démarrage ; avec VT-d, ils sont simplement bloqués.

## Ponts et ports Thunderbolt

Pendant la pose, le noyau ne lit que le bus 0. Il y coupe tous les ponts, ce qui
arrête tout leur aval, même une carte branchée plus tard. Une carte derrière un
pont n'est lue et coupée elle-même que si un pilote la demande, une fois VT-d en
place : seuls les ponts de son chemin sont alors rouverts. Sans VT-d, seuls les
bus qu'aucun pont n'annonce sont lus en plus.

Les ponts rouverts pour une carte le restent ensuite. Leurs autres cartes sont
toujours refusées par VT-d. Le relevé de la clé diagnostic s'arrête aussi au
bus 0 : les cartes derrière un pont y figurent d'après le seul firmware.

Avec VT-d, chaque unité reçoit une racine vide pour les 256 bus. Une carte
branchée à chaud derrière un port Thunderbolt est donc refusée, même si son pont
ignore la coupure. Si la table DMAR n'a pas d'unité « toutes les autres
fonctions », elle doit nommer chaque carte et chaque pont du bus 0. Dans ce seul
cas, les bus qu'aucun pont n'annonce sont lus aussi. Une carte sans unité fait
refuser la table. Le journal nomme les ports que chaque unité couvre.

## Pont hôte et pont LPC/eSPI

NovaOS n'écrit jamais la commande PCI du pont hôte (classe 0600) ni du pont
LPC/eSPI (classe 0601) du bus 0. Le second relie le PC à son microcontrôleur
interne. Aucun des deux ne reçoit de titre : VT-d refuse leurs accès, comme ceux
de toute carte, car ils relèvent de l'unité qui couvre les autres fonctions PCI.
Le chargeur exempte aussi ces classes sur un autre bus.

Le 24 décembre 2026, un essai sur le Dynabook s'est figé pendant la pose de la
protection. Un second essai, le même jour, a situé le gel ailleurs : la première
lecture du bus 01, derrière un port Thunderbolt, presque aussitôt après la sortie
du firmware. La cause matérielle n'est pas prouvée. Sans cette lecture, le
troisième essai ne s'est pas figé.

La clé diagnostic affiche chaque étape de la pose avant de l'exécuter. Après un
gel, la ligne « -- », si elle porte un texte, donne la lecture en cours. Sinon,
c'est la ligne au plus grand numéro. Après un arrêt, la cause suit cette ligne.

## Horloge et clavier du noyau ordinaire

Sur le Dynabook, l'ancienne horloge du PC (PIT, reliée au PIC) ne livre aucune
interruption. Le noyau ordinaire l'attendait et n'aurait pas pu y démarrer. Il
utilise maintenant l'horloge de chaque processeur (LAPIC), mesurée au démarrage,
avec cinq essais au plus. Le clavier est aussi relevé à chaque tic. Le 24 décembre
2026, ce noyau a démarré sur le Dynabook et son clavier a répondu.

L'option `etapes-ecran` affiche les étapes du démarrage ordinaire et un bilan.
Elle sert aux essais sur PC : elle peut montrer des adresses du noyau et ne doit
pas être livrée.

## Entrées de l'IOAPIC

L'IOAPIC transforme les lignes d'interruption du PC en messages. NovaOS ne s'en
sert pas. Un firmware peut pourtant y laisser une entrée ouverte : sur un MSI
GE62, VT-d a refusé plus de cent messages venus de cette puce pendant le
démarrage. Leur origine probable est l'ancienne horloge, à
travers le PIC, sur l'entrée 0.

Avant la pose, le noyau lit la table MADT, relève chaque entrée de chaque IOAPIC,
la masque puis la relit. Il ne change que le bit de masquage. VT-d refuse toujours
l'ancien format : une entrée qui resterait ouverte n'atteindrait aucun processeur
par ce chemin. Un échec est donc signalé (`GARDE DMA IOAPIC`) sans arrêter le PC.
Seules les adresses `fec00000` à `fecfffff` sont acceptées, dans la limite de 32
puces. Sans VT-d, ce masquage n'a pas lieu.

La clé diagnostic affiche, pour chaque IOAPIC, le nombre d'entrées ouvertes avant,
après et au moment de l'affichage, puis le détail des douze premières. Le 24
décembre 2026, ce masquage a fermé la seule entrée ouverte sur le MSI GE62, et
VT-d n'y a plus rien refusé. Les échecs de masquage n'ont été vus que sous QEMU.

## Limites

- Il reste une courte fenêtre entre la sortie du firmware et la coupure.
- Une carte peut encore parler directement à une autre sous le même pont.
- Une carte hostile qui sature le journal des refus peut faire refuser l'écriture
  sur la clé USB. Elle n'obtient aucun accès pour autant.
- NVMe et SATA n'ont pas de pilote ordinaire : ces disques restent bloqués.
- Deux cartes ne partagent jamais la même route d'interruption. Au-delà de 255
  routes sur une unité VT-d, une carte de plus est refusée.
- Un contrôleur USB limité à 32 bits est refusé.
- Une unité VT-d qui ne sait pas confirmer la fin des accès est refusée : même
  effet que sans VT-d.
- Un écran sans plage réservée par le firmware reste fermé (`ecrans=0`).
- Une clé USB qui refuse de vider son cache est admise, mais l'écran signale que
  la durabilité n'est pas prouvée.
- La clé est reconnue par son port, sa taille et ses partitions, pas par
  l'identifiant unique de sa partition.
- Le chargeur lit et coupe encore une par une les cartes déjà présentes derrière
  les ponts, juste après la sortie du firmware. Démarrer avec un appareil
  Thunderbolt branché n'a pas été essayé sur un vrai PC.
- Une carte placée sous un autre bus racine que le bus 0 est refusée.
- Sans VT-d, ou sans unité « toutes les autres fonctions », un pont qui annonce trop de bus peut masquer un autre bus racine au
  noyau. Ses cartes ne sont alors coupées que par le chargeur.
- Une table DMAR qui désigne une carte par son pont la laisse bloquée.
- Sans VT-d, rien ne borne le pont hôte ni le pont LPC/eSPI, laissés tels quels.
- Sans VT-d, l'écran intégré est coupé lui aussi. L'effet sur l'image n'est pas
  connu sur un vrai PC.

ARM (QEMU `virt`) garde sa protection existante par virtio-iommu.
