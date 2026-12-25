# Dynabook · Lancement manuel et photo EFI · Lot 5

[Décision pour le premier passif](decision.md) · [English](README.en.md) · [Recette](reproduire.md) · [Lecteur indépendant](relire.py) · [Lot 4](../v025-appel-dynabook/README.md)

**Un démarrage Q35, deux entrées de l’appelant et un seul diagnostic.** Après le premier retour, OVMF a relancé le parent. Sans nouvelle action, ce dernier a expiré avant chargement de l’enfant. Le diagnostic complet tient dans la grille 80 × 25 sur le témoin hôte. Sur le PC, il faut encore établir que le firmware acceptera les deux exécutables et que le retour est maîtrisé. Aucun essai physique Dynabook ou MSI. Aucun support à utiliser sur PC.

## Un geste pour une invocation

Le [parent](../../../boot/dynabook-remise/appel.c) impose les sélections de laboratoire et de [confirmation manuelle](../../../boot/dynabook-remise/manuel.h). Il vérifie la console courante par `QueryMode`, son origine après effacement et sa stabilité avant l’appel et à la restitution. Sous 80 × 25, refus court si la largeur suffit et délai demandé de 3 s. Sans dimensions fiables, retour sans lancement. Aucun changement de mode vidéo.

Chaque invocation repart sans état antérieur. Avant D, entre D et V et après V, 40 sondages de 25 ms doivent rester sans touche. Les invitations successives disposent chacune de 480 sondages au maximum. Une entrée présente au premier sondage, un code ambigu, une autre touche, une répétition, Échap, une erreur ou une expiration invalide l’essai. L’entrée est revérifiée juste avant de transmettre les options à l’enfant. En cas de résidu après chargement, déchargement sans exécution. Le protocole EFI rapporte des événements. Il ne prouve ni le relâchement physique ni la présence humaine face à une entrée automatisée.

La [construction](../../../boot/dynabook-remise/construire_appel.py) impose le SHA-256 de l’enfant et son insertion unique. Le parent contrôle le CRC en mémoire, vérifie le protocole de l’image, sa filiation et l’absence d’options, puis fournit lui-même les 38 octets UTF-16 terminés de `dynabook-remise-v1`. Une seule instruction d’appel à `StartImage`. Aucun essai de chargement alternatif. Le délai de photo demandé par `Stall` est de 15 s, sous surveillance EFI inchangée. Aucun appel de sortie des services, écriture persistante, redémarrage ou lancement d’OS par les applications.

## Produits et limites de chargement

Candidat NovaOS `c1c2b6190b391459efe689f83aae67113b122a0b` sur `51fab581e40c6cdffcf9416198c7b333f895ad03`. Contrôle de 9 470 et 9 472 fichiers dans les deux assemblages, neuf verrous inchangés.

| Produit | SHA-256 |
|---|---|
| PE historique reconstruit, absent du CD | `a09faa2978c1712d38d07c4525c9cd57ecdfcd8d7130efaf176704b03d111467` |
| Diagnostic compact intégré à l’octet 3 600 | `379658b9f3717a77affe74ce3ca8b612e333c9f296e33345373c0e02932a1b6f` |
| BOOTX64.EFI manuel | `95b6c68db4ad4abba6423e61c84dd83e3a94bcb1091399d3193c2fc32a9bc3cf` |
| CD Q35 temporaire retiré | `ad083e0fb78f81f99ef29828e09c6b2de0f6d5f1bb80c16d1fef7b0dafa522b6` |

Le [banc](../../../boot/dynabook-remise/laboratoire_appel.py) démarre le parent depuis le chemin de secours EFI du CD. Le parent passe un tampon sans chemin de fichier à `LoadImage`. Les deux répertoires de certificat PE sont vides. Le CRC et les empreintes n’octroient aucun droit. Ni l’acceptation du parent ni celle de l’enfant en mémoire sous la politique actuelle du TECRA ne sont établies. Le [passif antérieur](../v025-passif-cible/resultats/README.md) rapporte Secure Boot désactivé pendant ce passage, puis réactivé. Il ne qualifie pas ce couple d’exécutables. Aucune modification de configuration proposée. Sur une édition signée distincte, signer et contrôler l’enfant avant incorporation et signature du parent. Requalifier les deux, y compris le chargement mémoire. Si la politique existante ne les admet pas, arrêt.

