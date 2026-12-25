# Ethernet v0.25.0 · lot 2 · 10 décembre 2026

[English](README.en.md) · [Reproduction](reproduire.md) · [Audit et proposition](../../audit-architecture-030/README.md)

**Résultat.** Sur chacune des deux ISA, une station qui exécute les modules NovaNet, un pilote isolé et un pair échangent réellement des trames par IPC. Les deux profils terminent. Le pair est un processus du même invité. La carte, les anneaux en mémoire, les états de lien et les causes IRQ sont représentés en logiciel. Aucun échange sur câble, accès BAR, DMA ou interruption de carte dans ce dialogue. A8 fermé, v0.25.0 ouverte.

## Périmètre mesuré

Les identités complètes figurent dans [direct.json](direct.json), [net2.json](net2.json) et [legacy.json](legacy.json). Six démarrages neufs, un par combinaison profil de construction et ISA. La pointe de revue ajoute les rapports. Les mesures restent attachées aux sources techniques.

- Base NovaOS 3803e0fa, Kernel 84d23581 et Drivers a2e6093b. Seuls ces deux verrous fournisseurs évoluent. NovaNet 2ec802c3eac30bafda509eaa32a383b2714567de reste identique.
- NovaKernel 305d94e8 puis 2c0514f9728c33ad496d31cd902027ce5a7c259c. Le profil de laboratoire `ethernet-net2-ram` du témoin de processus crée trois espaces distincts par génération, distribue les extrémités IPC directionnelles et suit les sorties. Pas de nouveau sélecteur. Les cadres retenus du témoin précédent restent exclus des espaces lancés.
- NovaDrivers e947bc16119084809d6d51dbcbb82fbca7d7943e. Le port du pilote accepte le décodeur du banc sous configuration privée avant la première soumission. Le changement de ce choix en cours de bail est refusé. L'adressage et les échanges autorisés sont ceux du banc. Ce décodeur ne définit aucune politique Live.
- NovaOS f14662eb mesure le raccord direct avec encodage UDP. Le candidat technique 52ee1d16 ajoute notamment le cache voisin NovaNet, la session UDP, le contrôle après sortie et les mesures avec espace de journal préparé. Le profil historique reconstruit sur cette même révision sans `--net2` est le troisième témoin.

## Parcours effectivement exécuté

Voir [station](../../../tests/ethernet_pci/net2/pile.rs), [pair](../../../tests/ethernet_pci/net2/pair.rs), [pilote et IPC](../../../tests/ethernet_pci/net2/ipc.rs). Trois instances du même exécutable par profil, PIDs 19–21 pour TGP g10 et 22–24 pour ALX g11. Station → pilote → pair, puis trajet inverse. Un échange à la fois, messages de 128 octets dont 120 de données par fragment, contrôle de génération, séquence, longueur et position. Le pair traite les requêtes et représente le retour DD Intel ou le consommateur ALX et les retours RX. Le pilote fabrique la cause IRQ du modèle, exerce le décodeur du port, vérifie le crédit puis restitue le prêt RX. Les acquittements d'installation et l'état de lien sont simulés. Le noyau assure IPC et séparation. Son courtier matériel PORTAL ne porte pas ces trames variables.

Les modules verrouillés tournent dans la station et le pair. Le banc orchestre les rôles et fixe les adresses à valider. Les services complets de configuration automatique, les applications par sockets publiques, les routes générales, le basculement de lien et un pair extérieur indépendant restent à exercer.

| Parcours | Résultat dans chaque couple profil / ISA | Limite |
|---|---|---|
| IPv4 | ARP résolu, voisin vérifié, écho ICMP associé, doublon ignoré | Segment local |
| IPv6 | NDP et écho ICMPv6 avec les mêmes contrôles | Pas de routage ni de qualification SLAAC |
| DHCP | Discover, Offer, Request, ACK et Solicit, Advertise, Request, Reply. Transaction erronée refusée, adresse et serveur comparés | Pas de renouvellement long |
| DNS | nova.test, A sur IPv4, AAAA sur IPv6, réponse et TTL 60 vérifiés, mauvais identifiant refusé | Serveur du banc |
| UDP | Session NovaNet à une place, perte volontaire puis écho de reprise dans les deux familles | Perte de livraison malgré crédit TX, lien représenté stable |
| TCP | Flux borné à 512, premier SYN ignoré, une retransmission, écho exact de 11 octets et fermeture dans chaque famille | Temps logique, expiration finale avancée par le banc |

