# NovaOS v0.25.0 · Réception autonome de NovaNet sur un même bail OEM

12 décembre 2026 · [English](README.en.md) · [Recette et révisions](reproduire.md) · [Relevé et empreintes](resultats.json)

**Le client a reçu 514 trames complètes pour 513 émissions sur chacun des deux modèles.** La première réception précède toute émission. Deux séries de trois datagrammes arrivent ensuite à compteur TX constant. Chaque famille effectue deux tours des anneaux sur un seul bail, puis rend le lot une seule fois. La perte du lien avec un prêt dû conduit au contraire à la conservation.

## Résultats Q35 à 384 Mio

Chaque ligne a été exécutée séparément sur les profils TGP/I219 et ALX/E2400. Les colonnes TX et RX donnent, par famille, les dépôts, les fins observées puis les soldes du journal. La colonne client compte exclusivement les réceptions complètes. Un second bail se trouve dans le même démarrage que la coupure correspondante.

| Scénario | Lien en Mbit/s | TX | RX | Client RX | TGP | ALX |
|---|---:|---|---|---:|---|---|
| Long, bail 1 | 1 000 | 513/513/513 | 514/514/514 | 514 | Rendu | Rendu |
| Coupure IPC en TX, bail 1 | 1 000 | 26/26/26 | 21/21/21 | 21 | Rendu | Rendu |
| Nouvelle session après coupure TX | 100 | 26/26/26 | 21/21/21 | 21 | Rendu | Rendu |
| Coupure IPC en RX, bail 1 | 1 000 | 26/26/26 | 22/22/22 | 21 | Rendu | Rendu |
| Nouvelle session après coupure RX | 100 | 26/26/26 | 21/21/21 | 21 | Rendu | Rendu |
| Perte avec RX 1 dû | 100 | 0/0/0 | 1/0/0 | 0 | 258 pages retenues | 259 pages retenues |
| **Total par famille** | | **617/617/617** | **600/599/599** | **598** | **5 rendus, 1 conservation** | **5 rendus, 1 conservation** |

Le total distingue deux cas. Un descripteur RX est soldé avant une interruption de copie vers le client. Un autre reste dû faute de fin connue. Les 12 baux des huit démarrages ont préservé le voisin représenté. Sur rendu, le bilan du lot revient à zéro page et zéro table, sans index, contexte ni route. Sur dette, cinq tables et l’index (6, 86) restent réservés avec le contexte et la route. Le dernier rang de la file d’invalidation est 2 sur dette, 5 après le premier retrait réussi et 10 après le second. Les commandes et retours de cette file sont modélisés.

## Trajet exécuté

Le profil privé `ethernet-oem-autonome-ram` utilise Q35 x86_64, un vCPU et aucune interface externe. Le pilote Ring 3 héberge le service NovaNet, PID 1. Le client PID 4 utilise le vrai Endpoint et les IPC du noyau. La négociation, les relectures de configuration, le port pris, le reçu privé, le dépôt, la détention, les pages et le journal restent liés au même lot. Chaque sens garde au plus un encours. La sélection du profil par le superviseur conserve les adresses et le filtre OEM. Le courtier vérifie les cases, les longueurs et les statuts de famille. L’avis seul ne solde rien.

- Dans NovaDrivers, `Port::disponible_rx_oem` et le prêt RX permettent de progresser indépendamment de la récolte TX. L’acteur emprunte les mêmes opérations PORTAL pour les deux origines de trame.
- Dans NovaNet, `servir_autonome`, `reception_seule` et `client_autonome` relient RX, restitution au service, statistiques et clôture. Un client doit achever la copie avant la restitution applicative.
- Le pair déclenche ses offres indépendamment des réponses aux TX. Dans le noyau, la progression attendue reste rattachée au titulaire et au rang RX. Une arrivée différée est injectée seulement une fois le blocage réel constaté. Le superviseur sort de la garde de l’ordonnanceur, vérifie le lien et fait écrire le descripteur par le contrôleur RAM. Le dépôt traite l’avis. L’identité, le fil et son attente sont revalidés avant la remise. Aucune attente IPC sous `UNITES`.
- Les commandes, causes, autorités et observations du contrôleur restent représentées. Les processus, l’ordonnancement, PORTAL, RECEIVE et les copies sont exécutés dans l’invité. Le pair n’utilise aucun réseau extérieur. Le lecteur hors ligne n’intervient dans aucune décision du courtier.

## Longueurs, rangs et épuisement

Le client accepte sept datagrammes UDP/IPv4 du pair, port 43 000 vers 42 001. Les longueurs suivantes comprennent les en-têtes Ethernet et excluent le FCS. La première offre utilise l’adresse connue du laboratoire avant DHCP. Le dialogue de pile couvre ensuite ARP, IPv4, IPv6/NDP, DHCPv4/v6, DNS A/AAAA, UDP et TCP, puis des échos UDP prolongent les échanges jusqu’au rang TX 513.

| RX | TX déjà déposés | Octets | Observation |
|---|---:|---|---|
| 1 | 0 | 1 514 | Première offre disponible. La seconde est refusée sans écraser la première. |
| 22, 23, 24 | 26 | 97, 96, 95 | Nouvelle présentation de la seconde offre après blocage du fil 2, passage à prêt, message reçu puis deux arrivées. |
| 26, 27, 28 | 27 | 191, 192, 193 | Trois arrivées successives à la seconde frontière de copie. |

