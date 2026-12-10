# Décision proposée · Collecte passive complémentaire uniquement

**Aucune intervention autorisée.** Le rejeu des seize couples binaire/JSON des cinq campagnes concorde avec le relevé précédent. Aucun ne résout l'identité complète des deux gestionnaires. Les nombres de P25-1 sont des ouvertures, plusieurs peuvent concerner un même agent. Ne pas importer les handles d'un autre démarrage. Conserver les [limites de P25-1 et des archives](../v025-cooperation-uefi/plateformes.md), dont Secure Boot désactivé pendant le diagnostic puis rétabli selon la MOA et absence de relecture intégrale du support. Aucun nouvel essai ici.

## Question qui justifie la collecte

La gestion de la NIC se réduit-elle à un binding identifiable avec un enfant terminal indépendant du démarrage, sans autre pouvoir connu après prise en compte des voisins ? Le banc vient de montrer deux causes de refus distinctes. La disparition de l'enfant peut laisser son gestionnaire ouvert. Même après disparition des deux relations principales, une ouverture auxiliaire peut subsister. Il faut donc rechercher aussi les **autres protocoles ouverts par les mêmes agents**.

Chercher d'abord une pièce existante liée à la révision exacte qui répond à cette question. À défaut, soumettre une acquisition commune limitée à la base de handles avant toute transition. Elle n'autorise jamais seule la prise. Aucune image physique livrée. Aucun accès aux supports par Codex.

| Observation nouvelle, sur un seul démarrage | Décision permise |
|---|---|
| Révision de plateforme et empreinte de l'observateur. Numérotation locale bijective des handles. Rattacher la cible au chemin PCI et à la racine dans cette même observation. | Écarter une confusion de cible ou de génération. Le BDF sert uniquement de clé. |
| Pour racine, contrôleur et descendants, relever protocoles, agent, contrôleur associé, attributs et OpenCount de chaque ligne. Résoudre chaque BY_CHILD_CONTROLLER et son parent gestionnaire. | Distinguer une cible terminale, un bus partagé et un graphe incomplet. Choisir le triplet candidat ou refuser la forme à enfant unique. |
| Pour les mêmes agents, recenser les autres ouvertures dans la base, y compris les protocoles privés. Rechercher une dépendance du chemin de démarrage, du stockage ou d'une console. | Détecter un pouvoir auxiliaire ou un arrêt qui toucherait un voisin. Refuser avant toute déconnexion si sa portée reste inconnue. |
| Résoudre chaque DriverBindingHandle et ImageHandle séparément, parent LoadedImage, chemin de provenance ou GUID de volume, taille et appartenance des rappels à l'image. Identifier les autres bindings de cette image. | Choisir le handle du binding exact, déterminer le partage et orienter la revue de Stop. Un nom ou une adresse ne suffit pas. |
| Rapprocher d'une mesure existante de l'image source, avec algorithme, étendue, ordre de chargement et référence indépendante de la même version. Conserver « inconnue » en l'absence de correspondance. | Distinguer déclaration et provenance. Ne jamais comparer directement un PE relogé à son fichier. |
| Si un descripteur PI est déjà disponible en lecture documentée, relever uniquement titre enfant, allocateur, appareil, intervalle et attributs associés à la BAR. | Établir si le titre couvre les pages visées. Une allocation globale parente laisse l'exclusivité ouverte. |

### Procédure à soumettre séparément

1. Définir hors machine le schéma, les bornes, la version de l'observateur et les effets autorisés. Limiter la sortie à des identifiants locaux, attributs, décomptes de complétude, empreintes et motif de refus. Garder les détails en privé. Aucune collecte de secrets ni copie d'image constructeur.
2. En cas d'autorisation ultérieure, exploiter uniquement les métadonnées déjà exposées par les services de démarrage. Localiser les handles, énumérer les protocoles et interroger OpenProtocolInformation. Ces services peuvent allouer des tampons et modifier la clé de carte. L'accès aux interfaces peut ajouter des ouvertures. Identifier séparément l'observateur, libérer ses seuls tampons et fermer uniquement ses propres ouvertures fermables. Aucune invocation de Supported, Connect, Stop, Disconnect, accès registre ou sortie EFI de test. Aucune modification de configuration.
3. Relever deux fois les relations pertinentes en tenant compte des effets attribuables à l'observateur. Sans exclusion démontrée, deux instantanés concordants restent ponctuels. Refuser sur troncature, mutation inexpliquée, image non attribuable, cycle ou dépendance non résolue. Restituer sur écran avec pages numérotées et empreinte du relevé. La MOA seule documenterait ces écrans et le retour. Aucun journal sur disque interne.
4. Si le graphe correspond au profil, préparer seulement une revue du transfert ciblé et des soldes indépendants. S'il diffère, soumettre le besoin d'un autre profil. En l'absence de preuve de protection initiale, aucun appel actif. Ne pas refaire les lectures LGMR, MSI-X, les simples totaux ou les campagnes photographiques antérieures.

