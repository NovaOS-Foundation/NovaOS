# Quatre inventaires EFI du contrôleur de démarrage Q35

13 décembre 2026 · NovaOS v0.25.0 · [English](README.en.md) · [Recette, révisions et empreintes](reproduire.md) · [Résultats](resultats.json)

**Sur les huit démarrages v5, les ouvertures déclarées relient le pont à l’enfant VirtIO-blk et distinguent deux agents de gestion. L’image GCD ne correspond directement à aucun des quatre agents observés.** Le `DeviceHandle` est nul. L’affectation à l’enfant, le propriétaire de l’image, la fin des usages et l’exclusivité restent inconnus. Le constat ne donne aucun droit au réseau.

## Ce qui a été mesuré

Le [programme EFI](../../../tests/efi_cooperation/src/observation_dxe.rs) conserve le chemin du volume de démarrage et le lien pont/fonction du [témoin DXE](../v025-dxe-virtio/README.md). Avant `StartImage`, [Suivi](../../../tests/efi_cooperation/src/observation_dxe/utilisateurs.rs) interroge `OpenProtocolInformation` sur Root Bridge I/O puis PCI I/O, avant et après les consultations du collecteur existant. Il vérifie la couverture de chaque tableau et libère la copie EFI. Aucun nouvel usage de gestion, aucune fermeture d’un usage tiers, aucune lecture des données du disque ni des registres opérationnels pour le témoin. Aucune écriture de configuration.

Les numéros suivants désignent des valeurs opaques comparées **dans un même relevé**. Seuls 0 (nul), 1 (image du programme), 2 (fonction du disque) et 3 (pont) ont un rôle réservé. Les autres numéros dépendent de l’ordre de rencontre. Leur répétition sur deux démarrages ne lie pas les identités.

| Observation EFI | Faits aux deux bornes | Portée |
|---|---|---|
| Pont 3 | Agent 5 en `BY_DRIVER` sur 3, compte 1, et `BY_CHILD_CONTROLLER` sur 2, compte 1. Trois autres enfants 6, 7 et 8. `GET_PROTOCOL` sur 3, compte 5. | Même agent pour la gestion du pont et le lien vers la fonction ciblée. |
| PCI I/O de 2 | Agent 9 en `BY_DRIVER`, compte 1. Agent 10 en `GET_PROTOCOL`, compte 4. Contrôleur 2 dans les deux cas. | Un utilisateur de gestion et un autre usage déclaré. Leurs images chargées restent à identifier. |
| Consultations | Agent 4, contrôleur nul, `BY_HANDLE_PROTOCOL` de 1 à 2 sur le pont et de 6 à 7 sur l’enfant. Sommes par interface de 11 à 12. Aucune ligne au nom de 1. | Compatible avec les deux appels `HandleProtocol` existants. L’absence de ligne 1 ne rend pas l’observateur invisible au comptage. Le delta ne révèle ni l’identité de 4 ni l’appelant certain. |
| GCD | Un segment de type 3, plage [0x80000000, 0x80100000), attribut actif 1, capacités 0xc700000000026001. `ImageHandle` 11, `DeviceHandle` nul. | 11 diffère de 1, 2, 3 et des agents 4, 5, 9 et 10. Une éventuelle relation indirecte par Driver Binding n’a pas été mesurée. La catégorie v4 « autre » codée 3 ne désigne pas le pont 3. |

La référence locale EDK II `fbe0805b2091393406952e84724188f8c1941837`, `MdeModulePkg/Core/Dxe/Hand/Handle.c`, montre une explication possible. `CoreHandleProtocol` passe l’image du cœur DXE et un contrôleur nul. Les empreintes de cette source et de `Locate.c` sont conservées dans `agents/emission/references-edk2`. La filiation exacte du firmware chargé avec cette source et l’identité de l’agent 4 restent inconnues.

QMP `query-pci` confirme la fonction **0000:00:05.0**, 1af4:1001, et les ressources exposées par la VM, BAR0 E/S 0x6000 sur 128 octets et BAR1 mémoire 0x80000000 sur 4 096 octets. La traduction EFI du BAR1 est nulle. QMP ne décrit ni GCD ni les ouvertures. La couverture du BAR par le segment de 1 Mio ne désigne aucun enfant exclusif. L’enfant Ethernet synthétique 00:01.0 a une étendue de 128 Kio à la même base numérique dans un autre espace. Il garde sa [désignation et ses cinq protections](../v025-enfant-efi/README.md) indépendantes.

## Transport et contrôles

