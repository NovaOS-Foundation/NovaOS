# Ethernet 6 · Fin des droits et réemploi sous Q35

10 décembre 2026 · [English](README.en.md) · [Contrats TGP et ALX](contrats.md) · [Sources](sources.md) · [Reproduire](reproduire.md)

**Décision de laboratoire.** Les trois nouveaux arrêts incertains retiennent chacun les huit cadres du premier bail. Seul le témoin nominal démontre le réemploi. Aucun accès Live, A8 fermé, v0.25.0 ouverte.

| Dépôt / Repository | Base | Mesure / Measurement |
|---|---|---|
| NovaOS | `d18fdc5204225166734e3f1bcb13ee58e666bf46` | `bbbac7f02d47738dac532e555632b2ad81035af2` (F), `f1db5cb7443b8a71768d373b53edff1da4c8a6ed` (I, G) |
| NovaKernel | `4a5d294a654b3bebbdd731ca517b6f25d7015f4f` | `5cb1b9cda7321dd27bfe0ffed4037068e754ed13` |
| NovaDrivers | `b45d81074acc65425c54c52d57370d24b0d0ab0e` | = |
| NovaNet | `2ec802c3eac30bafda509eaa32a383b2714567de` | = |

| SHA-256 | Objet / Object |
|---|---|
| `88b92ea1471d79e8a08427a032f0fe4f1c50ef0cfe917b00d0553fac97f1b3e3` | novakernel.lock.json |
| `2189e4dbbe60f33d53c533c0f36112c78a6f71b6dd5eb53e9454bbc6c5272fbe` | F/I Cargo ELF |
| `6ddc7a009ddf3a3fa932a60c8a8cd14d63e6b893360236903f5fc974931af02e` | F/I 82574-natif.elf |
| `51b5ee7def74cff14efd4f16f34336d282b2dc3ea31804b3eca1f2bd813f32df` | F/I NOVAOS.ELF |

[F](resultats.json) · [I](trace.json) · [G](temoins.json) · [SHA-256](SHA256SUMS)

Seul le verrou Kernel change, en deux étapes via `a8c8bea2afec9cf54617b30e1e96b2f54325b1cb`. Les changements concernent le courtier et le banc Q35, la sélection de la sortie du pilote, les collecteurs et les lecteurs. La pointe de revue ajoute le dossier et la recette. Les mesures restent attachées aux révisions ci-dessus. Deux passages exploratoires à b03b54f3 et trois à a906105b sont exclus des comptes finaux.

## Expériences sur 82574L émulé

QEMU 11.1.4, Q35 x86_64, un vCPU, VT-d, pilote Ring 3, pair local. F couvre 12 profils historiques, trois nouveaux et dix variations mémoire. I reprend uniquement ces trois nouveaux à 384 Mio avec quatre événements de trace du modèle activés par QMP. Mêmes images vérifiées. Les préfixes des journaux, les lectures de mémoire et de tables, le trafic du pair et les compteurs du voisin bornent chaque observation. Un numéro d'incarnation logiciel ne figure pas dans DD ou dans une MSI.

### Mort avant DD · conforme pour une soumission non consommée

Dans `multi-attente`, le banc privilégié maintient TX désactivé dès l'initialisation, RX ouvert. PID 1, incarnation 1, époque 2 soumet et meurt réellement par instruction invalide. TDT et RDT valent 1, têtes à 0, aucun DD, aucune sortie sur le fil, IRQ ou restitution de crédit. Le prêt RX reste engagé. La trace confirme l'écriture de la queue puis TX Disabled et aucune lecture de descripteur TX. Les deux autres témoins tracent les lectures TX et RX. Après perte du titulaire, droits retirés, maîtrise du bus coupée, invalidation IRQ acquittée au WAIT 8, domaine 1 retenu. Réadmission en quarantaine et retrait refusé.

**Non exécuté entre lecture TX et DD.** Dans cette version, la consommation et le retour normal du descripteur empruntent le traitement synchrone d'envoi. Aucune suspension reproductible à cet endroit avec ce banc. Aucun DD effacé ou reconstitué. La présence possible de données déjà parties dans cette fenêtre reste ouverte.

### Après scellement · conforme pour les stimuli décrits

