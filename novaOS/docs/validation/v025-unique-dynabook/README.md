# NovaOS v0.25.0 · Dynabook · Diagnostic EFI autonome

[English](README.en.md) · [Décision MOE](decision.md) · [Reproduction](reproduire.md) · [Relecture](relire.py) · [Édition antérieure](../v025-manuel-dynabook/README.md)

**13 décembre 2026. Un seul fichier à qualifier.** La saisie et le diagnostic ont fonctionné dans la même application x86_64 sur Q35. Le TECRA doit encore admettre ce fichier sur le chemin de chargement prévu. Le premier passif reste différé. Aucune prise physique testée sur Dynabook ou MSI.

| Référence | Valeur |
|---|---|
| Départ NovaOS | `7acfac8885e9ad57d002aef1b2e91308fae6bcd6` |
| Candidat compilé | `5aeb4e8a7dc1acf50c1717c6626f4abcc27ff822` |
| BOOTX64.EFI | `6adc8ad9fd10c121cea8777977a5e41490bf75464f22e529836e33131dd97b8b` |
| Fichier et empreinte en mémoire | 37 888 octets sur disque, 49 152 octets chargés, 12 pages de 4 Kio |
| Archive privée | `OS-archives/v025-unique-dynabook-1312`, 34 pièces, manifeste SHA-256 `f25fbf33076db15c7cfcd4ec1daad8629c1d420e61388a6e83bde4eaa1af0056` |

## Chemin de décision

1. [nova_unique → application](../../../boot/dynabook-remise/unique.c) contrôle les tables EFI et la console. [inviter puis pret](../../../boot/dynabook-remise/manuel.h) exigent deux invitations distinctes D puis V, trois périodes silencieuses et un dernier contrôle de file. L’entrée texte EFI expose des événements. Elle ne permet pas de certifier le relâchement physique. Un événement précoce ou répété annule la sélection. Aucun état persistant, aucune option interprétée, aucune filiation construite.
2. Sur le handle de l’appel courant, `courant` compare le protocole Loaded Image, sa révision, la table système, les types LoaderCode et LoaderData, la base du lieur et la taille de l’édition. `couvrir` impose une plage alignée sans débordement, des descripteurs sans recouvrement et une couverture lisible de chaque page, y compris la dernière, sans mémoire runtime. Alors seulement le programme lit son en-tête PE32+ et contrôle architecture, sous-système, taille, alignement et point d’entrée réellement lié. Deux lectures stables de la carte encadrent ce contrôle. Il est répété au retour sur le même protocole. Les allocations autorisées entre les deux contrôles peuvent changer la clé. Un échec initial interdit SMBIOS, un échec au retour invalide l’affichage du résultat. Ces vérifications structurelles n’attestent ni l’intégrité cryptographique des octets en RAM ni la continuité DMA.
3. [Le corps partagé](../../../boot/dynabook-remise/diagnostiquer.inc) conserve les [décisions historiques](../../../boot/dynabook-remise/prequalification.c). Produit TECRA A50-J et chaîne BIOS exacte « Version 2.90 » avant PCI. Fonction unique 0000:00:1f.6 puis trois lectures 32 bits au plus à 0, 8 et 12, arrêt au premier défaut. Après contrôle du [périmètre](../../../boot/dynabook-remise/inventaire.h), une lecture Command 16 bits à 4 par fonction validée et au plus une classe 32 bits à 8 par candidat nécessaire sous pont de la même unité. Mot de classe I219 réutilisé. La plage du plan est celle du PE courant entier. Budgets privés inchangés, carte de travail plafonnée à 1 Mio, pas maximal 1 024 octets, marge de douze descripteurs et refus sur épuisement. Aucun nouvel accès contrôleur.
4. Retour EFI_ABORTED après affichage borné, y compris en cas de concordance. L’application ne charge rien, n’appelle aucun pilote, ne change ni mode vidéo ni watchdog, n’écrit aucune variable persistante, ne lit ni MAC ni registre VT-d et n’appelle jamais ExitBootServices. Une nouvelle invocation reprend à la première invitation.

