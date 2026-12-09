# Décision par PC · 9 décembre 2026

[English](plateformes.en.md) · [Qualification](README.md) · [Six démarrages passifs](../v025-courtier-passif/physique.md) · [Dossier par machine](../v025-ethernet-q35/machines.md) · [Sources](../v025-plateforme-ethernet/sources.md)

**Aucun nouvel essai PC admissible.** Les trois modes passifs ont démarré sur chaque machine avec l’image `965e8fccad6bb2cd871bb3cbdbc8c305162d7c0501d70cc99bf3aec3765ad50b`. Elle ne peut pas servir de candidat actif. Une photo finale ou un paquet reçu ne démontre pas la protection passée.

## Dynabook TECRA A50-J en priorité

I219 TGP intégré, BIOS 2.90, 21 fonctions et quatre unités. L’inclusion des 32 pages BAR0 dans la fenêtre est établie. Le rôle producteur PI ne démontre pas la fin de ses droits ni l’exclusivité. FED91000 a RTPS positionné et TES nul. Le propriétaire antérieur et le mécanisme continu restent inconnus. Le drapeau DMAR, les capacités PMR et la fin des services Boot ne suffisent pas. Voir [délégation](../v025-delegation-ethernet/README.md) et [faisabilité](../v025-faisabilite-reprise/README.md).

Il faut une chaîne liée au firmware, à la configuration et au démarrage exacts. Sur toutes les voies, établir le filtrage des pages sensibles dès leur première utilisation ou l’inhibition et le drainage de chaque maître. Couvrir les échecs et reprises de sortie EFI, la carte finale acceptée, le transfert du titre PI, les alias, les phases de gel et les IRQ. Prouver la fin ou la non-interférence de SMM, Runtime, ME, réveil et autres agents MAC/PHY. Préserver voisins, stockage, USB, GPU et réservations. Maintenir cette garde jusqu’au drainage, invalidations acquittées et restitution certaine, indéfiniment en cas de doute.

**Décision minimale.** Faire examiner une pièce technique existante applicable à cette configuration ou autoriser séparément une demande documentaire. Les références déjà conservées suffisent à poser la question. Sans démarrer le PC, le propriétaire peut signaler une documentation disponible ou préciser une variante de carte à partir d’un document existant si le support distingue des variantes. Aucun numéro privé ni nouveau relevé demandé. Une spécification applicable avec preuve de configuration et chaîne vérifiable, ou une instrumentation de confiance couvrant l’intervalle entier, peuvent convenir après revue.

> Question proposée, non envoyée. Pour le TECRA A50-J avec BIOS 2.90 et I219, quelle documentation applicable à la carte décrit la protection DMA et IRQ avant et pendant la sortie UEFI, y compris les reprises, la fin des accès concurrents et le transfert exclusif du pont, de BAR0 et du MAC/PHY ? Quels éléments vérifiables permettent de rattacher ces garanties à un démarrage et de constater le drainage sans perturber le stockage ?

## MSI GE62 6QC

ALX B0 E2400, 16 fonctions et deux unités. Les mêmes obligations s’appliquent. En plus, ACS CAP `000f`, CTL `0000` ne garantissent pas la séparation requise. Exiger une preuve bidirectionnelle des routes, alias et filtres P2P jusque dans les états de faute. Maintenir le veto GM107. Sans séparation démontrée, garder le refus. Toute autre maîtrise du groupe complet ou substitution de plateforme requiert une décision de périmètre.

## Où la preuve doit servir

Dans NovaKernel, avant `physical_dma::natif::installer`, le producteur privilégié doit déjà détenir la garde. Pour la racine dormante, `Origine::Dormante` consomme le maintien lié au démarrage, à l’unité et au périmètre. Ce paramètre ne crée aucun titre. La garde reste nécessaire pendant `prendre_et_rendre_oem_ferme` et après tout échec. Aucun producteur Live autorisé. Les contrôles ponctuels de la vue et de l’unité ne couvrent pas les intervalles.

Il restera à raccorder le producteur établi, puis la prise active du courtier, les moteurs, le retrait et la restitution. Chez Drivers, `prise`, `producteur` et `variante` exigent une nouvelle admission sous garde PHY et route remappée. TGP a rendu SWFLAG. Sur ALX le cycle fermé laisse INTx masqué, alors que la transition active distincte exige un chemin de ligne neutralisé avant tout changement. Ne déduire aucun droit de la seule observation du registre.

**Essai ultérieur sous décision distincte.** Seulement après revue MOE des pièces et du candidat exact, puis accord MOA par PC, proposer une prise et restitution sans câble ni émission. Identifier image, verrous, support, témoins continus indépendants et état initial des voisins et supports. Refuser avant mutation sur doute. Après prise, arrêter les soumissions au premier écart, maintenir le confinement et la quarantaine sans reset compensatoire, vérifier drainage, invalidations et retour de chaque ressource avant réemploi. Prévoir le retrait du support et le retour contrôlé au système habituel. L’échange borné sur câble et son retrait vérifiable viendront séparément. Aucun contact, aucune image ou manipulation dans ce lot.
