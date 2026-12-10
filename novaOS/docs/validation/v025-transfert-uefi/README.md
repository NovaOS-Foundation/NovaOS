# Propriété UEFI et restitution Ethernet · v0.25.0

10 décembre 2026 · [English](README.en.md) · [Archives relues](archives.json) · [Sources et normes](sources.md) · [Qualification et rejeu](reproduire.md) · [Mesures](mesures.json) · [Manifeste](SHA256SUMS)

**Décision proposée à la MOE.** Autoriser la conception d’une remise ciblée par fonction sous garde continue. Conserver les deux refus physiques. Aucun producteur Live, appel de déconnexion ou droit supplémentaire dans ce lot. A8 fermé, v0.25.0 ouverte, gel `33bfa7c6` maintenu.

## Ce que les archives permettent maintenant de trancher

[Relecture reproductible](archives.py) du binaire de chaque rapport avec le décodeur NovaOS, comparaison intégrale au JSON, contrôle du SHA interne et des 32 empreintes des manifestes historiques. Cinq campagnes, 16 paires conformes. Les répétitions ne sont pas indépendantes. Les 9 376 enregistrements comptent les répétitions. Les anciennes collectes n’établissent aucune continuité avec [P25-1](../v025-passif-cible/resultats/README.md).

| Constat | Dynabook Tecra A50-J | MSI GE62 6QC |
|---|---|---|
| Rapports / contenus binaires distincts | 8 / 5 | 8 / 3 |
| Fonction et BAR enfant dans les descripteurs | I219-V13 00:1f.6, [84400000,84420000) | Killer E2400 03:00.0, [df100000,df140000) |
| Translation annoncée / ordinal racine local | 0 / 0 | 0 / 0 |
| DWORD 04 EFI puis lecture native après sortie, dans chaque rapport | 00100006 aux deux bornes | 00100007 aux deux bornes |
| PCI_IO sur la fonction dans P25-1 seulement | 43 ouvertures cumulées, dont DRIVER 1 et ENFANT 1 | 15, dont DRIVER 1 et ENFANT 1 |
| ROOT_BRIDGE_IO vers la fonction dans P25-1 | une ligne enfant, une ouverture | une ligne enfant, une ouverture |
| Agent de gestion et image DXE nommables | inconnus | inconnus |

La commande autorise la mémoire et la maîtrise du bus aux deux instants observés dans chacun des 16 rapports. Le bit BME ne mesure aucun trafic. On peut exclure une prise **déjà fermée** à ces bornes. Une fermeture intermédiaire, une réouverture et leur auteur sont indéterminés. Aucune écriture de commande n’est justifiée. Les descripteurs enfant donnent une étendue utile pour vérifier le titre. L’ordinal 0 n’identifie aucune image et ne se transporte pas d’un démarrage à l’autre.

### Qui fait quoi

1. Le producteur PI réserve la fenêtre de pont. Le pilote de bus peut publier PCI_IO sur l’enfant et ouvrir ROOT_BRIDGE_IO pour cet enfant. Ce lien explique une fonction possible du premier agent. Le descripteur enfant et la réservation parente ont des portées distinctes.
2. Sur PCI_IO, BY_DRIVER atteste une ouverture de gestion aux lectures. BY_CHILD_CONTROLLER décrit une autre relation vers un enfant à identifier. Rien dans les totaux ne dit si les agents sont identiques. Les 41 et 13 autres ouvertures ventilables en attributs 1/2/4 ne comptent pas des pilotes distincts. Aucune attribution à SNP, PXE, UNDI, au fabricant du BIOS ou à une image EDK II.
3. [Transport P25-1](../../../boot/passif-cible/transport.rs) et [réduction](../../../boot/passif-cible/sonde.rs). La paire racine/agent est comparée en mémoire aux bornes, puis omise de l’écran. Sur la fonction, les compteurs seuls subsistent. Deux agents de gestion différents successivement ouverts une fois donneraient les mêmes totaux. Les formats historiques conservent des ordinaux, classements et observations de ressources. Il manque la chaîne d’égalité vers DriverBindingHandle, ImageHandle, l’image mesurée et le contrôleur enfant du même passage.
4. Les inventaires Windows, DMAR et R05 renseignent topologie et unités. Ils ne donnent pas cette chaîne UEFI pour P25-1. Les photographies et leur transcription restent à leur portée initiale. Secure Boot désactivé pendant les deux diagnostics puis réactivé selon la MOA. Relecture intégrale des supports omise. Aucun nouvel accès aux supports. Le constat d’absence porte sur les pièces examinées.

