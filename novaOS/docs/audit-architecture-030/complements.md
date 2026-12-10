# Examens complémentaires des 31 domaines partiels

[FR](complements.md) · [EN](complements.en.md) · [Audit](README.md)

Proposition pour arbitrage. Le rapport et la matrice du lot 2 restent datés à leur révision. Chaque ligne précise la prochaine vérification à effectuer et la pièce attendue. Les liens renvoient aux sources, dépendances, priorités et hypothèses de charge existantes. Aucune campagne supplémentaire ni modification de la feuille officielle ne découle de cet inventaire.

| Domaine | Examen et critère à documenter |
|---|---|
| [PF](matrice.md#pf) | Croiser MCFG, DMAR, IORT et Device Tree avec les ressources réellement revendiquées. Exiger une attribution unique par segment discontinu et un refus documenté pour tout chevauchement. |
| [MEM](matrice.md#mem) | Tracer une pénurie simultanée de cadres, tables et objets IPC, avec prêts actifs. Vérifier la réserve noyau, les erreurs propagées, les soldes et la quarantaine à chaque point d’échec. |
| [PM](matrice.md#pm) | Inventorier les domaines de reset et d’alimentation partagés. Définir les transitions admises et la preuve de réinstallation des protections avant reprise. Arbitrer le retrait dynamique requis sur serveur. |
| [CPU](matrice.md#cpu) | Recenser chaque tableau, masque et identifiant limité. Relier topologie SMT/NUMA, affinités et placement. Mesurer équité, contention et épuisement de 384 Mio au seuil prévu de 1 024 CPU avec identifiants discontinus sur des profils adaptés. |
| [FP](matrice.md#fp) | Établir la matrice des états autorisés par ISA. Comparer les registres de deux tâches après préemption, migration, signal et faute. Qualifier les options des compilateurs et le refus des extensions absentes. |
| [TIME](matrice.md#time) | Rapprocher sources RTC, compteurs monotones et horodatages du journal. Simuler dérive, date inconnue, saut arrière et veille. Définir la politique NTP et vérifier les échéances et certificats. |
| [RAS](matrice.md#ras) | Distinguer AER, MCA, ECC et APEI par plateforme. Définir erreurs corrigées, page à isoler et arrêt obligatoire. Vérifier journal durable et non-réemploi après faute simulée. |
| [WD](matrice.md#wd) | Documenter le propriétaire du watchdog avant et après EFI. Soumettre source indépendante, délais et limite des redémarrages. Exiger un essai d’arrêt de progression avec transaction ouverte. |
| [FS](matrice.md#fs) | Comparer les garanties P9, du service et du prototype T6 pour chaque opération durable. Tester saturation, concurrence, coupure, réparation et relecture. Soumettre séparément toute évolution du format. |
| [USB](matrice.md#usb) | Cartographier xHCI, hubs, budgets de courant et d’adresses, classes et autorité sur les transferts. Spécifier les soldes après retrait en vol sur modèle avant toute campagne autorisée. |
| [LINK](matrice.md#link) | Construire la matrice par variante Ethernet USB, Wi-Fi PCIe/CNVi et partage Android/iPhone. Identifier firmware, droits, appairage et dépendances de garde. Vérifier choix et basculement multi-interface. |
| [FW](matrice.md#fw) | Suivre les flux IPv4/IPv6 entrants et sortants à travers routage et filtres. Exercer fragmentation, ICMPv6, expiration, changement d’interface et épuisement des états. Vérifier la politique restaurée. |
| [RNG](matrice.md#rng) | Recenser les consommateurs avant et après disponibilité d’entropie. Caractériser chaque source et la politique de réensemencement. Exiger le refus si la qualité est inconnue et la séparation après clone ou reprise. |
| [AUTH](matrice.md#auth) | Relier identité, session, ACL, révocation et garde par opération. Vérifier délégation minimale, expiration et restauration sans résurrection de droits. Conserver les suspensions R2/H19. |
| [CR](matrice.md#cr) | Après arbitrage de refonte, établir versions, licences, identifiants et vecteurs des primitives et protocoles approuvés. Vérifier interopérabilité, signatures hybrides, refus de rétrogradation et coût sur petit profil. |
| [SVC](matrice.md#svc) | Tracer le graphe réel des services, leur identité, configuration, arrêt et reprise. Tester dépendance absente, boucle de redémarrage, limites et tâche cron manquée sans double exécution. |
| [LOG](matrice.md#log) | Distinguer console, traces de laboratoire et audit exploitable. Définir ordre, horodatage, rétention, occultation et accès. Vérifier rotation, disque plein, reprise et perte de collecteur distant. |
| [SSH](matrice.md#ssh) | Décliner les rôles SSH/SFTP/SCP, droits et dépendances cryptographiques. Vérifier identité du serveur, garde, révocation, négociation approuvée, reprise et audit sur deux implémentations compatibles. |
| [BOOT](matrice.md#boot) | Suivre les octets vérifiés depuis le chargeur jusqu’aux images mappées et à la récupération. Vérifier signatures, révocations et retour signé. Séparer confiance firmware, OS et migration post-quantique. |
| [BACK](matrice.md#back) | Définir l’unité cohérente données, métadonnées, droits et secrets. Restaurer sur cible distincte, vérifier modes, liens et applications. Recenser secrets non exportables, réenrôlement, pertes et délai de reprise. |
| [INST](matrice.md#inst) | Tracer sélection et confirmation de la cible, partitionnement, amorçage et secours. Préparer témoins des autres volumes et interruptions sur image isolée. Réserver la validation native à une autorisation distincte. |
| [UPD](matrice.md#upd) | Définir le point de validation atomique et les compatibilités de schéma. Couper à chaque étape sur copie. Exiger ancien ou nouveau système cohérent, politique de révocation conservée et secours utilisable. |
| [CLI](matrice.md#cli) | Inventorier les commandes réellement livrées, lecteurs nova-cli et interfaces vi_wire. Vérifier flux, Unicode, erreurs, aide bilingue et droits minimaux sans reprendre les portages suspendus. |
| [POS](matrice.md#pos) | Déduire des constructions serveur et compilateurs le sous-ensemble POSIX requis. Pour chaque API, cartographier sémantique native, erreurs, annulation et test de portage sur les deux ISA. |
| [TOOLS](matrice.md#tools) | Inventorier compilateurs, assembleur, éditeur de liens, bibliothèques, Cargo et débogueur réellement résolus. Définir les étapes d’amorçage Rust, C et C++ et exiger l’exécution native de chaque outil indispensable. |
| [SELF](matrice.md#self) | Tracer toutes les entrées de construction, générateurs, outils EFI, objets auxiliaires et signatures. Reconstruire sous NovaOS sans hôte de secours puis comparer et démarrer le produit reconstruit. |
| [PROTO](matrice.md#proto) | Décomposer S01–S16 par rôle approuvé. Pour chacun exiger compatibilité externe, contrôle des droits, panne, reprise, charge concurrente et seuils acceptés. Réestimer par famille. |
| [GUI](matrice.md#gui) | Comparer les versions locales UI, WM et GPU, leurs dépendances hôtes et les contrats natifs. Délimiter les preuves de rendu logiciel et le travail de portage sans en faire une dépendance serveur. |
| [COMP](matrice.md#comp) | Séparer le minimum POSIX obligatoire des extensions et des propositions Darwin/Win32. Recenser les besoins source, droits et tests de compatibilité prévus sans promesse binaire supplémentaire. |
| [VFS](matrice.md#vfs) | Arbitrer identité persistante, espace de noms et liaison des politiques P9. Vérifier clone, renommage concurrent, temporaires privés, quotas et restauration sans ambiguïté de propriétaire. |
| [EXEC](matrice.md#exec) | Relier manifeste, signature, octets mappés, ABI et capacités par instance. Vérifier flux bloqués, annulation, retour des ressources et compatibilité des anciens exécutables sur les deux ISA. |