## Produits et vérifications

[Construction](../../../boot/dynabook-remise/construire_unique.py) depuis une unité C et les en-têtes épinglés. Mesure puis édition de liens avec taille contrôlée. Un objet, aucune bibliothèque par défaut. Un seul en-tête PE relié à un en-tête DOS, trois sections, seul répertoire de relocalisation, aucune annexe, importation ou signature intégrée. Le contrôle rejette bien l’ancien couple. Le code prétraité exclut les options de l’ancien appelant et les services de chargement. Le désassemblage confirme l’absence des sites directs historiques LoadImage et StartImage. La liste des services et le code complètent ce contrôle qui, seul, ne résoudrait pas les appels indirects. Le CD éphémère contenait cet exécutable et les notices.

| Essai | Résultat et portée |
|---|---|
| Darwin ARM64 et x86_64 sous Rosetta | 50 cas autonomes par ISA, rejoués sous UBSan. [Témoins](../../../boot/dynabook-remise/essai_unique.c) avec en-tête du PE construit, services et adresses du processus. Écarts d’image et de carte, trou, dernière page, troncature, substitution, clé instable, échec de libération, annulation et refus avant accès vérifiés. |
| Comparaison | Sur 18 parcours appariés à géométrie égale, même texte de décision et mêmes dix compteurs du corps partagé. Au nominal synthétique, 3 lectures d’identité PCI, 3 Command et 1 classe. En plus dans l’enveloppe autonome, 2 consultations du protocole, 6 appels de carte dont 2 dimensionnements, 6 allocations temporaires libérées. Affichage maximal mesuré 74 colonnes, 23 lignes pendant la photo, 24 avec la fin. |
| Historique | 53 cas du parent, 48 du diagnostic et 88 du plan par ISA, avec et sans UBSan. Les traces et les trois PE des éditions de référence concordent octet par octet. Les objets COFF intermédiaires diffèrent par la date, vérifiée sur copie en mémoire. Les anciens SizeOfImage de 12 et 11 pages n’étaient pas une plage unique. Le témoin hôte historique représentait 2 pages de diagnostic. Ici le témoin en représente 12. |
| Q35 x86_64 | Un démarrage, 384 Mio, 1 vCPU, sans NIC, sans usurpation SMBIOS. D puis V une fois, produit et BIOS discordants, PCI non lancé. 41 échantillons identiques entre 6,970 et 21,527 s, soit 14,557 s observées pour 15 s demandées. Retour signalé par OVMF, seconde entrée à son initiative, expiration à 35,005 s sans second diagnostic. Arrêt QMP distinct. 331 776 octets lus sur le CD, aucune écriture sur ce support. Dix altérations de la trace rejetées hors ligne. |
| Périmètre | La VM exerce l’entrée hors cible, le nominal complet reste synthétique. Les grandes RAM, les autres menus et les profils réseau et stockage n’empruntent aucune nouvelle voie à qualifier ici. Aucune image de terrain, aucun test PC ou USB, aucune signature ou consultation de magasin actif. Live, A8 et 7fde4fa2 intacts. |

## Traçabilité

Les deux assemblages comptent respectivement 9 478 et 9 482 fichiers contrôlés. Neuf verrous identiques. NovaKernel `1125e002`, NovaDrivers `af574708`, NovaNet `bf3f5920` inchangés. Le banc a vérifié les originaux et PK, KEK, db, dbx avant et après le démarrage. Deux initialisations OVMF admises, certdb et VendorKeysNv. Copie 5M inactive retirée sous verrou puis verrou libéré.

Pic échantillonné de 1 739 812 Kio sous OS-build. Après vérification des sources, lecteurs, processus et dépendances du lot, suppression des deux assemblages, de l’ESP, du CD et des produits reconstructibles. 920 Kio privés ajoutés, archives autour de 89,004 Gio. Espace libre mesuré sur le volume partagé, 388,735 Gio au départ et 387,676 Gio au scellement. Le delta global inclut les variations extérieures au lot. Aucun autre chantier examiné ou nettoyé.