Même l’identification complète du gestionnaire UEFI laisserait à établir l’exclusion des accès hors modèle de pilotes, dont SMM, moteurs de gestion et maîtres autonomes.

## Solutions de transfert à arbitrer

| Voie | Usage possible | Condition de décision |
|---|---|---|
| Remise coopérative ciblée avant ExitBootServices, recommandée | Sous garde **déjà effective**, obtenir les soldes de l’ancien gestionnaire, terminer ses enfants identifiés puis sa gestion de cette fonction. Préserver le pilote de bus, le pont et les voisins. | Tous les agents, dépendances, effets de Stop et callbacks de sortie sont connus. Refuser en cas de dépendance de démarrage, résultat partiel, reconnexion ou observation manquante. Aucun appel de ce type réalisé. |
| Source fermée dès l’origine | Une chaîne de démarrage vérifiable peut établir qu’aucun gestionnaire concurrent ne reçoit la fonction, ou maintenir une exclusion indépendante jusqu’au courtier. | Exiger la couverture depuis les premières pages de confiance et l’histoire complète des transactions. Aucun des rapports actuels ne montre une fonction déjà fermée. Une absence finale de pilote serait insuffisante. |
| Garde héritée sans interruption | Garder une traduction restrictive prouvée, ou une couverture matérielle équivalente déjà établie, pendant la relève. Permet de différer la prise active jusqu’après la sortie. | Vérifier les protections réellement installées, leurs auteurs et chaque trajet. Le maintien d’un gestionnaire inconnu ou d’une table opaque interdit la prise. Arbitrage requis avant tout producteur physique. |
| Sortie UEFI seule, ouverture exclusive seule, arrêt réseau seul, désactivation globale des ponts | Inadéquats ici | Ne couvrent pas ensemble l’origine, les initiateurs persistants, le drainage et la préservation des voisins. Écarter ces raccourcis. |

Une preuve technique indépendante peut remplacer une déclaration OEM. Sans protection préexistante démontrée ni racine de confiance équivalente, le noyau ne peut pas exclure rétrospectivement une modification de ses premières pages. Cette insuffisance de preuve ne démontre pas une incompatibilité définitive des PC.

### Enchaînement nécessaire dans NovaKernel et le chargeur

- **Origine.** Lier une génération unique à la machine, au démarrage, à l’image vérifiée, aux pages du chargeur, du noyau, des tables et des preuves elles-mêmes. Exiger une garde vérifiable avant leur première utilisation. Inventorier unités, groupes, alias, routes, réservations, caches, droits et voisins. Couvrir les chemins qui ne traversent pas VT-d séparément. Préserver mémoire réservée et services indispensables.
- **Avant la dernière carte EFI.** Sous exclusion des nouvelles soumissions, prouver la fin des anciens agents, des prêts, des IRQ et des transactions. Distinguer repos du moteur, écritures postées, invalidations de contexte, IOTLB et caches de périphérique applicables, purge des routes et notifications tardives. Chaque retour doit identifier la portée, la génération et le point de fin. Une temporisation ne fournit aucune preuve positive.
- **Sortie et reprises.** Terminer les inspections susceptibles d’allouer avant la dernière carte. Une clé périmée invalide le lien à cette carte. Après la première tentative de sortie, limiter la reprise aux services mémoire admis et à la nouvelle tentative. Ne pas rouvrir des protocoles pour réparer le dossier. Seule une garde indépendante couvrant sans trou les notifications, les reprises et la sortie réussie permet de rattacher la nouvelle carte. Sinon refuser. Aucun appel Boot Services après succès. Garder indisponibles les pages encore exposées.
- **Recouvrement.** Contrôler sous autorité privilégiée les registres et tables effectifs, destinations IRQ et témoins des voisins. Maintenir l’ancienne protection jusqu’à démonstration de la nouvelle et du drainage requis. Si la continuité dépend de PMR, prouver activité, bornes, couverture de toutes les unités pertinentes et absence de conflit RMRR. Une capacité annoncée, un état PRS isolé ou une table DMAR ne suffisent pas. Aucune substitution globale de racine partagée.
- **Titre consommable une fois.** Raccorder après revue le producteur de garde au modèle `remise_plateforme.rs`, à `hardware/physical_dma/natif.rs` et à `memory/delegation_mac.rs` de NovaKernel. Conserver les contrôles Froide et Dormante. Le modèle protégé RAM ne crée aucune origine Live. Le titre de lecture du seul enfant dans `mac_passif.rs` ne confère pas d’écriture, DMA ou IRQ. Toute admission active ultérieure demande une autorité distincte et un retrait démontrable. À la perte de garde, refuser la suite, isoler les ressources incertaines, bloquer leur réemploi et signaler toute impossibilité de garantir le confinement.
- **Fin du nouveau bail.** La remise par l’ancien gestionnaire, le repos du contrôleur et la restitution après le bail NovaOS sont trois décisions séparées. Le noyau conserve les ressources tant qu’un prêt, une IRQ ou une écriture peut subsister. Les soldes du pilote servent de rapprochement.

