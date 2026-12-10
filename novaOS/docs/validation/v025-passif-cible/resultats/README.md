# P25-1 · Deux fins de diagnostic passif, prise Ethernet toujours refusée

10 décembre 2026 · [English](README.en.md) · [Qualification et rejeu](reproduire.md) · [Mesures](mesures.json) · [Sources](references.md) · [Empreintes](SHA256SUMS)

Ce relevé complète le [dossier avant essai](../README.md), conservé à sa révision. A8 fermé, v0.25.0 ouverte, gel `33bfa7c6` maintenu. Aucun nouvel essai physique, droit Live, changement de firmware, envoi ou fusion dans ce lot.

## Preuves et conditions de chaque passage

Les [empreintes photographiques](photos.sha256) identifient les originaux HEIC conservés en privé avec les preuves. Lecture visuelle et transcription des écrans jusqu’à FIN P25-1 / PHOTO. Les clichés attestent les valeurs affichées. Les conditions suivantes proviennent séparément de la MOA.

| Condition | Dynabook Tecra A50-J | MSI GE62 6QC |
|---|---|---|
| Écran | [IMG_5742](D.txt) | [IMG_5743](M.txt) |
| Secure Boot pendant / après | désactivé / réactivé | désactivé / réactivé |
| Ethernet | câble débranché | câble débranché |
| Arrêt et retour | automatique vers 90 s, aucun incident, retour normal | automatique vers 90 s, aucun incident, retour normal |
| Relecture SHA-256 intégrale du support | omise sur décision MOE | omise sur décision MOE |
| À confirmer séparément sur informations existantes | BIOS effectif (2.90 historique), date, sélection de démarrage, contrôle du fichier avant écriture | BIOS effectif (E16J5IMS.11D historique), date, sélection de démarrage, contrôle du fichier avant écriture |

Aucune condition d’extinction supplémentaire demandée. Le retour normal ne mesure pas les écritures ni l’état interne des périphériques. La consigne préparatoire excluait le changement de réglage et demandait la relecture. Conserver les conditions rapportées et cet écart de traçabilité, sans extrapoler une permission future. Aucune qualification Secure Boot. Toute manipulation de support appartient exclusivement à la MOA.

Candidat déclaré `e7c02ef7f41b1ad971fa5228235e255ee5af8c13`, SHA-256 attendu de l’image brute `31555fe0eb83fc5b63f68a53a43f0694f91987ac4716628323a3ac81b1ce7048`. L’identité intégrale des octets du support reste non vérifiée. Le rapprochement avec la [sonde](../lectures.md) est conditionnel à cette attribution. Les trois contrôles de contexte encadrent deux lectures, sans instantané atomique, mesure de taille ni continuité entre bornes.

## D · Intel I219-V13 / TGP

Sur 00:1f.0 A082/20, LGMR[98] nul aux bornes spécifiques écarte le conflit eSPI LGMR de 64 Kio à ces instants, sous la définition Intel applicable. Le BAR de 00:1f.6 15fc/20 reste supposé [84400000,84420000) en hexadécimal. Le plan du pilote exige de considérer les pages relatives 0, 2, 3 et 5 de 4 Kio (masque 2d). Inclure les deux pages d’anneaux dans l’examen de propriété. Aucune page déléguée.

L’allocation enfant PI, sa traduction et sa réservation GCD restent à établir. La pièce 4097 porte sur le parent. Vérifier les autres décodeurs, alias et maîtres, la maîtrise ME/SMM/MAC/PHY, la restitution SWFLAG, la continuité DMA depuis les premières pages de confiance, les reprises EFI jusqu’au drainage terminal, IRQ et voisin NVMe. Les 40 directions historiques restent refusées. D garde la priorité.

## M · Killer E2400 / ALX

A113/f1 [3c] = 001004ff donne contrôle 0010, sans reset secondaire signalé. Sur 03:00.0 e0a1/10, D8 = 000f0011 décrit MSI-X désactivée et 16 entrées. DC et E0 placent les deux objets dans BAR0 (BIR 0). Sous la taille historique de 256 Kio, la table de 256 octets occupe [df102000,df102100), le PBA de 8 octets [df103000,df103008). Exclure les deux pages entières même si les objets sont plus petits. Le seul besoin calculé du profil se situe dans [df101000,df102000), masque 02. Ce conflit précis est écarté aux lectures. Aucun contenu de table ni livraison d’interruption observé.