Le [lecteur](../../../tests/vtd_natif/lire_net2.py) compare chaque octet aux trois étapes des 46 trames fonctionnelles et d'amorçage (26 TX, 20 RX). La [référence Python](../../../tests/vtd_natif/fil_net2.py) recalcule séparément ordre, contenu et sommes. Station et pair partagent des codecs. L'indépendance du calcul Python ne rend pas les déclarations des processus inviolables. Deux pertes UDP, deux SYN sans retour et deux ACK terminaux expliquent la différence des comptes.

Chaque profil ajoute 384 paires de charge. Total par profil et ISA sur le candidat **410 TX, 404 RX**, 71 434 et 71 066 octets hors FCS. Les anneaux de 256 repassent par leur origine. Les trois rôles et le lecteur concordent sur FNV-1a 64 de la suite direction, longueur LE16, trame. Cette comparaison agrégée de charge est non cryptographique. Seules les 46 premières trames ont une comparaison individuelle complète et une empreinte de séquence SHA-256.

## Refus et ressources

Génération ancienne, adresse MAC altérée et crédit déjà engagé sont refusés. Après chaque transaction nominale, aucun crédit ni prêt restant. Après retrait normal, nouveau prêt refusé. Dans une autre instance RAM, huit TX restent en vol, la neuvième offre échoue et un prêt RX reste ouvert. Une vraie réception IPC expire après deux ticks. Le retrait met le port en quarantaine, les nouvelles opérations échouent et les huit copies et le prêt restent comptés jusqu'à la sortie volontaire du pilote avec code 8. Après constat de sortie par le noyau, station et pair tentent réellement une réception sur leurs anciennes extrémités et obtiennent le refus 5. Cette dernière vérification est propre au candidat. Aucun arrêt brutal pendant DMA réel. La survie physique de ces neuf ressources après destruction du processus reste à démontrer.

Le témoin BAIL séparé exerce notamment la disparition du pilote. Pour chacun des six démarrages, neuf cycles, 18 processus, deux restitutions, sept rétentions. Les 1 771 lignes BAIL, fins de ligne comprises, concordent avec le [lot 1](../v025-pcie-voisins/isolation.json) par ISA. Les binaires historiques reconstruits diffèrent, d'où les deux démarrages dédiés. Trente altérations du témoin refusées par journal. En supplément, 65 altérations du dialogue direct et 71 du candidat refusées par ISA. Ces variantes sont des contre-épreuves du lecteur.

## Mesures

Voir les échantillons et calculs dans les JSON et le [tableau commun](mesures.md). Les temps ALX/Q35 à 256 octets demandent une nouvelle mesure appariée avant toute conclusion de performance. La dispersion et le changement simultané de session et de journal empêchent une attribution causale. Aucun seuil de débit physique qualifié.

## Prochain incrément et sortie

Proposer à la MOE de porter les mêmes trames variables sous une seule incarnation du courtier privilégié, avec contrôle du contenu, de la propriété de chaque descripteur et des droits jusqu'au dernier acquittement. Le témoin historique à format borné et le dialogue IPC actuel sont séparés. Arbitrer toute évolution du contrat avant raccord. Interrompre ensuite le pilote avec TX et prêt RX réellement attachés à ce bail, vérifier la rétention noyau après sa mort, le refus de réemploi incertain, la perte et reprise de lien et la concordance avec un pair distinct. En parallèle, exiger une nouvelle lecture autonome vérifiée du voisin après transfert, NVMe puis SATA, avec conservation du domaine et des IRQ. Les lectures antérieures du lot PCIe gardent leur portée.

- **Dynabook I219-V13.** Conserver 40 refus. Établir la garde dès les premières allocations, le retrait ciblé B117, la conservation de H72/NVMe et de la racine H406, le titre PI/GCD et l'exclusivité BAR malgré alias, décodeurs et agents SMM/ME. LGMR inactif ponctuellement ne suffit pas. Démontrer repos MAC/PHY, restitution SWFLAG, IRQ et drainage. [Observation](../v025-p25-2b/resultats/README.md).
- **MSI E2400.** Conserver 30 refus ACS/P2P et le veto GM107. Exiger garde initiale et non-interférence bidirectionnelle, retrait borné B51 compatible avec B72/H219, H23 et SATA, repos MAC/PHY, livraison MSI avec INTx masqué, traitement de l'absence de livraison et drainage. [Observation](../v025-p25-2/resultats/README.md).

Les handles valent pour leur relevé. Sur chaque machine il reste à établir la programmation effective des files, les complétions, le traitement des fautes et la restitution sous garde continue. Premier échange physique soumis à une décision séparée après ces preuves. Aucun essai demandé.
