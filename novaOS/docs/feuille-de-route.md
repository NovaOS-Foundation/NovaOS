# Feuille de route de NovaOS

[Release order, in English](reconciliation-v0300/jalon-prestable.en.md#release-order) · [Choix techniques](choix-techniques.md) · [Registre des décisions](reconciliation-v0300/decisions.md) · [Journal des versions](../../CHANGELOG.md)

## Repères

### Ordre et numéros des versions

**Stockage et USB · versions fixées par Théo le 18 décembre 2026.** La pile USB et le stockage de masse USB passent juste après la v0.25. Leur premier usage est l’écriture des journaux sur la clé de démarrage, à la place des photos et des QR. La clé diagnostic de la 0.25.3 écrit déjà son journal sur deux PC, avec un pilote limité à cet usage. **Ordre fixé le 25 décembre 2026 :** v0.26 (USB), puis v0.24.1, v0.24.2 et v0.24.3, puis v0.27 (réseau). Les phases 0.24.0 à 0.24.3 sont livrées depuis le 27 décembre 2026. La connexion par clé de sécurité, codes et carte à puce passe avant la v0.27, sur décision de Théo du même jour. La souris USB est hors de la v0.26 (décision du 22 décembre 2026). Les versions suivantes sont décalées sans changement de contenu ni de dépendances. Correspondance avec les documents antérieurs : v0.26.x devient v0.27.x, v0.27.x devient v0.28.x, v0.28.x devient v0.29.x, le candidat v0.29.x devient v0.31.x et la pré-stable v0.30.0 devient v0.32.0. Les exigences « avant v0.30.0 » visent la pré-stable v0.32.0. Ce découpage remplace celui publié plus tôt le même jour. Le contenu de v0.24.x et de v0.25.x ne change pas. Une qualification QEMU ne vaut ni qualification physique ni admission ordinaire d’un matériel.

### Ordre du 29 décembre 2026

Ordre accepté par Théo, un seul chantier à la fois et sans date. Il ne vaut accord ni pour un essai sur PC ni pour une publication.

Les sept API citées dans cette page sont générales. L’interface graphique s’appuiera dessus et reste après la v0.32.0. **Raisons, quotas de départ et règles de sécurité :** [choix techniques](choix-techniques.md) · [English](choix-techniques.en.md).

## Versions livrées

### v0.26.0, pile USB

Pile USB xHCI complète, hubs et branchement à chaud. Souris USB exclue.

**Prérequis et niveau de preuve.** Gestionnaire USB natif et pilote xHCI isolé. Qualification QEMU, retrait en vol compris.

### v0.26.1, clés et disques USB

Stockage de masse USB, BOT puis UAS. Journaux sur la clé de démarrage.

**Prérequis et niveau de preuve.** v0.26.0. Partition FAT32 NOVALOGS dédiée, lisible par macOS et Windows, à côté de la partition de démarrage. Qualification QEMU.

### v0.26.2, `nsh` à l’écran du PC

`nsh` et ses commandes à l’écran et au clavier du PC.

**Prérequis et niveau de preuve.** Demande du 26 décembre 2026. Disque NovaFS en mémoire, sans SSD ni clé. Essayé sur deux PC.

### v0.26.3, `vi` remplace un fichier

`vi` enregistre par-dessus un fichier existant.

**Prérequis et niveau de preuve.** Demande du 26 décembre 2026. L’ancien fichier reste entier tant que le nouveau n’est pas prêt. Essayé sur deux PC, coupures sous QEMU seulement.

### v0.26.4, invite de `nsh`

Invite de `nsh` réglée par `PROMPT`.

**Prérequis et niveau de preuve.** Demande du 27 décembre 2026. Codes de zsh, couleurs et invite sur deux lignes à l’écran du PC. Essayé sous QEMU seulement.

### v0.26.5, comptes utilisateurs

Comptes utilisateurs d’un PC.

**Prérequis et niveau de preuve.** Fin de la 0.24.0. Comptes, groupes, mots de passe, verrouillage et journal de sécurité, gardés sur la clé de démarrage. Écran 1920 × 1080.

### v0.26.6, fichiers par utilisateur

Fichiers de chaque utilisateur.

**Prérequis et niveau de preuve.** Phase 0.24.1. Dossier privé, droits et groupes, gardés sur la clé de démarrage. Écran de 211 × 57 caractères.

### v0.26.7, fichiers chiffrés

Fichiers chiffrés.

**Prérequis et niveau de preuve.** Phase 0.24.2. Dossier personnel chiffré au choix de chacun, données surprotégées même contre un programme, code de secours.

### v0.26.8, tâches planifiées

Tâches planifiées de chaque utilisateur.

**Prérequis et niveau de preuve.** Phase 0.24.3, la dernière de la 0.24. `crontab` et `cron` sur le modèle de cronie. Raccourcis clavier et pages de manuel refaites.

### v0.26.9, connexion renforcée

Connexion renforcée : clé FIDO2, codes à 6 chiffres, carte à puce PIV.

**Prérequis et niveau de preuve.** Demandes du 27 décembre 2026. Un administrateur peut exiger une méthode. Retirer la clé verrouille l’écran. Essai concluant sur le Dynabook et le MSI le 28 décembre 2026.

### v0.26.10, écran de connexion et ports USB

Écran de connexion, ports USB bloqués, verrouillage automatique.

**Prérequis et niveau de preuve.** Demandes du 27 décembre 2026. Plus de session sans compte. Blocage par compte ou pour tout le serveur. Attente après des mots de passe faux gardée à l’arrêt.

### v0.26.11, interruptions des cartes

Une interruption par carte sur chaque unité VT-d.

**Prérequis et niveau de preuve.** Préalable au réseau. Essai concluant sur le Dynabook et le MSI le 29 décembre 2026.

## Maintenant

### Clôture de la 0.24

Clore la 0.24 : essais généraux rejoués sur la v0.26.11, essais de pannes de stockage, corrections, dossier de clôture. En cours.

## Avant le réseau

Clôture de la 0.24, durcissement, sauvegarde, puis quotas, mémoire partagée et threads.

**Prérequis et niveau de preuve.** [Ordre du 29 décembre 2026](#ordre-du-29-décembre-2026). Numéros attribués au lancement.

### Durcissement et sauvegarde

Fuzzing de l’USB. Aléa des adresses mémoire des programmes complété. Sauvegarde et restauration des comptes et des fichiers avec leurs droits. Comptes conservés d’une version à l’autre.

### Limites et quotas

Première des trois API placées avant le réseau. [Choix et quotas de départ](choix-techniques.md#limites-et-quotas).

Trois API, dans cet ordre, avec une version et un essai sur PC chacune : limites et quotas, mémoire partagée, threads et virgule flottante.

### Mémoire partagée

Deuxième des trois API. [Règles de sécurité proposées](choix-techniques.md#règles-de-sécurité-proposées).

### Threads et virgule flottante

Troisième des trois API. [Ordre et raisons](choix-techniques.md#sept-api-générales-avant-la-v0320).

## Réseau et applications

Lots réseau, SDK, applications et distribution, ex-v0.26.0 à v0.28.2.

**Prérequis et niveau de preuve.** Contenu et ordre inchangés, avec les ajouts du [29 décembre 2026](#ordre-du-29-décembre-2026). Reprend aussi les essais Ethernet sur PC reportés à la [clôture de la 0.25](cloture-v0.25.0.md#reporté-à-la-v027).

[Contenu de chaque lot réseau](reconciliation-v0300/proposition.md#jalons-réseau-validés).

### v0.27.0, réseau

Fuzzing du réseau pendant sa construction. Carte réseau et USB essayés ensemble. API d’horloge et d’attente groupée.

### v0.27.1, SSH et sessions en parallèle

Plusieurs sessions en parallèle, livrées avec SSH. Garde des clés par NovaKeyStore. API d’identité de l’émetteur.

### v0.28 ou v0.29, lancement avec droits choisis

API de lancement d’un programme avec des droits choisis.

### v0.29.0, ACL et NFS

ACL, avant le partage de fichiers NFS.

## Disques internes et matériel

### v0.30.0, disques SATA

AHCI/SATA, lecture puis écriture, avec NovaFS.

**Prérequis et niveau de preuve.** Relais AHCI de v0.25.0. Qualification QEMU.

### v0.30.1, Ethernet par USB

Ethernet USB, CDC-ECM/NCM puis AX88179.

**Prérequis et niveau de preuve.** Socle réseau de v0.25.0, v0.26.0 et la pile réseau commune.

### v0.30.2, essais restants sur PC

Qualifications physiques restantes, dont NVMe sur un vrai SSD.

**Prérequis et niveau de preuve.** Admission D1–D5 et protection DMA de v0.25.3. Chaque essai actif exige sa propre autorisation MOA/MOE. A8 physique reste fermé.

## Vers la pré-stable

### À finir avant la v0.32.0

Comptes, fichiers chiffrés et tâches planifiées sur AArch64. Quota de place sur le disque par compte. Essais en secteurs de 4 096 octets.

### v0.31, version candidate

Candidat intégré, ex-v0.29.x.

**Prérequis et niveau de preuve.** Contenu inchangé.

### v0.32.0, pré-stable

Première pré-stable autonome, ex-v0.30.0.

**Prérequis et niveau de preuve.** Périmètre gelé, sauf le Wi-Fi et le partage de connexion, déplacés après elle le 29 décembre 2026.

## Après la pré-stable

**Après la pré-stable v0.32.0 · ordre accepté par Théo le 27 décembre 2026, complété le 29.** Aucune date n’est fixée. Chaque étape reçoit son numéro à son lancement.

### Éditeur `vi`

`vi`, refait à partir d’une version légère de Vim.

### Interface graphique et souris USB

Interface graphique et souris USB : affichage et carte graphique (NovaGPU), fenêtres (NovaWM), boutons et menus (NovaUI), bureau et applications. Applications Rust avec fenêtres : egui sur NovaWM, puis winit pour accueillir les applications existantes.

### Wi-Fi et partage de connexion

Wi-Fi et partage de connexion par iPhone et Android, exigés entre la pré-stable et la première version stable, place exacte à fixer. Décision de Théo du 29 décembre 2026. Ils étaient exigés avant la pré-stable.

### Sécurité avant la version stable

Exigé entre la pré-stable et la première version stable, place exacte à fixer. Chiffrement de tout le SSD, microcode du processeur, suivi des failles connues, fuzzing des fichiers et des disques, relecture par un expert extérieur.

### Fiabilité et énergie

Exigé entre la pré-stable et la première version stable, place exacte à fixer. Santé des disques, essais longs avec coupures de courant, gestion de l’énergie du processeur puis du reste du PC.

### Première version stable

Première version stable, après une période d’usage quotidien.

## Après la version stable

### Python

Python (CPython).

### Hyperviseur

Hyperviseur, pour faire tourner un autre système, comme Linux, dans NovaOS.

### macOS et Windows

Compatibilité macOS et Windows, à confirmer : l’hyperviseur pourrait la remplacer aussi.

### Bluetooth, veille, son et navigateur

Le Bluetooth vient après la première version stable, sur décision de Théo du 27 décembre 2026. Viennent aussi après elle la mise en veille, l’hibernation, le son et un navigateur.

### Compatibilité Linux directe abandonnée

**La compatibilité Linux directe est abandonnée**, sur décision de Théo du 27 décembre 2026. Les applications Linux tourneront dans l’hyperviseur. Les outils recompilés pour NovaOS, prévus avant la pré-stable, ne sont pas concernés.

## Exigences avant la pré-stable

### Contrôleur USB sur un vrai PC

**xHCI physique.** Sur le vrai matériel, le contrôleur xHCI fait du DMA. Son usage physique demande la même admission que l’I219 : protection DMA permanente de v0.25.3 et garanties équivalentes à D1–D5, dont la préservation du NVMe qui partage l’unité VT-d. Il exige en plus une autorisation d’essai actif. A8 reste fermé aujourd’hui. Sous QEMU, aucune admission matérielle n’est requise. Le verrou commun et les contrôles des magasins inactifs s’appliquent.

[Détail et critères de sortie](reconciliation-v0300/proposition.md#stockage-et-usb--versions-fixées-le-18-décembre-2026) · [Connectivité](reconciliation-v0300/connectivite.md#versions-fixées-pour-lusb)

### Cryptographie

**Cryptographie obligatoire avant v0.30.0 · décision MOA du 4 décembre 2026.** Qualifier l'agilité cryptographique, ML-KEM-768 avec X25519, ML-DSA-65, les signatures hybrides ML-DSA-65 et Ed25519 des exécutables et mises à jour, SSH et TLS 1.3 hybrides, les certificats post-quantiques et le refus des rétrogradations. Intégrer NovaAuth et NovaKeyStore, préserver FIDO2, PIV et YubiKey. Respecter FIPS 203, 204 et 205 selon la primitive. Employer des bibliothèques éprouvées. Vérifier les normes et registres SSH et TLS avant de figer les identifiants. Préparer la migration Secure Boot. Le Secure Boot entièrement post-quantique est reporté après v0.30.0. La refonte attend la validation MOE de l'audit. Ethernet PCIe était prioritaire pour v0.25.0. Depuis le 25 décembre 2026, son essai sur un vrai PC n'en conditionne plus la clôture. [Audit FR](reconciliation-v0300/cryptographie/README.md) · [EN](reconciliation-v0300/cryptographie/README.en.md)

### Connectivité

**Connectivité obligatoire avant v0.30.0.** Le 4 décembre 2026, la qualification Ethernet PCIe native était prioritaire pour clore v0.25.0. Le 25 décembre 2026, Théo a remplacé cette condition : la v0.25 se clôt sur le réseau essayé sous QEMU, sans nouvel essai sur PC. L'Ethernet sur un vrai PC reste exigé avant la pré-stable. Qualifier aussi Ethernet USB-A et USB-C. Le 29 décembre 2026, Théo a déplacé le Wi-Fi interne PCIe et Intel CNVi avec WPA2/WPA3 et le partage USB Android et iPhone avec appairage iPhone sécurisé : exigés avant la première version stable, et non plus avant la pré-stable. Mutualiser le gestionnaire USB natif et xHCI, la découverte dynamique et la sélection automatique de pilotes par famille en Ring 3 avec confinement DMA/IRQ. Utiliser une pile commune IPv4/IPv6, DHCP, DNS, TCP, UDP et pare-feu. Gérer plusieurs interfaces simultanées, leur sélection automatique ou manuelle et le basculement. Documenter dépendances, protocoles et licences des firmwares par variante. Toute activation physique reste soumise à une autorisation distincte. [Dépendances et preuves](reconciliation-v0300/connectivite.md) · [English](reconciliation-v0300/connectivite.en.md)

### Serveur

Le serveur devra prendre en charge les usages déclarés de bout en bout sur **QEMU x86_64**, référence principale, et **QEMU AArch64**, seconde référence obligatoire. Les critères couvrent l’installation autonome, les comptes et ACL, les données surprotégées, les threads utilisateur, la CLI/TUI, le réseau double pile et son pare-feu, les services, le serveur SSH, le client SSH, les transferts SFTP et la reprise après incident. L’équivalence avec un serveur Linux s’évalue sur ces usages. Le Tecra A50-J reste une cible physique expérimentale. [Décisions MOA](reconciliation-v0300/decisions.md) · [Parcours serveur bloquants](reconciliation-v0300/acceptation-serveur.md)

### Services réseau

**Exigences réseau approuvées le 27 novembre 2026.** La pré-stable v0.30.0 exige aussi les services de fichiers NFSv4.1/v4.2 et SMB 3.1.1 en client et serveur, le Web jusqu’à HTTP/3, l’identité d’entreprise, les VPN, le stockage bloc distant, la messagerie et l’exploitation réseau. Les services serveur seront désactivés par défaut. La MOA a validé la répartition des jalons réseau v0.26.0 à v0.29.x. [Rôles et critères par protocole](reconciliation-v0300/acceptation-serveur.md#matrice-réseau) · [Tableau des jalons réseau](reconciliation-v0300/proposition.md#jalons-réseau-validés)

### SDK, contrats et garde des clés

Le profil serveur v0.30.0 exige les SDK natifs Rust, C et C++, les contrats de services versionnés, la documentation FR/EN et la conservation des exécutables stables sur chaque architecture. NovaKeyStore, distinct de NovaAuth, est obligatoire pour la garde des clés et secrets. Les lots réseau approuvés du 27 novembre, jusqu’à v0.29.x, restent exigibles. NovaGPU, NovaWM et NovaUI appliquent les mêmes règles à leur livraison. [Audit et matrice](api-publiques/README.md) · [Contrat NovaKeyStore](novakeystore/contrat.fr.md) · [Jalons réseau validés](reconciliation-v0300/proposition.md#jalons-réseau-validés)

### POSIX et API publiques

Avant v0.30.0, qualifier le POSIX requis pour le serveur et les outils de développement. La suite est fixée par l’ordre ci-dessus, sans compatibilité Linux directe. L’inventaire à long terme vise toutes les API publiques documentées de Linux, POSIX, macOS et Windows et leurs principaux frameworks et standards, du système au multimédia, à l’IA et au calcul parallèle. Si la compatibilité macOS et Windows est confirmée, déployer les adaptateurs Darwin et Win32 selon leurs dépendances, dont NovaGPU, NovaWM et NovaUI. Chaque livraison annonce ses fonctions effectivement qualifiées. [Jalons détaillés](reconciliation-v0300/proposition.md) · [Domaines du catalogue](api-publiques/catalogue/domaines.csv)

### Distribution et compilation native

La distribution vise une base système immuable et des données utilisateur modifiables. Les garanties de mise à jour signée, de rollback et de restauration avec les droits en vigueur restent à réaliser. Les catalogues de pools et volumes chiffrés natifs restent ouverts. Pour v0.30.0, les compilateurs Rust, C et C++, l’éditeur de liens, les bibliothèques et les outils de construction, dont Cargo, devront s’exécuter sur NovaOS. Depuis `nsh`, chaque programme de référence devra être compilé, lié puis exécuté sur place. NovaWM et NovaUI sont conservés pour l’après-stable, sans numéro attribué. [Plan de livraison proposé](reconciliation-v0300/proposition.md)

### Sauvegarde avant les compilateurs

La qualification du service natif de sauvegarde et de restauration doit précéder la livraison des compilateurs Rust, C et C++. La récupération du registre NovaAuth fait d’abord l’objet d’une proposition 2-sur-2 pour QEMU, soumise à arbitrage. [Contrat de récupération et critères de passage à la production](novaauth-recuperation-2-sur-2-v0.24.0.md)

### Processeurs

**Décision MOA du 28 novembre 2026.** Avant la pré-stable v0.30.0, NovaOS devra qualifier au moins 1 024 CPU logiques et exploiter les classes de cœurs x86_64 et AArch64 sur une image générique par architecture. Les politiques performance, équilibre et économie devront respecter l’affinité et les capacités de chaque tâche. Les seuils de 128 et 256 CPU deviennent des jalons intermédiaires. Les extensions à 2 048, 4 096 et 8 192 CPU ou davantage sont prévues. [Architecture CPU et preuves requises](reconciliation-v0300/cpu-prestable.md)

### Matériel pris en charge

La feuille de route privilégie les standards matériels modernes. Elle prévoit la conservation d’un mécanisme ancien uniquement si un matériel moderne admissible en a encore besoin. La prise en charge des périphériques obsolètes reste facultative. [Critères de plateforme](reconciliation-v0300/contrat-plateforme.md)

### Audit des limites

Chaque jalon audite les bornes du composant concerné, les petits profils et son comportement au dépassement. La revue couvre également la RAM et les largeurs d’adresse futures, les bus, périphériques, volumes, fichiers, connexions et capacités NovaFS. [Programme d’audit progressif](principes-extensibilite.md#programme-daudit-progressif)

### Image générique et Secure Boot

NovaOS vise une image générique par architecture et une autorité de signature indépendante. Le propriétaire choisit le mode Secure Boot. Les contrôles des paquets restent obligatoires dans les deux modes. Le diagnostic STANDARD peut inventorier un PC avec une protection DMA antérieure indéterminée. Le profil RENFORCÉ exige la preuve de cette protection dès avant chargement. A8 est clôturé pour l’essai MSI du 28 novembre 2026. L’attribution VT-d y est restée ambiguë. L’isolation DMA et l’absence d’E/S internes sur cette machine ne sont pas démontrées. [Relevé physique 5Y](diagnostic-uefi-5y.md) · [Décision 5H](reconciliation-v0300/decisions.md#décision-5h-du-27-novembre-2026--autorité-de-distribution-novaos) · [Profils et qualification 5W](diagnostic-uefi-5w.md)

## Socle et essais antérieurs

### Socle réseau v0.25.0

**Socle réseau v0.25.0.** La configuration des interfaces, le routage et les ports éphémères (`2fa57e61`), puis DHCP et DNS (`48f4367c`), ont rejoint `main` après IPv4/IPv6, ARP/NDP, ICMP, UDP et TCP. Leur qualification en laboratoire sert de base aux pilotes physiques. [Résultats réseau](validation/dhcp-dns/README.md) · [Priorités historiques après T6](reconciliation-v0300/priorites-apres-t6.md) · [Critères à atteindre](reconciliation-v0300/connectivite.md)

### Transactions NovaFS

La lignée transactionnelle T1–T6 est intégrée à `main` dans son profil expérimental. Sur Q35 et ArmVirt, en secteurs de 512 et 4 096 octets, la suppression après saturation puis la création ont abouti. La sauvegarde de référence de 4 Mio a été confirmée en 404,688 à 456,000 ms côté hôte, avec 64 allers-retours, dons acquittés compris, puis relue après redémarrage. [Résultats et limites de T6](https://github.com/NaviStorm/NovaOS/blob/5216a8008ffb96a18d2df03f228acb9d10bd2bce/novaFS/docs/transactions-natives/t6/README.md)

### Live USB sous QEMU

Sous QEMU Q35 x86_64, le Live USB générique 5Z démarre le noyau, initialise sa mémoire et exécute son ordonnanceur avec 1, 2 ou 4 vCPU. Les essais physiques ultérieurs sont consignés dans le registre cité ci-dessous. [Qualification 5Z et image](diagnostic-uefi-5z.md)

### Noyau 6A sur PC

Le 28 novembre 2026, la MOA a démarré le même noyau générique 6A sur le MSI GE62 6QC et sur un Dynabook de modèle non précisé. Le MSI a atteint le verdict OK à quatre CPU. Sur le Dynabook, le dernier jalon visible était « Ordonnanceur actif ». La MOA a confirmé le retour à Windows sur les deux machines après extinction manuelle. A8 reste fermé pour tout nouvel essai. [Registre physique](validation/qualifications-demarrage.md) · [Qualification du candidat 6B](live-noyau-6b.md)

### Noyau 6B sur PC

Lors de l’essai antérieur du Dynabook, le noyau 6B a affiché R05 au calibrage APIC, avec huit CPU découverts et seul le BSP entré dans l’ordonnanceur. Le SHA-256 source a été vérifié, la relecture intégrale de la clé reste à confirmer. [Relevé physique](validation/qualifications-demarrage.md)

### Noyau 6B.1 sur PC

Le 28 novembre 2026, la MOA a confirmé sur le Dynabook le verdict OK du noyau 6B.1, avec huit CPU démarrés et ordonnancés, le calibrage TSC par CPUID 0x15 et le retour à Windows. Le SHA-256 de la clé a été vérifié après écriture. Sur le MSI GE62 6QC, la MOA a également confirmé le verdict OK à quatre CPU, le calibrage A00 sur PIT0 et le redémarrage de Windows. L’identité de la clé de cet essai MSI reste à confirmer. [Registre physique](validation/qualifications-demarrage.md)

### Journal sur la clé de démarrage

Sous QEMU Q35, le noyau x86_64 peut persister son journal avant l’ordonnanceur puis au verdict, sur la partition FAT32 NOVALOGS du support USB amorcé. Ce profil exige une remise xHCI authentifiée après `ExitBootServices` et une isolation VT-d contrôlée. Le chemin physique conserve la RAM et l’écran. [Qualification 6C](live-noyau-6c.md)
