# Ethernet v0.25.0 · lot 3 · 10 décembre 2026

[English](README.en.md) · [Contrat et refus](contrat.md) · [Mesures](mesures.md) · [Rejeu](reproduire.md) · [Audit intégral](../../audit-architecture-030/remise-moe.md)

## Décision proposée

Accepter le raccordement **en invité sur le profil RAM**. Sur x86_64 Ring 3 et AArch64 EL0, une même incarnation du bail couvre désormais le dialogue NovaNet, le pilote isolé, le pair et le contrôle privilégié des descripteurs, données et soldes. Le noyau exécute réellement PORTAL, l'IPC, les contrôles de droits et la conservation des cadres. Le pair représente la carte. Les événements de liaison, les complétions et les interruptions restent synthétiques. Aucun accès Live, DMA de carte, remise UEFI physique ou service externe dans ce parcours. A8 fermé, v0.25.0 ouverte.

## Provenance

| Composant | Révision | Portée |
|---|---|---|
| NovaKernel | `b2b88476202394d3aa68d557769b13e780cac146` | Extension privée de Bail et du départ IPC dans thread_probe.rs, activée uniquement par le banc |
| NovaDrivers | `bfc5a2f283fdcf57455829609d51ed569566cefb` | Relais de l'acteur, contrôle des appels et fragments PORTAL de 128 octets |
| NovaNet | `2ec802c3eac30bafda509eaa32a383b2714567de` | Modules verrouillés existants exécutés dans la station |
| NovaOS | `7cc8486bdf154082b4d52b957ef48a25220454aa` | Sources mesurées, deux verrous successeurs, dialogue et lecteur |
| NovaOS | `cc27f877f2225554071d83df7829aab853067a22` | Orchestration hôte Q35, horloge optionnelle et relecture des séries |

Les sept autres verrous restent identiques à 1ada9240. Aucun changement de sélecteur. Les rapports et recalculs ultérieurs gardent les exécutions à leurs révisions. Les [résultats](resultats.json) donnent les empreintes des reçus, binaires, images, journaux série et lecteurs selon le profil.

## Ce qui a traversé le courtier

Dans chacun des dix démarrages du nouveau profil (neuf Q35 et un ArmVirt), quatre groupes distincts exécutent le même dialogue. Chaque groupe comprend trois processus du même ELF. Le canal station–pilote transporte les trames. Entre pilote et pair les données passent obligatoirement par le courtier. La station et le pair partagent des codecs. Une [référence indépendante](../../../tests/vtd_natif/fil_net2.py) et le [lecteur](../../../tests/vtd_natif/lire_net2.py) contrôlent les 46 trames fonctionnelles et d'amorçage aux trois points utilisateur, dont 26 TX et 20 RX. Puis 384 paires de charge sont rapprochées par compte et FNV-1a 64 (`e284698f63254f24`) du noyau et des trois rôles avec le lecteur. Cette comparaison agrégée est non cryptographique.

| Parcours rejoué sur les deux profils et ISA | Observation et limite |
|---|---|
| IPv4 | ARP et voisin, écho ICMP associé, doublon ignoré sur segment local |
| IPv6 | NDP et écho ICMPv6, sans qualification du routage ni de SLAAC |
| DHCP | DORA v4 et Solicit, Advertise, Request, Reply v6. Adresse et serveur vérifiés, mauvaise transaction rejetée. Pas de renouvellement long |
| DNS | nova.test, A sur v4 et AAAA sur v6, TTL 60, rejet d'un mauvais identifiant |
| UDP | Une perte de livraison volontaire par famille malgré crédit TX, puis écho de reprise |
| TCP | Premier SYN ignoré dans chaque famille, retransmission, écho de 11 octets, fermeture et ACK final sans réponse. Temps logique du banc |

Par cycle, **410 TX et 404 RX soldés**, respectivement 71 434 et 71 066 octets hors FCS. Les six absences de retour sont expliquées par UDP, SYN et ACK. Les indices d'anneau bouclent. Les montants excluent la dernière opération incertaine. Aucune hypothèse de livraison à partir d'une seule complétion locale.

## Arrêt, liaison et mémoire

- Avant TX 27, lien représenté coupé sans encours. Refus au Port et au courtier, puis émission après reprise dans le même bail. Pas de renégociation PHY réelle.
- TGP 10 et ALX 11 ferment avec soldes nuls. Retour au compte initial de pages libres. TGP 12 et ALX 13 laissent chacun un TX et un prêt RX ouverts. Le délai expire puis le pilote quitte volontairement sans retrait. Le noyau garde le cadre de 4 Kio, sa copie de contrôle et le bail. Les lectures après sortie confirment les octets et les refus des anciens appels. Aucun réemploi de ces ressources.
- Écart de pages libres entre avant lancement et point chargé du nouveau profil, 234–235 pages Q35 et 247 ArmVirt. Dans chaque VM les deux sorties incertaines laissent chacune trois pages libres en moins, soit six au total. Ce solde inclut la comptabilité et ne mesure ni un pic ni le coût exact du seul cadre. Le témoin historique séparé garde sept cadres.
- Limites du [contrat](contrat.md) conservées, dont fenêtre unitaire, absence de mort forcée asynchrone et de preuve de drainage physique.

## ALX x86_64