Le scellement logique de `multi-scelle` vient après révocation, deux DD soldés, arrêt des files, masques, coupure bus et vérification PCIe, retrait IRTE, IEC WAIT 8 et contrôle APIC, invalidations contexte et IOTLB WAIT 9 et 10, domaine absent. Le suivi IRQ passe du drainage à fermé. Le port et les unités restent verrouillés. Titulaire, vecteur et pages restent réservés avant décision de restitution.

- Entre les bornes 13 et 14, une vraie trame TARD entre par le pair local. Aucune nouvelle lecture RX observée ni livraison. Le noyau du banc appelle séparément `signaler(true)`. Cette injection logicielle après scellement déclenche l'incident persistant sans incrément du compteur (2 dans F, 4 dans I). Le contrôle supplémentaire refuse avant libération, sortie 12. L'indicateur IEC final faux concerne la seconde purge. La première est acquittée.
- Dans `multi-pendant-msix`, **avant** scellement, drainage strict 2 puis 4, vecteur 0 masqué puis cause TXQ0 provoquée via ICS. Le PBA émulé passe de 0 à 1 et reste pendant. Annonce sans remappage ni IRQ supplémentaire. Refus localisé à la borne 17, fermeture refusée, sortie 5. Contexte retenu. Le banc mémorise l’attente avec `IRQ.bloquer()` dès la première lecture positive. Ne pas isoler le PBA comme cause unique de toute la quarantaine.
- Le témoin historique `retard` reçoit après révocation et avant coupure, compteur de 2 à 3. **Non exécuté** pour une opération DMA ou une IRQ matérielle ancienne réellement achevée après scellement. Le banc ne dispose pas d'une telle opération qui survive aux purges vérifiées. Le contrôle final d'incident ne garantit rien contre une source encore capable d'agir ensuite. Tout contre-exemple à cette exclusion suspendrait le réemploi correspondant.

Dans les trois refus, aucune nouvelle génération active. Quatre cadres de traduction et quatre d'anneaux ou tampons restent identifiés et réservés, zéro rendu sur huit. Aucun crédit transféré. Le voisin VirtIO progresse (134, 134, 136 lectures finales dans I, ordre attente, scellement, pendant), puis termine son retrait. Témoins intacts, aucune écriture ni FLUSH supplémentaire. Le premier lecteur de travail confondait les six restitutions de la phase froide avec le solde actif. Correction avant livraison par deux assertions distinctes. Aucun défaut antérieur du produit attribué. Les 30 altérations historiques, 42 nouvelles et trois mutations de chronologie QMP sont refusées hors VM. La relecture des 42 sur I ne double pas leur couverture.

### Titulaire vivant · refus conforme

Dans les deux fermetures de `multi-neuf`, après retour sûr des pages et avant retour à l'appelant vivant, le banc privilégié repasse par la porte réelle d'admission. Propriétaire encore réservé, droit nul, refus avant réservation de PID ou installation. Le rappel effectif de fermeture PORTAL 4 en Ring 3 reçoit REVOKED (10). Sortie, jonction et libération du propriétaire précèdent PID 2, incarnation 2, époque 4 et nouvel échange. Ancien titre rejeté par le courtier. Ce test sérialisé n'introduit aucun deuxième titulaire concurrent. Ni TX ni RX périmé n'est rejoué par l'ancien processus.

## Décisions par borne

Les [lectures du courtier](../../../tests/vtd_natif/relire_tardif.py) et le [contrôle des traces QMP](controle.py) suivent les mêmes cadres à partir du domaine initial. Dans les trois refus, PID 1, incarnation 1, époque 2 perd son droit. La tentative de reprise reçoit Quarantined, le retrait et la collecte reçoivent Denied. Aucun ancien événement ne rencontre alors de nouveau titulaire. La mesure exclut un transfert de crédit par maintien du refus. Elle ne démontre pas le tri de deux générations actives. Les soldes proviennent des opérations, des descripteurs et de la décision de restitution. Aucun compteur matériel de crédit n'est supposé.

| Profil | Avant arrêt | Borne décisive | Après décision et retrait du voisin |
|---|---|---|---|
| attente | TX déposé, RX offert | Mort sans DD ni trame | Route retirée, domaine conservé, WAIT final 11 |
| scellé | NVT1 et NVR1 soldés | Incident entre 13 et 14 | Route et domaine retirés, pages néanmoins retenues, WAIT final 13 |
| pendant MSI-X | NVT1 et NVR1 soldés | PBA observé, blocage mémorisé par le banc, nouveau refus sur lecture | Route retirée, domaine conservé, WAIT final 11 |
| neuf | Deux DD avant clôture nominale | Titulaire présent sans droit | Après sortie, autre incarnation sur pages distinctes |
| reprise | Deux DD avant clôture nominale | Purges, retrait, extinction des droits et vérification des marques | Nouveau trafic sur les huit mêmes cadres |