- La demande privée `OUV001` sélectionne `NETAM005` et `NETOB005`. Dans la page de 4 096 octets, le bloc réseau occupe les octets [0,456), DXE [456,936) et [OUVPCI01](../../../tests/efi_cooperation/ouvertures.rs) [936,2128). L’extension vérifie la génération, le défi du démarrage, l’édition, le relevé DXE scellé, la longueur et la queue inutilisée. Les éditions v3/v4 restent distinctes. Une liaison d’intégrité ne certifie pas le firmware.
- Le budget privé commun est de 64 lignes de 16 octets, jusqu’à quatre segments GCD et 140 étiquettes en comptant les quatre réservées. Les huit inventaires ont utilisé 7 + 3 + 7 + 3 lignes chacun. Une erreur de liste (étapes 1 à 4), de capacité (5), de prérequis DXE (6) ou d’ancrage (7) empêche l’usage d’un préfixe. L’information reste indisponible. Une liste vide observée avec succès est distincte. Un besoin supérieur exigerait une autre édition après revue des tailles. Rien ne tronque les comptes pour tenir dans le budget.
- Le [consommateur BSP](../../../tests/vtd_natif/constat_ouvertures.rs) reçoit uniquement des valeurs locales. Il vérifie les catégories DXE par segment, les rôles, les couples agent/contrôleur, les attributs, les comptes et les variations par clé indépendamment de l’ordre. Une seule hausse unitaire par interface sur une consultation par handle sans contrôleur est compatible. Ambiguïté, incohérence, contradiction et indisponibilité interdisent la conclusion concernée. L’observation reste séparée de la décision réseau du [vrai titulaire](../v025-remise-invite/README.md).
- Le [lecteur indépendant](../../../tests/vtd_natif/lire_ouvertures.py) recalcule les relations depuis les lignes EFI avant de comparer au BSP. Le [contrôle de série](verifier.py) vérifie séparément l’absence de l’image dans **tous** les agents. Le verdict BSP `autre` seul ne l’établit pas. Une copie où l’image est l’agent GET 10 en fournit le contre-exemple. Deux relevés concordants ne prouvent aucune continuité entre leurs bornes.

## Exécutions et limites

Un produit intégré `8ed4b8c7629504127893d2187184d74098e99232`, quatre séries Q35 x86_64 TCG, un vCPU, sans NIC. Chaque ligne couvre les deux familles TGP et ALX. Les totaux portent sur les deux familles ensemble.

| Édition et taille | Démarrages | Verdicts finaux du contrôle fermé | Mutations refusées par ISA hôte |
|---|---:|---|---:|
| v5, 384 Mio | 6 | 2 favorables, 2 titres concurrents refusés avant toute lecture MAC, 2 titres SEND révoqués au retour après décision initiale favorable | 5 468 |
| v5, 4 Gio | 2 | 2 favorables, premiers cadres à 0x140044000 | 1 818 |
| v4, 384 Mio | 2 | 2 favorables avec DXE seul | 1 056 |
| v3, 384 Mio | 4 | 2 favorables, 2 repères étrangers rejetés avant rapprochement des cartes, aucun constat DXE | 1 670 |

Chaque démarrage crée un Child Ring 3, PID 1, incarnation 1 et titre SEND propres à sa génération. Les 14 générations sont distinctes. Réservations de 258 pages TGP ou 259 ALX et cinq tables. Dans les parcours v5 arrivés aux lectures MAC interceptées, TGP utilise 4 poses et 16 mots, ALX 2 et 10. Deux refus interviennent après ces lectures. Voisin intact, ressources retenues, zéro publication DMA/IRQ du lot, armement, trafic ou restitution. Huit contrôles favorables sur quatorze ne donnent aucune admission physique.

La [projection NVS](../v025-continuite-nvs/README.md) couvre deux pages à 0x06100000, type EFI 10, attributs 15, pas 48, version 1. La vue générique du BSP indique NVS et les copies sont RO/NX. Sur v5 la carte du producteur puis celle transmise par Limine mesurent 5 904 puis 6 048 octets à 384 Mio, 5 712 puis 5 808 pour TGP et 5 616 puis 5 712 pour ALX à 4 Gio. Le placement haut concerne les cadres réservés. Le BAR et les deux pages NVS restent bas. Aucun résultat sur la dernière clé acceptée à ExitBootServices.

Sur chaque ISA Darwin ARM64 et x86_64 sous Rosetta, 39 essais PE, 28 BSP, 47 gestionnaire, 31 usages, 21 sonde, 62 réservation, 51 unité, 33 parcours et 76 cas de continuité. Les suites se recouvrent. Les 69 contrôles à froid ont été complétés par les relectures privées DMAR et trajets. Les 57 contrôles Python des lecteurs et lanceurs et les 10 tests de consolidation sont distincts des 10 012 mutations hors ligne par ISA. Les [contre-épreuves](../../../tests/vtd_natif/test_ouvertures.py) couvrent entre autres substitution du démarrage, agents, pont, enfant, observateur, multiples, saturation, troncature, comptes et ordre. Les 18 anciens journaux ont été relus à leur révision. Aucun ancien démarrage ajouté aux 14. Neuf verrous conformes, 48 sélecteurs préservés, trois contrôles de filiation, 13 + 13 exclusions et six compositions PE refusées.