Conserver le veto GM107. Exiger séparation ACS/P2P ou équivalence démontrée dans chaque sens, couverture des alias et décodeurs, préservation SATA et GPU, même continuité de garde et drainage. Les 30 directions historiques restent refusées. Maintenir INTx masqué pour une éventuelle reprise ALX. L’absence de MSI ne donne aucun droit de repli.

## Les deux associations UEFI et la commande PCI

Les DWORD NIC[04] valent 00100006 et 00100007. Les commandes autorisent mémoire et maîtrise du bus sur les deux cartes, plus les E/S sur M. Le bit de désactivation INTx est clair sur les deux. L’état observé ne satisfait pas la condition de prise fermée `commande & 7 == 2`. Ni trafic DMA ni interruption effective ne se déduisent des bits.

Sur PCI_IO de la carte, les sommes OpenCount hors ouverture propre de lecture valent 43 et 15. Une ouverture BY_DRIVER et une BY_CHILD_CONTROLLER sur chacune laissent 41 et 13 ouvertures de catégories 1/2/4 non ventilées. Ce cumul ne compte pas les agents distincts. La présence DRIVER impose une revue de propriété. Aucune attribution à PXE, à un pilote précis ou à l’origine du bit maître.

Sur le protocole distinct ROOT_BRIDGE_IO, une ligne enfant vers la carte, une ouverture par PC. La sonde compare la paire racine/agent unique en mémoire entre les bornes, sans publier les identités. Sur la carte elle compare les agrégats. Des agents différents peuvent donner les mêmes totaux. Un pilote de bus peut expliquer le lien racine. Aucune égalité d’agent entre les deux protocoles, exclusivité ou remise continue démontrée.

## Changement logiciel qualifié

Dans NovaDrivers, le port des deux profils prépare exactement dix propositions ordonnées. Il refuse un bail différent ou une séquence partielle. L’acteur isolé bail_ram utilise ce lot pour l’opération privée 5. Le courtier intact vérifie indépendamment les valeurs dans son modèle. Depuis la version du parcours par étapes visible à `df6e3acc`, le port pouvait déjà se dire actif localement avant le retour IPC. L’appelant propageait l’erreur. Désormais le port entre en quarantaine avant transmission et attend le retour complet pour se dire actif localement. Un retour incertain interdit la reprise du lot. Aucun acquittement matériel ni restitution ne découle de cet état. Fil de 128 octets, API par étapes et ABI publique conservés.

Le calcul séparé d’implantation contrôle le lot et recense aussi portes, station, gestion du lien, IRQ et arrêt des générateurs actuels. Tailles, profils, révisions et contrôle de pont sont spécifiques au périmètre examiné. Le masque de 64 pages suffit aux deux BAR historiques de 32 et 64 pages. Dix entrées viennent du format privé courant. Revoir ces bornes avant tout autre profil ou registre. Toute divergence des bornes fournies, tout conflit ou lot incohérent échoue. La concordance ne produit aucun titre. Le calcul géométrique est testé hors ligne avec bornes répétées et adresses DMA fictives. Aucun appel privilégié Live.

## Prochain arbitrage

Prioriser la résolution du détenteur UEFI sur D puis M. Chercher dans les archives d’un même démarrage la correspondance protocole, agent, contrôleur, enfant, Driver Binding, image chargée identifiée et allocation enfant traduite. Ne jamais joindre des handles de démarrages différents. Si la chaîne manque, préparer pour revue une observation ciblée avec identifiants locaux au passage, sans déconnexion ni écriture. Un cliché supplémentaire des mêmes totaux ne trancherait rien.

Dans NovaKernel, lier ensuite la vérification indépendante des pages à une topologie fiable et une génération contrôlée, avant toute délégation. Refuser toute propriété concurrente, inconnue ou changeante et retenir les ressources en cas de perte. Vérifier la libération de l’ancien gestionnaire, le repos du contrôleur et la fin du bail séparément. Dans NovaDrivers, confronter le plan réel complet et les acquittements au courtier. Dans NovaOS, éprouver changement d’agent à totaux constants et perte de garde, puis revoir les verrous. Une preuve continue de plateforme demeure indispensable. Aucun échange physique admissible à ce stade. Arrêt pour arbitrage MOE.