Les derniers WAIT incluent le retrait du voisin. Le nombre global de cadres du banc ne mesure pas la restitution des huit cadres Ethernet. Aucun essai ne modifie les octets DD pour créer une attente. La reprise sur cadres distincts exige elle aussi l'autorisation de réadmission.

## Témoins et limites

- À 384 Mio puis 4, 16, 32, 64 et 128 Gio, deux cycles avec huit cadres rendus chacun. Zéro commun sur `multi-neuf`, huit communs avec marques CPU contrôlées sur `multi-reprise`. Cette variation sollicite l'attribution des pages. Refus ciblés à 384 Mio, sans variante de taille du protocole ou de l'allocateur. Aucun résultat de grand volume transféré aux refus.
- À 4 Gio sur la reprise, MSI 3 IRQ pour 4 remappages à DD au premier cycle, puis 2/2. Cause inconnue. Vérifier origine, destination, intervalle et 0 < IRQ ≤ remappages. MSI-X conserve quatre IRQ et le drainage 2 puis 4. Aucun contre-exemple observé au réemploi nominal borné.
- ICMP, UDP4 et suite réseau incluant ARP, NDP, IPv4/IPv6, DHCP4/6, DNS, UDP et TCP. Dans la suite, 930 trames, 611 TX locaux et 608 livrées par le pair après trois pertes imposées. Une complétion locale ne garantit pas la livraison.
- G réexécute à 384 Mio huit cas NVMe et huit AHCI, dont deux lectures autonomes validées en nominal par contrôleur, erreurs et refus attendus. Aucun essai simultané de charge. La grande matrice stockage et le prétransfert conservent uniquement leur portée [PCIe 2](../v025-pcie-autonome/README.md), chemins spécialisés inchangés.
- G réexécute [Ethernet 4](../v025-net4/README.md) à 384 Mio sur Q35 Ring 3 et ArmVirt/GICv2 EL0, dix générations 10 à 19 et 1 771 lignes BAIL par ISA sur TGP/ALX en RAM. Aucun 82574L ArmVirt. Les deux témoins contrôlent le passage commun par la configuration du processus. Aucun réexamen des performances ALX.
- Hôte Darwin ARM64 natif et x86_64 Rosetta. Par ISA, ressources 11, tables 1, dialogue 2, socle 7, automatique 16, configuration 9, TCP 15, UDP 10, pilotes 48 ordinaires, relecture 8, remise 5, unité 51. Deux entrées privées écartées des 48 et vérifiées séparément sur inventaires. Les 70 trajets restent refusés pour alias non établis. Ce premier motif ne résout pas les autres conditions. Neuf verrous, deux chaînes successeurs, neuf contrôles communs, neuf tests ABI, 899 chemins, 257 fonctions, 17 domaines, 48 sélecteurs, 12 paires FR/EN et cinq tests des fiches. Aucun nouveau droit. Pas de campagne générale des menus ni d'essai physique dans ce lot ciblé. Aucune fusion.

## Arbitrage proposé

Raccorder en laboratoire le bilan privilégié final de chaque file aux prêts, tours complets et causes IRQ, puis au contrôle de restitution propre à chaque famille. Exiger une observation indépendante pendant un tour et lors de la perte de notification. Maintenir les refus si une borne manque. Cette étape reste à décider. Pour une qualification TX après consommation, il faudrait séparément un modèle qui expose une suspension entre lecture et retour avec les deux bornes observables.

Dynabook exige toujours la garde dès la première allocation, le titre PI et l'exclusion BAR au-delà du seul instant LGMR, la maîtrise des agents persistants, la préservation NVMe et le repos MAC/PHY avec retour SWFLAG. MSI exige la séparation bidirectionnelle ACS/P2P et la non-interférence GM107, la préservation SATA et la maîtrise MSI sous masque INTx. Les deux nécessitent la remise UEFI bornée et un retrait démontrable avant tout échange physique autorisé séparément. Aucune modification de la feuille de route.