**Corrections.** Sur une copie à double défaut, le lecteur examinait le rôle avant la borne d’identifiant. La priorité a été alignée sur le BSP et fixée par `test_priorite_sur_segment`. L’extraction du témoin v3 étranger présumait à tort que la seconde carte existait après le refus. [La régression](test_verifier.py) exige l’arrêt observé. L’inventaire initial des archives omettait les cinq sources et les deux fichiers Cargo du répertoire `sonde` à cause d’une exclusion de nom héritée. Le contrôle a arrêté le nettoyage avant tout retrait. Index initial conservé, sept références rétablies, 99 références pour 56 contenus relus. Chaque omission et une substitution sont désormais testées. Ces corrections concernent les lecteurs et les preuves. Le formatage de la projection a changé trois octets de métadonnées du PE de travail, section de code identique. Les essais ont utilisé le produit final vérifié.

Le comparatif à froid trouve 4 produits identiques sur 21, référencés sans copie supplémentaire. Les cinq images dépouillées comparées ont des écarts de données. Le modèle autonome diffère aussi sur 134 octets exécutables communs. Le témoin chargé concorde avec le résultat de `llvm-objcopy --strip-all`. Le diagnostic de chargement de `libLLVM.dylib` par `rust-objcopy` reste distinct. Aucune équivalence globale revendiquée. Le profil de collecte privé ne modifie ni le comportement des entrées PC ni la géométrie des allocations. Les tailles 16 à 128 Gio, ArmVirt, les profils réseau actifs et le menu complet n’ont pas été rejoués. La présente réception porte sur la collecte x86_64 et ses contrôles directs.

## Clôture du banc

Le verrou partagé a couvert chaque série séquentielle. Les quatre copies du magasin inactif ont été utilisées chacune dans une seule série puis retirées. PK, KEK, db et dbx vérifiés avant et après chacun des 14 démarrages, originaux inchangés. Le contrôle final n’a trouvé ni verrou détenu ni processus QEMU. Les contrôles de dépendances ont précédé le retrait des 14 images et des deux assemblages temporaires de ce lot. Les originaux et les assemblages protégés restent intacts.

Le volume libre passe de 234,93 à 235,19 Gio au scellement, minimum relevé 232,27 Gio. Le maximum relevé pour la construction du lot est de 2,97 Gio, puis OS-build revient à 9,99 Gio. Les archives passent de 142 167 468 à 142 223 720 Kio, soit +56 252 Kio sur le répertoire global. Le dossier privé représente 57 264 Kio. Les quatre chemins du noyau chargé partagent un même fichier. Le dépassement des 100 Gio d’archives demeure lié à la conservation des références et des historiques. Revoir les dépendances avant toute réduction.

Un chantier de réception, trois espaces parallèles réutilisés. Pour NovaOS, NovaKernel, NovaDrivers et NovaNet respectivement, 36/14/8/5 branches locales, 17/6/7/4 arbres et 1/1/1/0 références distantes enregistrées. Aucun décompte GitHub en ligne. Les lignées non publiées et les travaux antérieurs ou suspendus restent conservés. Les neuf verrous sont inchangés. Aucun push ni fusion.

## Conséquence pour Ethernet

| Dossier archivé | Premier manque et dépendances propres |
|---|---|
| Dynabook I219-V13, 00:1f.6 | Garde initiale DMA/IRQ authentifiée par la chaîne de démarrage et le moniteur de plateforme avant exposition. Délégation PI/GCD exclusive des pages par le gestionnaire, GET A117 à borner, ME/SMM et continuité du NVMe 58:00.0 sur unité partagée. |
| MSI E2400, 03:00.0 | Même première preuve, propre à ce démarrage. Attribution PI/GCD, GET A234 et BY_HANDLE A335, alias et trajets DMI/PEG, GM107 toujours bloquant, INTx masqué, maintien SATA/AHCI 00:17.0. |

Les [dossiers d’admission](../v025-garanties-admission/README.md) gardent 40 + 30 refus sur les alias. Le premier refus du lecteur et la première garantie de plateforme absente sont deux questions distinctes. A8 fermé, mandat physique 3 non engagé.

**Prochaine action proposée, non engagée.** Une répétition des inventaires du disque a épuisé sa valeur pour Ethernet. La relation Driver Binding → image reste vérifiable en laboratoire. La développer directement pour le contrôleur Ethernet émulé 82574L sur un banc isolé autorisé séparément. Réutiliser [les relations pont/enfant](../../../boot/passif-cible/transport.rs) et [les vérifications de liaison](../../../tests/efi_cooperation/src/retrait.rs) pour soumettre un graphe du même démarrage au veto commun avant transfert. Le critère est de conserver la multiplicité, d’exiger une identité d’image vérifiable et de refuser avant transfert, déconnexion ou lecture MAC si un utilisateur reste inexpliqué, une image manque ou seule la fenêtre parente est établie. Une observation négative reproductible est utile. Aucune extension du droit matériel n’en découle.
