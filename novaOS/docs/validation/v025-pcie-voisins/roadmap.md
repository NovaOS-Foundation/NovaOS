# PCIe et Ethernet · trajectoire proposée

[English](roadmap.en.md) · [Qualification](README.md) · [Connectivité](../../reconciliation-v0300/connectivite.md) · [Serveur](../../reconciliation-v0300/acceptation-serveur.md)

Les références de code sont relatives à novaOS/kernel/src/hardware dans NovaKernel verrouillé, ou à novaOS/boot/diagnostic-5u pour la bibliothèque VT-d. Les colonnes de livraison proposent des critères de sortie à la MOE. Elles ne changent aucun contrat public.

| Fonction | Acquis et limite | Indispensable pour v0.25.0 | Besoin serveur v0.30.0 |
|---|---|---|---|
| Énumération | pci_inventory, [ECAM](../v025-ecam-pcie/README.md), fonctions et plages discontinues. L’inventaire seul ne donne aucun droit | Identifier segment, RID, révision, capacités, alias et groupe des deux NIC. Refuser les trous non expliqués | Inventaire multi-racine renouvelable et versionné, politique d’épuisement et concurrence |
| BAR | Lecture des types, adresses 32/64 bits, prélecture et fenêtres. [PI/GCD](../pci-gcd-ressources-fixes/README.md) à établir par plateforme | Réutiliser uniquement l’attribution prouvée, exclusive et sans chevauchement ni décodeur caché. Aucune relocalisation requise | Arbitrage central des plages et réservations. Réaffectation transactionnelle seulement si requise par une configuration admise |
| Ponts | pci_inventory/resources, ponts et groupes 5U, topologies partielles | Vérifier les fenêtres et routes de chaque ascendant dans les deux sens, y compris les pairs et le stockage | Gestion des hiérarchies, domaines partagés, changements de population et propagation des retraits |
| INTx, MSI, MSI-X | lab_irq, physical_dma/interruptions, net_q35. Les profils et modes sont distincts | Prouver origine, route, masque, fin de traitement et drainage. ALX reste refusé sans livraison MSI vérifiée sous masque INTx. Aucun repli implicite | Allocation multi-files et affinité CPU, révocation synchronisée, INTx partagé uniquement si attribution démontrée |
| DMA et IOMMU | physical_dma, nvme_domain, 5U, invalidations et contrôle conjoint du présent lot | Protéger dès les premières pages, épingler par bail, interdire les alias, acquitter et conserver les prêts incertains | Domaines multi-unités, pression mémoire, générations concurrentes, coûts et récupération bornée. Équivalent propre à chaque ISA |
| ACS et P2P | [Trajets](../v025-trajets/README.md) et refus nominatifs | Résoudre toutes les directions pertinentes. Maintenir 40 et 30 refus et le veto GM107 tant que la non-interférence reste inconnue | Qualification par topologie et révision, recalcul sur changement, groupe indivisible si séparation impossible |
| Remise UEFI | [Retrait](../v025-retrait-efi/README.md), [garde](../v025-garde-efi/README.md), exécution sur machine virtuelle | Maîtriser les allocateurs réels, détenteurs et agents persistants. Revalider chaque reprise EFI et le transfert au noyau | Remise générique multi-services, journal de générations, politique de refus autonome au redémarrage |
| Énergie | Observations de gestion et PMCSR bornées dans port_oem. Aucun gestionnaire général qualifié ici | Exiger un état stable admissible, refuser une transition non maîtrisée, traiter la perte de lien sans prolonger le bail | Préserver ou retirer les droits à la suspension. Refaire l’admission au réveil si ce mode est supporté |
| Réinitialisation | Chemins propres aux profils du laboratoire, sans autorité globale de reset | Aucun reset partagé. Si une puce l’exige, démontrer périmètre, repos et restauration. Sinon rester en quarantaine | Récupération par fonction ou groupe avec politique de service dégradé et inventaire renouvelé |
| Hot-plug | Pas de service général démontré. Les essais de création QMP vérifient seulement une possibilité du banc | Population fixe contrôlée, perte ou apparition inattendue entraîne retrait et conservation. Aucun branchement dynamique requis | Retrait surprise sûr et invalidation des baux si plateforme amovible. Ajout dynamique complet conditionnel aux besoins serveur |
| Voisins | Contrôle indépendant des tables et témoins du présent lot | Préserver NVMe sur Dynabook et SATA sur MSI, droits, interruptions, données et dépendances UEFI inclus | Services simultanés, panne d’un voisin, charge, reprise sans corruption et disponibilité mesurée |

