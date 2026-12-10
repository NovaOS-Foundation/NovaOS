# Décision de plateforme · 10 décembre 2026

[English](plateformes.en.md) · [Retrait court](README.md)

**Aucune pièce nouvelle ne couvre le démarrage des deux machines.** Le refus demeure. L'absence de dossier applicable ne démontre pas une impossibilité matérielle. Les observations ci-dessous sont historiques. Les identifiants de handles ne valent que pour le démarrage relevé.

## Deux demandes plus précises

* Pour l'origine, demander le dossier de conception et de conformité correspondant à la carte, au stepping, au firmware mesuré et aux réglages de ce démarrage. La [grille OEM Microsoft du 5 novembre 2020, Pre-boot DMA Protection](https://learn.microsoft.com/en-us/windows-hardware/design/device-experiences/oem-kernel-dma-protection) distingue protection des tampons avant la sortie, exceptions de maîtrise du bus, retour de l'IOMMU à son état de mise sous tension et restrictions ultérieures aux régions réservées. C'est une exigence de conception Windows. Même une conformité annoncée laisse à établir qui garde chaque page pendant le changement d'état et pour NovaOS. Exiger une chaîne vérifiable depuis la première exposition, y compris allocations, arrêts UEFI, tentatives de sortie, transfert au noyau, révocation et drainage acquitté. Pour chaque maître et alias, prouver soit le filtrage effectif, soit l'inhibition et la fin des accès antérieurs. Inclure routes IRQ, réservations, échecs et maintien en quarantaine sans limite de temps en cas de doute.
* Pour le titre, la [spécification PI 1.8, II §7.2.4.5](https://uefi.org/specs/PI/1.8/V2_Services_DXE_Services.html) définit une interrogation par adresse. Demander les descripteurs successifs couvrant tout le BAR, limites, type, attributs, image allocatrice et périphérique bénéficiaire, avec correspondance authentifiée des handles, droit de transfert et exclusion des autres décodeurs. Un champ nul ou une allocation du pont laisse le titre enfant ouvert. La [spécification UEFI 2.11, ExitBootServices](https://uefi.org/sites/default/files/resources/UEFI_Spec_Final_2.11.pdf#page=288) permet un arrêt partiel dès le premier appel. Les événements de sortie ne sont pas rejoués à chaque tentative. Établir le graphe avant cet appel, conserver les protections, invalider les observations périmées et lier la carte finale acceptée à la même garde. Ne pas compter sur une nouvelle interrogation DXE après échec.

Ces textes indiquent quoi vérifier. Leur mise en œuvre exacte sur ces BIOS reste inconnue. Une preuve technique équivalente est recevable, par exemple une chaîne de configuration vérifiée et une observation de confiance couvrant tout l'intervalle. Une photographie terminale, un indicateur DMAR, un succès de déconnexion ou un état Windows ne couvrent pas cet intervalle.

## Dynabook TECRA A50-J en premier

Le [manuel Dynabook 960-946, rév. 00 du 6 juillet 2021, §1.1 figure 1-2](https://aps2.support.emea.dynabook.com/kb0/MAN1604010000R01_MM_A50-J.pdf#page=7) situe la famille de carte. Il ne spécifie pas le transfert du BIOS 2.90 rapporté. Voir les [observations passives](../v025-courtier-passif/physique.md), [P25-1](../v025-passif-cible/resultats/README.md), [P25-2B](../v025-p25-2b/resultats/README.md) et les [références Intel avec leurs limites](../v025-obstacles/sources.md).

| Décision | Acquis | Pièce manquante et conséquence |
|---|---|---|
| Accepter l'origine | I219-V13 8086:15fc rév. 20 hex. FED91000 partagé, RTPS observé, TES nul, dix maîtres autorisés au relevé. | Obtenir la chaîne ci-dessus pour chaque maître, dont NVMe. Les capacités de régions protégées n'établissent ni leur emploi ni la continuité. |
| Autoriser une première lecture du BAR | Les 32 pages à partir de 84400000 hex sont dans la fenêtre du parent. LGMR inactif à l'instant observé. | Exiger le titre enfant PI/GCD sur toute la plage et la carte des décodages fixes, secondaires et alias selon le silicium. Vérifier leurs états et stabilité. Garder les 40 refus. Intel 631120-002 §8.1.5 renseigne la taille. |
| Envisager la prise sans émission | B117 sur H82, enfant H61, deux bindings liés à I162. Des usages GET restent agrégés. | Le fournisseur DXE ou une preuve équivalente doit résoudre les dépendances résiduelles et le maintien des allocations pendant Stop. Préserver H406, la branche H72, les domaines, routes et lectures NVMe. Exiger une déconnexion ciblée et un drainage observé. |
| Envisager la liaison | Aucun constat de repos permanent. | Obtenir le contrat des accès SMM, ME, Runtime et réveil, leurs exclusions et leur durée. Vérifier le stepping et l'historique D3 pour Intel 630747-015 erratum 14, puis l'arbitrage cuivre, le repos MAC/PHY et SWFLAG sous garde. Le sémaphore seul ne donne pas ces garanties. |

**Question préparée, non envoyée.** Pour cette carte et le BIOS 2.90, quelles pièces vérifiables relient au démarrage le filtrage DMA/IRQ ou l'inhibition drainée dès la première page, le passage de chaque tentative de sortie EFI et la propriété exclusive des 32 pages du BAR et du MAC/PHY ? Comment vérifier l'arrêt sélectif, la conservation des tampons, les bornes des agents persistants et le maintien NVMe jusqu'à restitution ?

## MSI GE62 6QC

Le BIOS historique E16J5IMS.11D doit être confirmé sur le démarrage cible, comme la version 2.90 du Dynabook. La [fiche MSI, LAN, non datée](https://www.msi.com/Laptop/GE62-6QC-Apache/Specification) annonce le Killer E2400. Elle ne spécifie pas le routage de la carte. Voir [P25-2](../v025-p25-2/resultats/README.md) et les [passages Intel sur les trajets](../v025-trajets/sources.md).

| Décision | Acquis | Pièce manquante et conséquence |
|---|---|---|
| Accepter l'origine et le titre | 1969:e0a1 rév. 10 hex. FED91000 partagé avec SATA et GM107. Neuf maîtres autorisés au relevé. | Même exigence temporelle, preuves propres au BIOS MSI, aux agents persistants, aux allocations, à la topologie et aux décodeurs. |
| Lever un refus de trajet | A110/A113 annoncent ACS 000f avec contrôle nul au décalage corrigé (Intel 332692-015 erratum 23). Intel 332986-012 §2.2 permet certaines écritures postées VC0 de DMI vers PEG0. | Demander au responsable de l'intégration carte et silicium les règles de transfert effectives dans les deux sens, y compris locaux, alias, fenêtres spéciales, accès GPU, DMA, MMIO et IRQ, avec preuve des réglages et de leur maintien. Exiger une coupure démontrée ou un passage forcé par une protection adéquate. Une fenêtre disjointe ou un refus de lecture dans un sens ne suffit pas. Maintenir les 30 refus et le veto GM107. |
| Préserver le stockage | H32, B51/I51, enfant H6. | Résoudre les accès extérieurs, prouver le retrait ciblé en conservant H219/B72, H23 et les ressources SATA. Vérifier progression et intégrité des lectures sous le noyau autonome, sans écriture additionnelle. |
| Autoriser la liaison | Table et PBA MSI-X observées hors de la page étudiée. | Il reste à établir la livraison MSI remappée avec INTx masqué, l'absence de cause résiduelle et la vidange des files et du MAC/PHY ALX. Aucun repli implicite. |

**Question préparée, non envoyée.** Pour le GE62 6QC, E2400 et BIOS historique E16J5IMS.11D, quelles règles et quels états vérifiables excluent une interférence du GM107 et des pairs dans chaque sens DMI/PEG et local, y compris les écritures postées ? Comment rattacher ces états au démarrage, à la garde initiale, au titre Ethernet, aux IRQ, au retrait sélectif et au maintien SATA ?

## Arbitrage

Rechercher d'abord ces pièces existantes auprès des détenteurs du dossier de plateforme. À défaut, décider séparément d'une demande documentaire, en priorité Dynabook. Aucun contact ni essai demandé ici. Sans preuve applicable, aucune nouvelle lecture physique n'est proposée. Après revue seulement, décider du raccordement privilégié, puis de chaque étape physique sur un candidat identifié. D'abord une lecture bornée sans effet destructif si nécessaire, ensuite prise et restitution sans émission, enfin échange isolé et qualification Ethernet, IPv4/IPv6, DHCP, DNS, UDP et TCP avec témoins de stockage et retour sûr sur **chaque** PC. Toute perte de garde impose arrêt et conservation. Aucun délai externe connu.