Le [lot 2](../v025-net2/mesures.md) avait mesuré à 256 octets 11, 11, 11 ticks en direct et 26, 28, 13 avec la session NovaNet. Un démarrage par révision. Ici six blocs appariés couvrent les six ordres des trois constructions en TCG ordinaire. Chaque point est la médiane de trois séries de 64 allers-retours UDP4 séquentiels à charge constante. Même ordre des ports, TGP puis ALX. Les deux cycles interrompus ne sont pas recomptés. Un seul magasin inactif copié pour la série, avec initialisation au premier démarrage. Trois autres blocs équilibrent les positions avec l'horloge virtuelle `-icount shift=1,align=off,sleep=off`. Cette seconde condition compte les instructions pour piloter le temps virtuel, sans précision cycle matériel ([QEMU](https://www.qemu.org/docs/master/devel/tcg-icount.html)).

| ALX 256, TCG ordinaire | Médiane en ticks [min, max] | MAD | µs par aller-retour | Octets utiles/s par sens |
|---|---:|---:|---:|---:|
| direct | 11,5 [11, 12] | 0,5 | 718,75 | 356 174 |
| net2 | 11,5 [10, 12] | 0,5 | 718,75 | 356 174 |
| net3 | 8,5 [8, 9] | 0,5 | 531,25 | 481 882 |

Écart apparié net2 moins direct de médiane zéro, extrêmes −2 et +1. Net3 moins net2 donne −3, extrêmes −4 et −1. Sous icount les trois médianes valent 10 à 256 et 5 à 16, pour les deux ports. **La forte dégradation antérieure n'est pas reproduite. Sa cause reste inconnue.** Les mesures sont compatibles avec une variabilité de l'exécution TCG ou de l'hôte. Elles ne démontrent ni une régression persistante propre à ALX ni une accélération matérielle. Les acteurs et reçus des deux témoins reconstruits concordent avec leurs anciennes empreintes respectives, les noyaux et images diffèrent. On compare donc les trois constructions actuelles. Aucun changement de protection pour accélérer.

Horloge invitée 250 Hz, pas de 4 ms. Pour la médiane t des durées en ticks, moyenne par échange 62,5 × t µs et débit par sens au temps médian 16 000 × taille / t. IPC, copies, ordonnancement et barrières inclus. La première série de 16 octets du nouveau parcours inclut aussi la transition de lien. Aucun percentile individuel, débit saturé, temps mural isolé ou extrapolation au câble. [Toutes les séries et dispersions](mesures.md).

## Qualification et limites

- 27 démarrages Q35 de comparaison, un ArmVirt du nouveau profil et deux démarrages supplémentaires du [témoin net2](temoin.json) reconstruit avec les nouveaux verrous. Dans chacun des 30 démarrages les 1 771 lignes BAIL concordent avec le [lot PCIe](../v025-pcie-voisins/isolation.json) pour l'ISA. Neuf cycles, 18 processus, deux restitutions et sept rétentions. Les deux démarrages supplémentaires conservent le dialogue historique. Une trace de chaque ISA et profil candidat relue avec altérations, 166 refus net3 ou 71 net2, plus 30 BAIL par trace. Ce sont des contre-épreuves de lecture.
- Darwin ARM64 natif et x86_64 sous Rosetta, par ISA, 2 tests de dialogue, socle 7, automatique 16, configuration 9, TCP 15, UDP 10, pilotes 48 ordinaires et deux contrôles privés séparés, relecture passive 8, remise 5, unité VT-d 51. Les trajets recalculés restent identiques. Aucun diagnostic physique relancé.
- Neuf tests communs d'assemblage, deux suites de succession avec refus attendus, neuf contrôles ABI et cinq contrôles des fiches réussis. Index privé de 898 chemins, 257 lignes, 17 domaines, 48 sélecteurs, 12 paires FR/EN.
- Un vCPU et 384 Mio pour solliciter le petit profil et observer les soldes. Les nouveaux cadres utilisent l'allocateur existant, sans changement des traductions ni dimensionnement selon la RAM. 4, 16, 32, 64 et 128 Gio non rejoués, aucune extension de qualification à ces tailles. SMP, UTM, menus complets, démarrage physique, autres campagnes matérielles et performances physiques non exécutés. Revue de laboratoire uniquement.

## Décisions restantes

1. Prochain incrément proposé commun aux deux cartes. Couper la liaison avec crédit TX et prêt RX en vol. Rapprocher complétion tardive et reprise par génération. Exiger une seule restitution prouvée ou la rétention sans réemploi. Exercer ensuite la sortie asynchrone aux mêmes bornes.
2. Dynabook I219-V13. Maintenir les 40 refus. Établir la garde continue dès les premières allocations, le retrait ciblé B117 avec préservation H72/NVMe et H406, le titre PI/GCD et l'exclusivité BAR malgré décodeurs, alias et agents SMM/ME. Vérifier repos MAC/PHY, SWFLAG, IRQ et drainage avant le premier échange borné.
3. MSI E2400. Maintenir les 30 refus ACS/P2P et le veto GM107. Exiger garde initiale, séparation bidirectionnelle y compris GPU et stockage, retrait ciblé B51 compatible avec B72/H219, H23 et SATA, repos MAC/PHY, livraison MSI avec INTx masqué, délai sans IRQ et drainage. L'échange reste interdit sans ces preuves.
4. Sur les deux machines, une décision distincte précède toute activation et toute qualification réseau physique. Continuité NVMe/SATA après transfert autonome réservée au prochain mandat PCIe. Feuille officielle, gel 33bfa7c6 et suspensions inchangés.