## Réception du 13 décembre 2026

| Exécution | Résultat et portée |
|---|---|
| Darwin ARM64 et Rosetta x86_64 | Par ISA, [53 cas du parent](../../../boot/dynabook-remise/essai_appel.c), 48 cas de sélection et 88 cas du plan comparés entre les deux éditions, en version optimisée et sous UBSan. Mêmes motifs vérifiés par les assertions historiques, mêmes compteurs, même retour. Les deux sources prétraitées pour la cible coïncident hors bannière et corps des deux fonctions d’affichage |
| [Photo sur hôte](../../../boot/dynabook-remise/essai_photo.c) | Les 23 lignes historiques de l’enfant et les anciens messages du parent pouvaient défiler. Le [titre et les états](../../../boot/dynabook-remise/prequalification.c) et le [bilan](../../../boot/dynabook-remise/inventaire.h) sont condensés dans la seule édition photo. Cas de partage synthétique repris caractère par caractère par le parent, 74 colonnes sur 23 lignes avec retour. Ligne de fin sur la 24e après délai. Jusqu’à 79 caractères par ligne dans les tests de bornes, CRLF contrôlés |
| Q35 x86_64 TCG, QEMU 11.1.4, 384 Mio, un processeur | Sans NIC, identité substituée ou disque hôte. Une seule paire QMP, D à 3,457 s et V à 5,730 s après les invitations, avec relâchements. Produit et BIOS discordants, PCI non lancé, hypothèse non appliquée. Retour réel `EFI_ABORTED` |
| Capture 1 280 × 800 | 41 images identiques entre 6,892 et 21,417 s, soit 14,525 s entre échantillons. Aucune continuité déduite entre les échantillons. La console minimale et la cible concordante ont été exercées sur hôte uniquement |
| Repli du firmware | Fin du délai et échec BdsDxe de Boot0001. Nouvelle invitation D, sans aucune entrée QMP supplémentaire. Expiration observée à 35,184 s puis invite du gestionnaire OVMF. Fin QMP à 36,335 s. Le firmware du PC peut faire un autre choix |
| Contrôle indépendant | Dix altérations de trace rejetées sur chaque ISA. CD éphémère, 331 776 octets lus, aucune écriture. Une copie 5M inactive contrôlée avant et après sous verrou, PK, KEK, db, dbx et réglages Secure Boot identiques. Journal ordinaire et deux initialisations permises, originaux inchangés, copie retirée |

Les premiers essais de construction ont révélé une liste de drapeaux écrasée par une boucle et un retour implicite invalide après renommage du point d’entrée de test. Options séparées et banc du parent intégré directement. Les échecs sont conservés. Une commande préparatoire sans import Python a été corrigée avant qualification. Le banc historique inclus a aussi exécuté son sous-test de gestion inerte pendant la mise au point. Le candidat le désélectionne des comparaisons d’affichage. Aucun nouveau modèle de garde ni lecteur VT-d. Aucun autre point mémoire ou profil invité, car le changement concerne l’entrée et la console. Live, A8 et 7fde4fa2 intacts.

**Limite de la décision.** Une première photo sur cible pourrait situer le refus réel et les faits PCI et DMAR disponibles. Les inconnues du [lot 3](../v025-etat-boot/README.md) demeurent. Aucune remise sous mandat du détenteur Boot, preuve de protection continue DMA/IRQ, délégation ou autorisation de prise Ethernet. Aucun essai USB ou matériel.

Archive privée `OS-archives/v025-manuel-dynabook-1312`, 42 pièces vérifiées. SHA-256 du manifeste `69eba4a008c3f15435ceccb85f74e946e9ee02ff2090ca840a62a9853ba70fec`. Voir `serie.log`, `controle.json`, `vue-6.png`, `vue-10.png`, `cas-arm64`, `cas-x86_64` et les deux relectures. Pic échantillonné du lot 1 741 528 Kio. Les supports temporaires, intermédiaires et assemblages ont été retirés après contrôle des dépendances. Banc libéré.
