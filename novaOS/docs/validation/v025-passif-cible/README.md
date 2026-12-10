# Ethernet v0.25.0 · Deux diagnostics passifs, image P25-1

[English](README.en.md) · [Fiche opérateur](operateur.md) · [Lectures et effets](lectures.md) · [Rejeu](reproduire.md) · [Résultats et SHA](qualification.json) · [Manifeste](SHA256SUMS)

10 décembre · [Récupération D et M](recuperation.md) à valider par la MOE avant démarrage. Identification seule à ce stade. Accord explicite distinct pour effacer la clé identifiée. Relecture SHA-256 du disque entier obligatoire après écriture. Image inchangée (`e7c02ef7f41b1ad971fa5228235e255ee5af8c13`).

**9 décembre 2026. Candidat local pour arbitrage. Aucun support écrit, aucun essai physique.** A8 fermé, v0.25.0 ouverte, gel `33bfa7c6` conservé. Aucune admission, publication ou fusion.

Une application EFI x64 unique choisit le profil d’après les identités archivées. Aucun menu, pilote Ethernet, mode actif, journal sur disque ou appel de NovaKernel. Une seule question de décodage par PC, avec rattachement UEFI et contrôles de contexte. Le démarrage de l’application peut être refusé avant son entrée. L’image est non signée. Aucun changement de réglage n’est admis.

| Livraison privée | Valeur |
|---|---|
| Image brute P25-1 | 4 005 560 320 octets, secteurs logiques 512, GPT avec une ESP FAT32 |
| SHA-256 intégral | `31555fe0eb83fc5b63f68a53a43f0694f91987ac4716628323a3ac81b1ce7048` |
| Fichier conservé | P25-1.img.gz, SHA-256 `991cb0bfbbb49faa93e6f52b60e474d502cb17400d6baa6af982579cd5f4142a` |
| Contenu | EFI/BOOT/BOOTX64.EFI et LICENCES.TXT. Aucun témoin fictif dans ce programme. |

## D · Dynabook Tecra A50-J en premier

BIOS rapporté 2.90. Vérifier 00:1f.0 8086:a082/20 et 00:1f.6 8086:15fc/20. Les [anciens relevés](../v025-courtier-passif/physique.md) confirment la base GbE. Ils ne donnent pas LGMR. Deux lectures encadrées du DWORD 98 du premier périphérique peuvent écarter ou retenir un conflit précis avec les 32 pages historiques du second. Les bornes sont hexadécimales et la borne haute est exclue.

| Résultat stable | Décision permise |
|---|---|
| LGMR 84400001 ou 84410001 | Veto. Un décodeur eSPI de 64 Kio potentiellement actif recouvre une moitié de [84400000,84420000). Suspendre toute délégation et établir le routage effectif. |
| LGMR inactif ou plage disjointe, bits réservés nuls | Écarter cette seule hypothèse aux instants observés si la définition Intel s’applique. Poursuivre l’instruction de la propriété du BAR. |
| Bits réservés, erreur, variation ou identité différente | Aucun constat favorable. Revoir la pièce et le profil avant toute autre tentative. |

Une association racine unique et stable indique où chercher le producteur PI. Zéro ou plusieurs imposent de retrouver la relation autrement. Même unique, elle ne lie pas une image DXE mesurée à une allocation exclusive. PI 4097 concernait la fenêtre parente. Restent les traductions et allocations enfant/GCD, les autres décodeurs, les maîtres série, la protection de la première page de confiance à la restitution, les agents persistants et le partage avec le stockage NVMe. Aucun des 40 sens précédemment refusés ne change de statut.

## M · MSI GE62 6QC après revue de D

BIOS rapporté E16J5IMS.11D. Vérifier le pont A113/f1, son enfant 03:00.0 1969:e0a1/10 et la chaîne de capacités historique. Conserver 3c du pont pour interpréter le contrôle de cette route. Le bit de reset secondaire interdit la suite. Les anciens en-têtes indiquaient 16 entrées MSI-X, sans positions. La sonde lit dc et e0, jamais la table ou le tableau des bits en attente (PBA).

