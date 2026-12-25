# Ethernet v0.25.0 · lot 4 · 10 décembre 2026

[English](README.en.md) · [Résultats par démarrage et génération](resultats.json) · [Reproduction et contre-exemples](reproduire.md) · [Lot 3 intégral](../v025-net3/README.md) · [Mesures du lot 3](../v025-net3/mesures.md)

## Décision proposée

Accepter le cycle de perte et de reprise en invité, dans le profil privé RAM. Après la mort imposée du pilote, NovaKernel garde les deux dettes et le cadre. Un autre groupe reprend le dialogue sur un cadre distinct. Le banc ne dispose d'aucune preuve lui permettant de rendre les quatre cadres incertains. A8 fermé, v0.25.0 ouverte.

| Dépôt | Entrée propre du lot 3 | Révision mesurée du lot 4 |
|---|---|---|
| NovaOS | `b30c100afd74de042741721f0e67645f7c25471c` | `94e14e64bf0b62ec223fc1f756bf7f4612f4725a` |
| NovaKernel | `b2b88476202394d3aa68d557769b13e780cac146` | `9cc9c69281eee7779f35d799af0bd381fbe0d322` |
| NovaDrivers | `bfc5a2f283fdcf57455829609d51ed569566cefb` | `b45d81074acc65425c54c52d57370d24b0d0ab0e` |
| NovaNet | `2ec802c3eac30bafda509eaa32a383b2714567de` | identique |

Le noyau ajoute le profil facultatif `ethernet-net4-ram` dans le banc IPC, le suivi des générations, la conservation et le relevé du tas. NovaDrivers permet au pair de présenter une ancienne génération avec sa propre capacité courante. NovaOS fournit le [dialogue](../../../tests/ethernet_pci/net2/courtier.rs), la [pression](../../../tests/ethernet_pci/net2/robustesse.rs), les lecteurs et les deux verrous successeurs. Sept autres verrous inchangés. NovaNet exécute la même pile. Aucun nouveau sélecteur, service Live ou droit de périphérique.

## Ce qui s'exécute

Q35 x86_64 Ring 3 et ArmVirt GICv2 AArch64 EL0 sous TCG, un processeur, sans carte réseau. À chaque génération trois vrais processus du même ELF ont des racines distinctes. Station NovaNet, pilote de famille et pair communiquent par IPC. Le courtier privilégié PORTAL détient la page privée. Le pair produit des descripteurs sur RAM. PHY, registre de lien, adresses et complétions représentent le matériel. Aucune IRQ de carte, transaction DMA ou déconnexion physique. Le numéro de génération est local au démarrage.

Chaque ligne ci-dessous réussit pour les deux ISA, à 384 Mio et 4 Gio, sur les mêmes noyau et acteur par ISA. La génération paire est TGP, l'impaire ALX. Les dettes désignent un crédit TX et un prêt RX simultanés par cadre incertain. Les nombres cumulés appartiennent à une seule VM.

| Générations | Avant | Transition effectivement exercée | Après |
|---|---|---|---|
| 10, 11 | Aucun reste du groupe réseau | Dialogue, fermeture et sorties normales | 0 dette, cadre rendu |
| 12, 13 | TX 411 lu par le pair, prêt RX 405 ouvert | Coupure injectée, scellement, refus tardifs avant la mort, arrêt imposé | Appels révoqués, respectivement 1 puis 2 cadres et autant de couples de dettes |
| 14, 15 | 2 cadres réservés | Nouvelles admissions, refus des événements de 12 et 13, puis complétions valides et dialogue | Cadre courant rendu, les deux anciens restent intacts |
| 16, 17 | Mêmes opérations en vol, lien encore ouvert | Arrêt imposé sans coupure préalable | La disparition seule rend le bail incertain. 3 puis 4 cadres et dettes |
| 18, 19 | 4 cadres réservés | Nouvelles admissions, refus des événements de 16 et 17, puis dialogue | Cadre courant rendu, 4 restent réservés |

Avant chaque faute, la station répète la dernière trame de 298 octets. Le pair compare les octets à TX 410. La tentative 411 et le prêt 405 restent hors des comptes soldés. Le courtier refuse une seconde soumission, un second prêt et la fermeture prématurée. Sur 12/13 le pair injecte la perte, le pilote constate le lien coupé et une nouvelle émission échoue. Sur les quatre arrêts, le noyau constate sous exclusion une réception IPC pendante du pilote et un droit encore présent, impose `stop_process` et vérifie la sortie 125 avec `join`. Aucun retrait coopératif. L'arrêt est provoqué par le banc, la disparition et la révocation sont exécutées. La station répond de part et d'autre. Le pair reçoit REVOKED pour les deux opérations après la mort. Les deux autres processus terminent et le noyau contrôle les droits retirés.

