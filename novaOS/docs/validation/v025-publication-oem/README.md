# v0.25.0 — Publication conditionnelle d'une réservation Ethernet

11 décembre 2026 · [English](README.en.md) · [Recette](reproduire.md) · [Résultats et empreintes](resultats.json)

**Fonction 2 partielle.** Après la [réservation](../v025-reservation-oem/README.md) et le [dépôt noyau](../v025-titulaire-oem/README.md), le superviseur dispose maintenant d'une transition privée vers les contextes DMA puis la route remappée. Le code de cette transition s'exécute sur hôte avec une unité représentée. Aucun implémentant natif ne fournit l'autorité. Aucune VM ni machine physique n'a publié ce lot OEM.

## Qui décide et à quel instant

NovaKernel, `novaOS/kernel/src`, révision `0ba3c14ae30ef643833912215eaeffddab92cc09`.

1. Dans `sched/process/ipc/mod.rs`, `depot_prive::publier_oem` exige les IRQ ouvertes, l'enfant du noyau et le canal du titulaire. Le dépôt vérifie le titre issu des capacités, reste occupé et prête le reçu à la pile du superviseur en état `Verification`. Deux emprunts mutables exclusifs portent sur l'autorité et son lot jusqu'au retour. Un tiers ou un deuxième appel ne peut pas obtenir le reçu.
2. Dans `hardware/physical_dma/natif.rs`, `reservation::Recu::publier` prélève les alias épinglés avant le mutex UNITES. Le profil réservé admet le seul RID de la cible. Sous UNITES, contrôle du jeton, du démarrage, du propriétaire, de l'incarnation, de l'époque, des identités PCI et de l'unité, du DID, des tables, des traductions et permissions de toutes les pages. Le vecteur réservé 0x56 doit être unique, l'index libre de concurrent dans les 256 entrées de l'unité et la destination admissible. Ces limites viennent du profil actuel. Aucun quota changé.
3. `Publication<K>` étend `port_oem::retrait::Autorite`. Le fournisseur doit épingler une provenance authentifiée, la liaison entre démarrage de 16 octets et remise de 32 octets, la garde continue et le droit explicite de publier ce lot. Il doit maintenir le veto de la remise protégée. La cohérence des champs, le reçu, une délégation passive et la réponse du vérificateur ne démontrent aucune de ces propriétés. Le noyau choisit la phase et présente la clé, le lot, le canal, la cible, la destination et les mappings ordonnés. Il vérifie aussi la stabilité du BAR non nul sans débordement, la cible, la disponibilité IRQ et la garde. Le sceau est privé. Seul le banc de test dispose de l'alias de ce sceau.
4. La garde de l'ordonnanceur est relâchée avant UNITES. Les consultations sous UNITES sont bornées et n'autorisent ni allocation, ni IPC, ni reprise de verrou par le fournisseur. Seul le noyau reprend brièvement la garde pour vérifier le processus, son espace et le titre. Après la seconde lecture de la réservation, le passage à `Exposition` sérialise la fermeture **avant** la première écriture possible. Si la fermeture a gagné, le dépôt reprend le reçu et tente le solde privé contrôlé. Un refus d'autorité seul laisse la réservation privée. Une incohérence des tables entraîne la conservation.
5. Le domaine reste en quarantaine pendant les écritures. `publier_contextes` publie le contexte et invalide contexte et IOTLB. `publier_route` écrit l'IRTE et invalide le cache d'interruptions. Chaque étape attend son WAIT, relit l'unité, recontrôle l'autorité et vérifie le titulaire avant de poursuivre. Un échec après exposition possible conserve les ressources, y compris si le retour du processus est déjà intervenu. Aucun destructeur ne restitue les cadres. Au succès, le marqueur OEM reste installé. `chercher` interdit aux anciens chemins d'utiliser ce domaine et la clôture du dépôt le conserve. Il manque encore le retrait actif OEM. Une route publiée dans le modèle ne prouve aucune livraison IRQ.

## Résultats hôtes

Darwin ARM64 et x86_64 sous Rosetta, par architecture. Le banc compile le module natif du fournisseur et le corps du dépôt, adapte dix conditions de cible du dépôt et ajoute une sonde d'annulation réservée au test. Les processus, l'ordonnanceur, l'allocateur, les écritures de service, les réponses WAIT et l'autorité sont représentés. La fermeture est injectée selon un ordre déterminé, sans concurrence réelle. Les tests exécutent le contrôle, les écritures et les relectures du chemin de production.

| Cas par famille | Effet observé sur le lot | Solde |
|---|---|---|
| Autorité absente, tiers, veto, mauvais démarrage, époque, incarnation, titulaire, dernière page, suivi IRQ, clé, alias ou destination | Aucun dépôt de service, refus répétés, ancienne demande refusée après fermeture | Annulation contrôlée, 263 cadres TGP ou 264 ALX |
| Mort injectée pendant la vérification | Fermeture avant exposition, zéro dépôt | Même rendu unique |
| Dernière table privée altérée | Aucun contexte publié, conservation dès le contrôle initial | Zéro rendu |
| Veto, WAIT absent, relecture altérée ou fermeture à la commande de contexte | Contexte présent, aucune route, queue à 48 octets | Zéro rendu |
| Mêmes quatre pannes à la commande de route | Contexte et route présents, queue à 80 octets | Zéro rendu |
| Accord aux trois bornes | Deux WAIT frais, contexte et route relus, moteurs fermés, fermeture après publication | Zéro rendu, retrait actif indisponible |