La place unique du pair et l’encours unique par sens sont des limites du profil. Le refus sur pression est explicite et le pair doit représenter son offre. Le cas différé est ordonné par le banc. Il mesure une progression lors d’une attente réelle, sans établir de latence ou d’ordonnancement matériel. Chaque long dialogue donne 45 948 octets TX, 47 958 octets RX, 707 et 729 fragments de données, 1 027 avis envoyés et reçus, un réveil depuis une attente et huit crédits disponibles à la clôture. L’égalité observée entre nombre d’avis et de fins dans cette série ne définit aucune règle générale.

| Rangs absolus TX et RX | Cases dans chaque anneau | Longueurs TX | Longueurs RX |
|---|---|---|---|
| 255, 256, 257 | 254, 255, 0 | 95, 96, 97 | 104, 95, 96 |
| 511, 512, 513 | 254, 255, 0 | 95, 96, 97 | 104, 95, 96 |

Le rang RX 514 utilise la case 1. Dans les deux sens, une demande d’avis au rang 1 puis au rang 257 est refusée lorsque les rangs 257 et 513 réoccupent la case zéro. Le rang absolu relève du suivi privilégié. Une même image de descripteur ne certifie pas l’origine d’une fin physique. Les descripteurs TGP font 16 octets. ALX distingue le RFD de 8 octets des TPD et RRD de 16 octets. Les lecteurs rapprochent rangs, contenus, statut, géométrie, FCS du profil, avis, copies et soldes.

**Correction du contrôle de bord.** Le contrôle initial de `abe19e27` supposait que toute la queue d’une case contenait encore la sentinelle initiale. À la réutilisation, une trame plus courte laisse légitimement une partie de la précédente. Le profil autonome vérifie la sentinelle au premier tour puis compare le suffixe jusqu’à l’octet 2 047 à l’image prise avant chaque dépôt. Deux images de 2 048 octets avec deux rangs de huit octets représentent 4 112 octets de suivi. La régression `queue_apres_reemploi_plus_court` vérifie le réemploi et une corruption de queue. Les témoins courts gardent leur contrôle initial.

## Ruptures IPC et dette

`OEMSVC02` transporte au plus 96 octets utiles par message de 128 octets. L’en-tête privé contrôle clé, position, longueur totale, incarnation et époque. Une trame de 1 514 octets nécessite 16 fragments. Le client refuse 1 515 avant envoi et le service vérifie le refus de cette taille en entrée. Les suites hôtes couvrent les multiples de 96 et leurs deux voisins dans la plage 60 à 1 514. Il s’agit du découpage IPC. Aucune fragmentation IP n’est qualifiée ici.

- **TX.** Le signal de test `CUT1` remplace le deuxième fragment d’une découverte DHCP de 342 octets. Seuls 96 octets sont passés. Aucun descripteur TX 27. Le bilan reste à 26 TX et 21 RX, avec 38 et 48 fragments de données.
- **RX.** Le descripteur RX 22 de 97 octets est déjà soldé. Après le premier fragment, la coupure laisse le service à 22 entrées pour 21 restitutions applicatives et le client à 21 trames complètes. Aucune remise partielle. L’emplacement est tenu jusqu’à la fermeture. Le bilan des fragments est 37 et 49.
- **Nouvelle session.** Les deux coupures sont des injections explicites du protocole privé. Après clôture, perte et retour du lien, rendu certain et collecte, les PID passent de 1/4 à 5/8. Incarnation et époque passent de 1 à 2. Le titre SEND passe de `4611686018427387905` à `4611686018427387911`. Une nouvelle autorisation après négociation à 100 Mbit/s permet 26 TX et 21 RX, 37 et 48 fragments. Les anciennes demandes sont refusées. Aucune reprise en place ni mort réelle entre fragments n’est revendiquée.
- **Absence de trame.** Un autre scénario coupe le lien pendant RECEIVE, sans TX et avec un prêt RX. Une attente annulée, aucun bit à purger, aucun avis ni solde RX. Le lot reste conservé et sa réadmission échoue.

## Portée de sortie

Le profil de laboratoire couvre la réception sollicitée par le client sans émission locale, les pressions et les coupures ordonnées. Les essais ne couvrent ni une file générale à plusieurs encours, ni les arrivées concurrentes d’une carte physique, ni un débit utile mesuré. Les résultats [NET4](../v025-net4/README.md), [des rangs OEM](../v025-rangs-oem/README.md) et [des fenêtres tardives](../v025-tardif/README.md) conservent leurs révisions et leur portée.

Pour la suite logicielle, relier la progression aux observations disponibles sur le transport natif, au routage IRQ et aux preuves de repos et de drainage sous autorité admise. Une arrivée après fin ancienne ne peut être attribuée sur la seule égalité des bits. Le cas MSI historique 3/4 reste indéterminé. Les preuves de démarrage, d’exclusivité, de garde continue, la liaison authentifiée des identités et la non-interférence avec NVMe sur Dynabook et SATA sur MSI nécessitent des pièces applicables aux plateformes. Les canaris de ces démarrages sont VirtIO-blk. La v0.25.0 reste ouverte, le mandat physique 3 non engagé.