## Chemin critique par PC

**D en premier.** Le classement PI est passé de 1 à 4097 entre deux générations de lecteur. La [preuve du pont](../v025-courtier-passif/physique.md) relie le producteur de la fenêtre [6a000000,84420000) à une image de services de démarrage compatible avec les entrées du pont. Le nom, le condensat et l’identité du gestionnaire de la NIC n’en découlent pas. LGMR inactif écarte un conflit aux instants P25-1. Vérifier la délégation des 32 pages enfant, décodeurs et alias, avec plan minimal actuel 0/2/3/5. FED91000 avait RTPS acquis et TES nul. Aucune autorisation de suivre ou remplacer la racine. Préserver NVMe et réservations. Exiger continuité initiale, maîtrise SMM/ME et partage MAC/PHY, portée SWFLAG, histoire D3 et révision applicable. Ensuite seulement qualifier sur dossier la prise fermée, puis le cycle TGP actif borné et sa restitution.

**M toujours obligatoire.** Les quatre rapports de remise avec diagnostic MAC conservent le veto GM107. Aucune attribution PI enfant équivalente démontrée. La géométrie MSI-X P25-1 sépare la page utile +1000 des pages +2000/+3000 à exclure intégralement. Elle ne décide pas le routage. Établir d’abord sur pièces la séparation bidirectionnelle A113, autres branches PCH, DMI, PEG et GM107, incluant fenêtres locales, alias et écritures postées. Exiger le maintien vérifiable des filtres. Contrôler les particularités ACS par révision. Préserver SATA, GPU et réservations. Ensuite seulement instruire le même transfert ciblé, vérifier MSI et retrait ALX avec INTx masqué, sans repli en absence de MSI. Une garde mémoire seule ne couvre pas le P2P. Les 30 sens M et 40 sens D demeurent refusés.

**Pour chaque PC**, après résolution de ces conditions et qualification de la reprise, une décision distincte devra couvrir une image épinglée, un pair isolé, un seul échange identifié et les critères d’arrêt. Rapprocher soumission, complétion locale, réception et réponse du pair, réception locale, IRQ, retrait et invariants des voisins. Une seule réussite réseau ne qualifierait pas le transfert.

## Observation complémentaire éventuelle

Chercher en priorité une pièce de plateforme existante attestant la garde précoce et ses transitions. Pour M, obtenir aussi la matrice de routage applicable. Sans ces pièces, une nouvelle photographie de compteurs aurait peu de valeur.

Si une résolution dynamique des agents reste nécessaire, soumettre un diagnostic **distinct** avant toute collecte. Sur le même passage, associer des identifiants locaux non réutilisables à chaque handle. Conserver les lignes des deux protocoles avec attribut, nombre, agent et enfant, protocoles effectivement offerts sur les enfants, correspondance Driver Binding → image chargée → chemin et identité vérifiée, producteur PI, descripteurs GCD parent et enfant, période et états avant/après observation. Distinguer les ouvertures de la sonde, libérer ses allocations, contrôler les changements de carte et signaler les identités ambiguës. Ne déclencher ni connexion, recherche active de pilote, ouverture exclusive, arrêt de pile, ni accès aux registres pour résoudre un nom. Une absence de service GCD accessible par une voie approuvée laisse la donnée inconnue. Aucun pointeur brut à publier. Cette observation déciderait si une fermeture sélective est concevable. Elle ne reconstruirait pas les démarrages antérieurs ni la garde initiale.

## Travail livré sans changement d’architecture

NovaDrivers vérifie les retours du courtier RAM des deux profils et consomme le cycle avant de proposer un solde. NovaOS épingle ce successeur, vérifie les refus, relit les archives et conserve les preuves. NovaKernel reste inchangé. Aucun changement de NovaSDK, NovaNet ou de l’ABI. Voir la [qualification](reproduire.md) pour le défaut du lecteur, les exécutions et leurs limites.

**Arbitrage demandé.** Valider ou écarter la conception d’une remise coopérative ciblée sous garde héritée vérifiable, avec priorité aux pièces de continuité D et de séparation M. Réserver toute instrumentation de plateforme et tout transfert réel à une décision ultérieure. Aucun essai PC demandé maintenant.