## Dynabook Tecra A50-J en premier

I219-V13 / TGP, 00:1f.6, 15fc/20. Les 43 ouvertures PCI_IO incluent une gestion et une relation enfant. Une ligne racine vers NIC. Agents inconnus. Le constat LGMR inactif reste ponctuel. Pour la BAR 84400000 de 128 Kio, distinguer l'allocation parente du titre enfant et des décodeurs fixes. La collecte décide du profil de gestion et éventuellement du titre disponible.

Avant tout échange, établir la garde dès les premières pages. RTPS observé avec TES nul ne prouve aucune traduction active protectrice. Il faut une couverture effective vérifiable, continue à travers les reprises EFI, une borne sur SMM, ME, MAC et PHY et la conservation des réservations, traductions et IRQ NVMe. Les 40 directions restent refusées. Ensuite seulement qualifier sur le profil exact l'arrêt de l'ancien gestionnaire, les transactions résiduelles et invalidations, l'exclusivité, la négociation cuivre, le vidage des anneaux et la restitution.

## MSI GE62 6QC

Killer E2400 / ALX, 03:00.0, e0a1/10 derrière A113/f1. Quinze ouvertures PCI_IO, mêmes catégories unitaires et une ligne racine vers NIC. Agents inconnus. Préserver SATA. Les pages table et PBA MSI-X à +2000 et +3000 de df100000 sont exclues de la délégation de +1000. Cette géométrie ne règle aucune question de routage.

Même exigence de garde initiale et de maîtrise des agents. Les 30 directions restent refusées. Établir séparément les trajets réciproques, décodeurs, alias et filtres PCH/DMI/PEG/GPU. Aucune dérogation ACS/P2P. Veto GM107 maintenu même si le graphe EFI est simple. Qualifier ensuite le retrait et la livraison MSI avec INTx masqué, y compris la non-livraison et la rétention sans repli.

Pour les deux PC, toute preuve technique équivalente et applicable est recevable. Une énumération passive ne peut établir ni le passé DMA, ni tous les agents persistants, ni le drainage futur. Le prochain incrément logiciel utile est un lecteur borné de cette fermeture des relations, avec attribution des effets de l'observateur, d'abord confronté aux deux images OVMF et à un binding distinct de son image. Après levée des préconditions, qualifier le passage à un noyau autonome avec capteurs réels. Soumettre séparément le premier échange borné avec pair isolé, image identifiée, observations des deux extrémités, IRQ, contrôles des voisins, critères d'arrêt et retour.

## English decision record

No intervention is authorized. Sixteen archived binary/JSON pairs match the prior record. Neither manager is identified. P25-1 counts are opens, with one management row, one child relation and one root-to-NIC row per PC. The operator reported Secure Boot off during P25-1 and restored afterwards. Full medium readback was omitted. Never join handles across boots.

Seek existing evidence first. If necessary, request a separate metadata-only observation before any transition. Bind local handle IDs to the exact platform, observer hash, PCI path and root. Resolve opens by protocol, attributes, count, agent, controller and child. Follow the same agents across other protocols to find auxiliary rights and boot, storage or console dependencies. Resolve binding handle, image handle, parent, provenance path or firmware volume identifier, callback ranges and other bindings independently. Compare source measurements with matching trusted references, accounting for relocation. Read existing documented PI metadata only where available to distinguish child title from parent allocation.

Account for buffer allocation, map changes and observer opens. Release only observer-owned resources. Compare two snapshots, flag ambiguity, change, truncation or absent provenance. Matching snapshots cannot prove continuity. No driver callbacks, disconnect, register operations or exit attempt. Propose numbered screens with digest for private operator recording, no internal disk log. No repeat of prior register observations. Only the owner handles media. A simple graph would justify review of a candidate triplet. A shared, incomplete or different graph requires refusal or a separately reviewed profile.

Dynabook first, I219-V13 at 00:1f.6 with 43 opens. LGMR was inactive at sampling. Resolve child title and fixed decoding of the 128 KiB BAR at 84400000. RTPS with TES clear requires independent effective early coverage. Preserve NVMe, constrain SMM/ME/MAC/PHY, resolve 40 refused directions and verify copper negotiation and ring retirement.

MSI E2400 at 03:00.0 behind A113 with 15 opens. Keep MSI-X pages +2000/+3000 out of +1000 delegation. Preserve SATA. All 30 directions remain refused. Prove bidirectional decoding, aliases and filtering through PCH/DMI/PEG/GPU. No ACS/P2P exception. GM107 veto stands. Require safe MSI delivery or retention on non-delivery with INTx masked.

Both need continuous early protection through retries and retirement, bounded persistent agents, independent drain and invalidation evidence. Equivalent applicable technical evidence is welcome. Next implement bounded relationship closure with observer accounting and test a separate binding handle under OVMF. Require standalone handoff with real sensors before requesting a separate bounded exchange with pinned image, isolated peer, observations at both ends, IRQ, neighbour checks, stop and recovery criteria.