Chaque cas terminal conserve les 258 ou 259 pages utiles et les cinq cadres de tables. Le banc contrôle les écritures du SID 8, DID 1, index 6, la stabilité des comptes, du contexte, de la route et du contenu du voisin SID 24, DID 3, index 5. Il tente une seconde publication, l'annulation privée directe, la réouverture et le retrait fermé. Le contrôle sans configuration de test refuse l'accès au sceau et à son alias (E0603, E0405). Le conflit d'emprunt E0502 reste vérifié.

## Non-régression et limites

* Par ISA hôte, 31 tests du banc de réservation et de ses dépendances, dont quatre nouvelles fonctions de test, 51 VT-d, 32 passifs et 55 Ethernet ordinaires. Le rejeu ciblé de `prise_sous_remise` est compris dans les 55. Les deux tests à entrées privées sont exécutés séparément par les lecteurs DMAR et trajets. Les neuf verrous sont contrôlés, seul NovaKernel évolue. Les deux tests des chaînes successeurs, les 48 sélecteurs, les 12 paires de fiches FR/EN, les 40 refus Dynabook, les 30 MSI et le veto GM107 restent conformes.
* Deux démarrages NET4 à 384 Mio pour les signaux du dépôt commun. Q35 Ring 3 et ArmVirt/GICv2 EL0 exécutent les processus et PORTAL avec des ressources de laboratoire. Par ISA, fermeture, sortie normale, mort imposée et révocation rendent ensemble 2 076 cadres. Les deux pertes de garde injectées en conservent 519. Les dix autres cycles par ISA ont chacun 410 TX et 404 RX avec le pair logiciel, IPv4/IPv6, DHCP, DNS, UDP et TCP. Le lecteur rapproche les empreintes des dialogues entre ISA. Par série, 793 mutations NET4, 30 d'isolation, 54 de pages et 20 de notifications refusées hors ligne.
* Trois démarrages Q35 supplémentaires à 384 Mio pour la recherche de domaine modifiée. Le 82574L émulé et le témoin SATA sont vérifiés. Deux retraits de huit cadres par profil nominal, huit cadres communs pour `multi-reprise` et huit nouveaux pour `multi-neuf`. Dans `retard`, une attente purgée, dette de un conservée, aucun rendu, huit cadres retenus et reprise refusée. Les copies inactives sont retirées sous verrou et les contrôles des bases sont effectués à chaque démarrage.
* Aucun nouveau placement, allocateur ou calcul de traduction selon la taille de RAM. Les points 4, 16, 32, 64 et 128 Gio ne sont pas rejoués. Aucune mesure de pression. Le relais autonome NVMe/AHCI de `main.rs` et `hardware/mod.rs::relais` prend la suite du lot EFI fermé avant l'arrêt du banc, hors dépôt et recherche de domaine modifiés. Les sources de ce parcours sont identiques au témoin. Ses résultats restent historiques, sans attribution aux nouveaux binaires. Aucune exécution des menus physiques.

## Ce qui reste à faire

1. **Autorité.** Fournir la garde continue et la liaison authentifiée des identités du démarrage avec un droit de publication. Le chemin A8 conserve `relever_avec_titre(None)` avant le premier accès MAC.
2. **Ressources.** La transition privée est testée. Il manque son appel sous autorité réelle, ses observations sur unité admise et son retrait actif.
3. **Transport.** Les plans de famille existent. Les accès MAC/PHY actifs et l'armement des files OEM restent absents.
4. **Acquittements.** Produire les observations réelles ordonnées de repos, de drainage DMA et de synchronisation IRQ.
5. **Pilote.** La fermeture arbitre la transition. Reste à relier le lot actif aux attentes, notifications, prêts et révocations.
6. **Parcours complet.** La prise et restitution sans émission, puis l'échange physique, restent à raccorder et qualifier sous autorisation distincte.

[Garanties par machine](../v025-garanties-admission/README.md). Dynabook demande la garde initiale, l'exclusivité du BAR, la maîtrise des agents et de la remise avec NVMe préservé, le repos MAC/PHY et SWFLAG. MSI exige sa propre garde, les trajets bidirectionnels incluant GM107, l'exclusivité, le maintien SATA, le repos ALX et la livraison et purge MSI avec INTx masqué. Cause du MSI 3/4 inconnue. Mort entre consommation TX et DD et fin matérielle d'une ancienne opération DMA/IRQ après scellement non exercées. A8 fermé, v0.25.0 ouverte. Mandat 3 non engagé.