Le nouveau pair représente les notifications TX et RX de l'ancien groupe. Il présente aussi les descripteurs admissibles de l'échange 4 avec la seule génération erronée, séparément au stade TX puis RX. Refus avant traitement. Le noyau compare phase, compte, longueurs, progression, lien et les 4 096 octets au prochain appel. Le pilote attend une complétion courante retardée, constate le délai de deux ticks puis accepte la bonne. La remise RX courante est vérifiée octet par octet. Aucun ancien processus concurrent, aucune capacité transmise entre groupes, aucune déduction sur un événement matériel sans étiquette. Les adresses de descripteurs du modèle peuvent se répéter. Les cadres CPU conservés sont distincts et vérifiés jusqu'à la fin. Le contrôle de réadmission refuse une génération ancienne ou un autre bail simultané. Le nouveau bail utilise des ressources libres. Il ne réactive aucun droit révoqué.

## Pression et comptabilité

| Ressource | Limite et résultat |
|---|---|
| Fenêtre PORTAL | Une opération à la fois par sens dans ce protocole privé. Doublons refusés en vol. Le cadre et sa copie restent réservés si la fin est incertaine. |
| Port local du pilote | Même famille, port 2 distinct du chemin de données. Le neuvième crédit TX et le 256e prêt RX échouent avec Plein. Tampon TX sentinelle intact. Le pair répond pendant la saturation. Après un rendu par sens, nouvelle soumission, puis vidange de 9 TX et 256 RX et retrait sans dette. La limite de 8 crédits précède le remplissage de tous les indices TX. |
| IPC | Rendez-vous croisés avec délai, puis FIFO réelle de huit messages. Le neuvième échoue avec WOULD_BLOCK. Le pair dépile, le pilote réinsère et le pair vérifie ordre et contenu. |
| Mémoire | Cinq places privées pour quatre incertitudes et un bail actif. Au plein, demande de cadre refusée avec Exhausted sans débit. Après retrait nominal, emprunt puis retour d'un cadre distinct, solde vérifié. Aucun épuisement global provoqué. |

L’interruption 12/13 arrive après lecture TX par le pair, avant retour du crédit, avec un tampon RX prêté. Aucune réception partiellement écrite par un moteur DMA n’est exercée. Une nouvelle admission n’est prévue que si le précédent titulaire est sorti, le bail actif absent et une place disponible. Le banc ne teste pas une seconde carte active en parallèle.

Ces bornes du banc, du protocole et du pilote ne dimensionnent pas un service physique. Une augmentation du nombre de fautes demande de dimensionner la réserve avant admission. Aucune éviction automatique. Le test montre la progression des témoins dans ces ordonnancements, sans garantie générale d'équité.

Le noyau contrôle avant et après chaque groupe les pages libres, les pages du tas avec métadonnées, les blocs vivants et leurs octets. La somme pages libres + pages du tas baisse d'exactement un par sortie incertaine, zéro sinon. Le tas conserve alors deux blocs de plus, 8 704 octets occupés ensemble (copie et comptabilité avec arrondi). Après quatre fautes, 34 816 octets occupés supplémentaires sont déjà inclus dans le tas. Les sept réservations du témoin BAIL précédent restent séparées.

Aux deux tailles, Q35 passe de 5 à 15 pages de tas et perd 14 pages libres. ArmVirt passe de 5 à 17 et perd 16 pages libres. Dans les deux cas, quatre pages sont donc les cadres réservés. Écart avant–charge de 244 à 246 pages sur Q35 et 253 à 256 sur ArmVirt. Ces prélèvements ponctuels ne mesurent pas le pic.

## Communications et performances

Dans les 40 groupes net4, chaque dialogue solde 410 TX et 404 RX, soit 71 434 et 71 066 octets hors FCS. Les [octets attendus](../../../tests/vtd_natif/fil_net2.py) des 46 premières trames sont contrôlés aux trois rôles. Ensuite les comptes et FNV-1a 64 des 384 paires de charge concordent aux trois rôles et au courtier. Ce rapprochement agrégé n'offre pas d'intégrité cryptographique. Avant TX 27 une coupure sans encours impose aussi un refus puis une reprise dans la même génération.

| Fonction | Résultat dans chaque profil et chaque ISA |
|---|---|
| Ethernet et IPv4 | ARP, voisin et écho ICMP local, doublon ignoré |
| IPv6 | NDP et écho ICMPv6 local |
| DHCP | DORA v4 et quatre messages v6, transaction étrangère refusée |
| DNS | A sur v4 et AAAA sur v6, TTL 60, identifiant incorrect rejeté |
| UDP | Absence volontaire de livraison malgré crédit TX, reprise de l'écho dans chaque famille |
| TCP | Premier SYN ignoré, retransmission, écho de 11 octets, fermeture dans chaque famille |

Les six absences de réponse correspondent aux pertes UDP, aux SYN et aux ACK finaux. Horloges protocolaires de laboratoire. Nouvelles sessions à la reprise. Aucune survie de connexion TCP, SLAAC, durée de bail DHCP prolongée ou interopérabilité externe qualifiée.