| Résultat stable | Décision permise |
|---|---|
| Deux BIR nuls, table de 256 octets et PBA de 8 octets disjoints dans le BAR historique [df100000,df140000), aucun contact avec [df101000,df102000) | Conserver cette page comme hypothèse de conception à examiner. Aucune autorisation de la mapper. |
| Contact même partiel avec cette page | Suspendre cette vue. Prévoir une médiation privilégiée ou revoir la séparation avant tout nouveau candidat. |
| Autre BIR, hors limites, superposition, identité différente ou instabilité | Maintenir le refus. Établir l’affectation exacte ou revoir le profil sans suivre une cible inconnue. |

Le placement ne prouve ni émission MSI, ni extinction INTx, ni séparation entre pairs. Les 30 sens restent refusés. Conserver ACS/P2P strict, veto GM107, protection SATA, autres voisins et réservations. Reporter M tant que sa réponse n’oriente aucune décision utile sur la vue ALX.

## Qualification et arbitrage

* Deux paires d’archives relues et vérifiées. Respectivement 8 et 19 mots du modèle correspondent exactement aux anciens en-têtes. LGMR, 3c du pont, dc, e0 et ouvertures sont fictifs dans le témoin. Aucune nouvelle observation des PC. Les six anciens démarrages ne qualifient pas cette image.
* Onze tests Rust sur Darwin ARM64 natif et les mêmes onze sous Rosetta x86_64. Deux tests Python d’image/support et deux du banc, avec plusieurs contre-épreuves chacun. Erreur à chaque opération prévue, variations, doublons, attributs, rattachement, 65 536 bases LGMR, limites de page, mauvais BIR, corruption GPT/FAT, géométrie et support ambigus. Les échecs de préparation et leurs corrections sont dans le [rejeu](reproduire.md).
* Deux constructions propres donnent les mêmes PE. Quatre démarrages Q35 x86_64 TCG, 384 Mio, sans NIC. En série puis VGA, l’image commune refuse le LPC virtuel 29188086. Le binaire séparé de laboratoire lit le rattachement réel du LPC virtuel puis utilise deux jeux fictifs, donnant les deux vetos attendus. Séries, extinctions demandées par l’invité et deux captures VGA contrôlées. Copie inactive unique par profil, bases protégées inchangées, originaux vérifiés, copies retirées. Aucun démarrage positif de l’image commune sur un contrôleur cible. Lisibilité et extinction OEM inconnues.
* Assemblages à neuf verrous inchangés. Neuf tests du registre et cinq des fiches réussis, 257 fonctions, 48 sélecteurs. Aucun changement de l’ABI, des profils Live ou des menus. Aucun menu antérieur, noyau, chemin de traduction ou allocateur système n’est exécuté par cette application EFI séparée. Pas de nouvelle campagne à 4/16/32/64/128 Gio, ArmVirt, UTM, débit ou Ethernet actif. Aucun résultat binaire antérieur réattribué.
* Avant accord, revoir les effets de lecture et les effets propres au démarrage et à l’arrêt de chaque firmware. En cas d’incertitude incompatible avec les interdictions, conserver le refus. Les observations ne couvrent ni PEI ni la transition ExitBootServices, ni les agents SMM/ME, le drainage ou la continuité DMA/IRQ. Il faut une chaîne de preuve antérieure couvrant chaque transition jusqu’au retrait et une preuve indépendante de non-interférence. Aucune photo finale ne les remplace.

**Décision demandée** — examiner l’image et le protocole D. Une éventuelle écriture sur une clé identifiée et chaque démarrage requièrent des autorisations distinctes. Réexaminer M ensuite. Ne demander aucun échange Ethernet à ce stade.