## Ordre d’intégration

1. **NovaKernel** garde l’autorité sur l’inventaire, les ressources, les générations et les interruptions. Chaque admission doit lier l’identité du groupe à la même génération de protection. Une perte impose le gel des nouvelles opérations et la conservation des ressources jusqu’au drainage. Les contrôles de tables ne suffisent jamais à autoriser la prise.
2. **NovaDrivers** peut avancer en parallèle sur les séquences MAC/PHY, la négociation, les changements de lien, les anneaux bornés, les complétions et les soldes des prêts. Exercer en processus isolés les refus, la perte de pilote et les transitions de lien. Conserver NVM en lecture seule. La possession du bail reste nécessaire à toute opération active.
3. **NovaNet** peut préparer séparément le rapprochement des échanges à ses interfaces existantes. Vérifier la configuration statique avant la configuration automatique, ARP et NDP, IPv4 et IPv6, UDP et TCP dans les deux sens, DHCP avec renouvellement, DNS et refus sur réponse absente ou incohérente. Garder les versions et limites de chaque service, notamment du laboratoire réseau. Aucun résultat de modèle ne vaut qualification sur carte.
4. **NovaOS** épingle les candidats par verrou, rapproche le pair indépendant des observations du pilote et du courtier, vérifie voisin et retrait. Après décision physique distincte, commencer par un échange borné sur Dynabook, puis obtenir la même preuve sur MSI. Pour chacun exiger ensuite la matrice protocolaire complète, perte et retour de lien, extinction et restitution. Les deux machines restent obligatoires.

Le serveur exige ensuite la qualification de la continuité de service, des politiques réseau et des scénarios de panne applicables au [jalon pré-stable](../../reconciliation-v0300/jalon-prestable.md). Un répartiteur général de BAR, tous les modes de veille et le branchement à chaud universel ne sont pas ajoutés au périmètre gelé par cette proposition.

## Critères du lot Ethernet séparé

| Décision | Observation requise sur chaque machine après autorisation |
|---|---|
| Admission de la carte | Même incarnation de bout en bout, garde depuis les premiers prêts, voisin conservé. Aucun bail si une condition de plateforme manque |
| Liaison et trame | Négociation MAC/PHY, adresses et limites cohérentes. Rapprocher TX, complétion locale, réception du pair, retour et RX. Distinguer une perte de trame et un crédit rendu |
| IPv4 et IPv6 | Adresses et routes de la bonne interface, ARP puis NDP selon la famille, échange ICMP borné et refus hors périmètre |
| Configuration et DNS | DHCPv4 et DHCPv6 selon les profils documentés, renouvellement, expiration, routes IPv6 vérifiées séparément. DNS A et AAAA, réponse absente, invalide ou tardive. Aucune réutilisation après retrait |
| UDP et TCP | Deux sens sur chaque pile, contenu et compteurs concordants, délais et fermeture observés. Distinguer datagramme perdu, retransmission et duplication |
| Perte et retour | Couper la soumission, solder prêts RX/TX et IRQ ou conserver en quarantaine, vérifier le voisin et exiger une nouvelle admission valide |

Premier incrément proposé en laboratoire, sans prétention physique. Relier une trame issue de l’acteur isolé de chaque profil à une opération existante de NovaNet et à son retour. Exiger une corrélation par incarnation et un refus après retrait. Documenter toute limite du transport disponible avant décision sur une éventuelle évolution d’interface. Aucun changement de droit implicite.
