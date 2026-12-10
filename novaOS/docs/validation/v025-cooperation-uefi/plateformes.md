# Décisions par plateforme · Platform decisions

[FR](README.md) · [EN](README.en.md) · [Archives et associations](../v025-transfert-uefi/README.md) · [Diagnostic P25-1](../v025-passif-cible/resultats/README.md)

La relecture des 16 couples binaires et JSON de cinq campagnes concorde avec le relevé précédent. Huit rapports par PC, cinq contenus distincts D et trois M. BME est permis aux deux bornes de ces rapports. Aucun historique continu entre ces bornes. P25-1 est un passage distinct. Les deux marqueurs de fin, câbles débranchés, arrêt après 90 secondes et retour normal sont acquis dans leur portée. Secure Boot désactivé puis réactivé selon la MOA. Relecture intégrale du support omise. Aucun rattachement de handles entre démarrages.

## Dynabook Tecra A50-J · I219-V13 / TGP

- 00:1f.6, 15fc/20. P25-1 compte 43 ouvertures PCI_IO dont une gestion et une relation enfant. Une ligne racine vers NIC. Les autres ouvertures doivent être attribuées avant de pouvoir les exclure du périmètre. Aucun agent ni binaire DXE identifié.
- BAR0 84400000, étendue historique 128 Kio. LGMR inactif à la lecture. Établir le titre enfant, les décodeurs fixes et les pages nécessaires. Une réservation PI parente ne suffit pas. Préserver notamment les pages, routes et réservations NVMe sur l’unité partagée.
- L’observation RTPS=1 et TES=0 ne démontre aucune traduction protectrice active à cet instant. Obtenir une preuve de couverture effective dès les premières pages, incluant la transition, les éventuelles protections alternatives et les pouvoirs SMM, ME, MAC et PHY. Les 40 directions restent refusées.
- Priorité documentaire. Chercher une preuve liée à la carte, au stepping et au firmware exacts. Vérifier la fermeture des anneaux, la restitution des droits et les conditions du profil cuivre sans reset supposé sûr. Aucune première émission admissible.

## MSI GE62 6QC · Killer E2400 / ALX

- 03:00.0, e0a1/10 derrière A113/f1. Quinze ouvertures PCI_IO dont une gestion et une relation enfant. Une ligne racine vers NIC. Même inconnue sur les agents.
- BAR0 df100000. Table MSI-X et PBA observées à +2000 et +3000, hors page +1000. Les exclure des délégations. Cette séparation de pages ne tranche aucune route P2P.
- Exiger la couverture DMA initiale et le contrôle des agents persistants. Établir dans les deux sens les trajets, alias, filtres effectifs et décodeurs PCH, DMI, PEG et GPU. Préserver SATA. Les 30 directions restent refusées. Aucune dérogation ACS. Veto GM107 maintenu.
- Sans séparation démontrée, aucune prise. Ensuite seulement qualifier la remise et la livraison MSI avec INTx masqué, y compris absence de livraison, drainage et rétention. Aucun repli implicite.

## Collecte éventuelle soumise à arbitrage

Les archives examinées ne permettent pas de nommer les gestionnaires. Rechercher d’abord une pièce existante du même firmware qui relie ces objets et borne les pouvoirs hors UEFI. Une preuve technique équivalente est recevable. Une nouvelle observation ne se justifie que si elle décide de l’adéquation du profil sélectif ou identifie une dépendance qu’il doit refuser.

1. Décision distincte avant préparation opérationnelle. Identifier PC, version et configuration du firmware, provenance de l’image, protocole de retour et autorité d’observation. Définir les lectures admises. Aucun changement de configuration. Toute gestion de support relève exclusivement de la MOA.
2. Dans un seul démarrage passif, numéroter localement chaque handle sans publier d’adresse. Relever les lignes complètes de la racine vers la fonction et de PCI_IO, agent, attributs, nombre, contrôleur et enfants. Résoudre chaque agent vers DriverBindingHandle puis ImageHandle et LoadedImage, chemin, mesure vérifiable et provenance de la référence indépendante. Nom et chemin seuls restent déclaratifs. Relever les protocoles enfants et dépendances de démarrage. Une image mesurée après relocalisation exige une comparaison appropriée. Refuser toute attribution incertaine.
3. Si déjà accessibles par une interface autorisée, relever les descripteurs parent et enfant avec allocateur, appareil, intervalle et attributs. Sinon classer inconnus. Consigner les ouvertures de la sonde, allocations, libérations et variations de carte. Refaire la comparaison sous la même exclusion. Arrêter en cas de perte, modification inexpliquée, sortie tronquée ou résolution ambiguë. Garder la preuve minimale hors disques internes selon la procédure approuvée.
4. Aucun appel de connexion, déconnexion, ouverture exclusive, arrêt de pile, manipulation de registre ou activation. Aucun appel de protocole après tentative de sortie EFI. Cette collecte ne prouverait ni l’histoire DMA, ni l’absence d’agent caché, ni les soldes de retrait. Aucun nouvel essai demandé à présent.

**Avant un premier échange sur chaque PC**, qualifier un producteur réel sous garde préalable, le transfert et la restitution sur le profil exact. Soumettre séparément une image, un pair isolé, un échange borné, les critères d’arrêt et le retour. Distinguer complétion locale, réception et réponse du pair, réception locale, IRQ, retrait et invariants des voisins.

## English decision record

Sixteen binary and JSON pairs across five campaigns matched the previous record. Eight reports per PC, five distinct D and three distinct M. Bus mastering was permitted at both sampled boundaries. P25-1 is separate. Both end markers were reached with cables disconnected, shutdown after 90 seconds and normal return. The operator reports Secure Boot off and later restored. Full medium readback was omitted. Never correlate handles across boots.

- Dynabook 00:1f.6 reported 43 opens. LGMR was inactive at observation. Establish child title for the 128 KiB BAR, fixed decoding and NVMe preservation. RTPS set with TES clear requires independent evidence of effective protection from the first trusted page through retirement. Bound SMM, ME, MAC and PHY authority. All 40 directions remain refused. Prioritize exact platform evidence, ring flush and ownership retirement.
- MSI 03:00.0 reported 15 opens. Exclude MSI-X table and PBA pages outside +1000. Prove early protection and persistent agent control, both routing directions across PCH, DMI, PEG and GPU, aliases, decoders, filtering and SATA preservation. All 30 directions remain refused. No ACS exception. GM107 veto stands. Require MSI delivery or safe retention with INTx masked.
- Each PC shows one managing open, one child open and one root relation. Neither image is identified. Seek existing exact evidence first. Only if the result decides profile eligibility, submit a separate passive observation for approval. Record platform, configuration and observer provenance. In one boot assign local handle IDs, record every relation, count, attribute, controller, child and dependency, resolve bindings to measured loaded images against independent references, accounting for relocation. Record available parent and child resource titles. Track observer effects and repeat under exclusion. Stop on change, ambiguity, loss or truncation. No state-changing driver or register operation. No protocol access after the first exit attempt. Keep minimal private evidence off internal disks. Only the owner handles media.
- This cannot reconstruct earlier DMA coverage, hidden authority or terminal drainage. Equivalent evidence is welcome. Require a real guarded producer and retirement before proposing an independently authorized single exchange with pinned image, isolated peer, explicit stop and recovery criteria. Observe local completion, peer delivery and reply, local reception, interrupts, retirement and neighbours separately.