**ALX x86_64 — ralentissement non reproduit, cause inconnue.** Au lot 3, six blocs TCG appariés donnent à 256 octets les médianes direct/net2/net3 de 11,5 / 11,5 / 8,5 ticks, MAD 0,5 pour chacune. À compteur imposé les trois médianes valent 10. Les anciens 26/28/13 du lot 2 restent consignés. Sur le candidat, macOS 27.2.1 ARM64, QEMU 11.1.4 TCG, chaque durée couvre 64 échos UDP4 de 256 octets. Les 15 durées par démarrage net4 (trois par groupe ALX) ont une médiane de 9 ticks et une MAD nulle. Étendues 9–10 à 384 Mio et 9–9 à 4 Gio. À 250 Hz cela donne 562,5 µs par aller-retour moyen et 455 111 octets utiles/s/sens au temps médian. Témoins reconstruits à 384 Mio, net3 9,5 [9,10] MAD 0,5 sur six durées et net2 10 [10,11] MAD 0 sur trois. Un seul démarrage par cellule, échantillons corrélés, autres contrôles hôtes possibles en parallèle. Aucune conclusion causale, mesure de latence individuelle ou extrapolation matérielle.

## Portée de la revue

- Huit démarrages du candidat. Quatre net4 et quatre témoins reconstruits (net2 et net3 à 384 Mio sur chaque ISA). Les 1 771 lignes BAIL de chacun concordent avec la référence par ISA. Neuf cycles antérieurs par VM. Les altérations de copies refusées par trace sont 783 pour net4, 166 pour net3 ou 71 pour net2 et 30 pour BAIL. Elles ne comptent pas comme exécutions invitées.
- Par ISA Darwin ARM64 natif et x86_64 Rosetta, dialogue 2, socle 7, automatique 16, configuration 9, TCP 15, UDP 10, pilotes 48 ordinaires, relecture passive 8, remise 5, unité VT-d 51. Contrôles privés DMAR et trajets séparés. Les 70 refus recalculés sont identiques au témoin. Les [lectures techniques](../v025-net2/reproduire.md#références-techniques--technical-references) restent applicables aux formats inchangés. Aucun emprunt de code tiers.
- Assemblage hors ligne, neuf contrôles communs et deux suites de verrous successeurs, y compris les refus attendus. Neuf contrôles ABI, cinq des fiches, index privé 899 chemins, 257 lignes, 17 domaines, 48 sélecteurs et 12 paires FR/EN.
- Aucun changement de traduction ou d'allocateur général. Deux tailles exercent le même quota local. Les points 16, 32, 64 et 128 Gio ne sont ni rejoués ni revendiqués. Aucun menu de démarrage modifié. Pas de campagne de livraison, de menu complet, de SMP, de panne aléatoire du processus, de matériel ou de nouvelle étude des performances. L'arrêt survient à une borne contrôlée après une barrière de mesure. Le pilote reste vivant et bloqué jusqu'à l'arrêt imposé.

Réutiliser le [rapport français intégral](../../audit-architecture-030/remise-moe.md), sa [matrice](../../audit-architecture-030/matrice.md) et les [examens restants](../../audit-architecture-030/complements.md) à `445f600111e25259b3a60f9b39532bef26f9372a`. Quatorze examens ciblés et 31 partiels. Cet inventaire garde ses révisions. Complément limité à DRV, IPC, TGP, ALX et NET pour le cycle invité, MEM pour la réserve locale. Aucune promotion de DMA, IRQ, PCI, LINK physique ou récupération OOM générale. Feuille officielle inchangée.

## Arbitrage demandé

1. Avant réemploi physique, relier chaque complétion à une file et une génération non ambiguës sous garde continue. S'il n'existe aucun identifiant matériel suffisant, exiger drainage, synchronisation des interruptions et acquittement des invalidations avant réutilisation. Sinon refuser et conserver. Prochain incrément proposé sur le chemin privilégié avec files et interruptions émulées réellement exécutées, voisin et zones réservées contrôlés. Limiter les conclusions au contrôleur exercé.
2. Dynabook I219-V13. Maintenir les 40 refus. Établir la garde dès les premières allocations, le retrait sélectif B117 avec H72/NVMe et H406 préservés, le titre PI/GCD et l'exclusivité BAR malgré alias, décodeurs et agents SMM/ME. Démontrer repos MAC/PHY, SWFLAG, IRQ et drainage.
3. MSI E2400. Maintenir les 30 refus ACS/P2P et le veto GM107. Exiger garde initiale, séparation bidirectionnelle, retrait de B51 compatible avec B72/H219, H23 et SATA, repos MAC/PHY, livraison MSI avec INTx masqué, traitement du délai sans IRQ et drainage.
4. La continuité autonome NVMe/SATA relève du prochain mandat PCIe. Aucune admission, activation ou qualification sur câble dans ce lot. Un premier échange physique borné exige les garanties précédentes et une décision distincte. Gel `33bfa7c6` maintenu.
