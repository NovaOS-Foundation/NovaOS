# Dynabook TECRA A50-J · Appel EFI et retour · Lot 4

[English](README.en.md) · [Recette](reproduire.md) · [Lecteur indépendant](relire.py) · [État Boot du lot 3](../v025-etat-boot/README.md)

**Le véritable prédiagnostic a refusé la cible Q35 et rendu la main. Le support de laboratoire ne doit pas servir sur le PC.** Deux points restent à régler pour une première photo passive sur Dynabook. Le firmware peut relancer le programme et le résultat complet peut défiler sur une console courte. Aucune prise physique testée sur Dynabook ou MSI. Aucun essai PC ni support USB autorisé ici.

## Ce qui a été exécuté le 13 décembre 2026

L’[appelant x86_64](../../../boot/dynabook-remise/appel.c) exige sa sélection de laboratoire à la compilation. La [construction](../../../boot/dynabook-remise/construire_appel.py) vérifie le SHA-256 du PE du lot 3. Le PE est incorporé une fois, à l’octet 2 064. Sa taille en mémoire après chargement est de 45 056 octets. Au démarrage, contrôle de corruption par CRC32, chargement depuis le tampon, vérification du parent, du système, de la taille et de l’absence d’options préalables. Un seul `StartImage` par invocation avec `dynabook-remise-v1` en UTF-16 terminé, 38 octets. Ni le CRC ni l’empreinte de construction ne certifient l’origine au firmware.

| Produit | SHA-256 |
|---|---|
| PE du diagnostic inchangé | `a09faa2978c1712d38d07c4525c9cd57ecdfcd8d7130efaf176704b03d111467` |
| Appelant BOOTX64.EFI | `dcae82488212b6c1a2b2ec24fcd13edb9cea18ea8832071aea8ce1ec970e1d87` |
| CD temporaire retiré | `85cac9b2de35205580009cdd27ae12b3b9bf3aa751f141dae23912c7ef1ae34d` |

Le [banc](../../../boot/dynabook-remise/laboratoire_appel.py) a exécuté un démarrage Q35 TCG x86_64, QEMU 11.1.4, 384 Mio, un processeur, sans NIC ni identifiants substitués, avec le seul CD El Torito en lecture seule. Pas de disque hôte. Aucun changement de géométrie mémoire à qualifier aux autres tailles. Aucune observation de stockage NVMe supplémentaire.

| Moment | Fait vérifié | Portée |
|---|---|---|
| Première entrée | Sélection exacte, produit et BIOS discordants, PCI non lancé, hypothèse non appliquée | Le vrai PE a exécuté son refus avant inspection PCI. Les opérations du firmware ne sont pas incluses dans ce décompte |
| Retour à l’appelant | `EFI_ABORTED`, demande unique de 15 s par `Stall`, puis message de fin | Écran 1 280 × 800 lisible. 26 captures identiques entre 1,893 et 15,900 s, soit 14,007 s entre échantillons extrêmes. La continuité entre les captures n’est pas mesurée |
| Retour au firmware | Le journal BdsDxe signale Boot0001 DVD-ROM interrompu, puis la bannière de l’appelant réapparaît | Deux invocations dans un seul démarrage. Aucun chaînage ni bouclage de notre programme. Le mode précis de repli dépend du firmware |
| Seconde entrée | Même refus et retour au laboratoire. Six observations supplémentaires pendant la temporisation | Arrêt QMP à 19,868 s pendant ce second délai. Aucun second retour au firmware revendiqué |

Les deux applications reviennent sans EBS, désarmement du watchdog, écriture persistante, lancement d’OS ou activation de pilote. Aucune nouvelle lecture VT-d. QMP rapporte 251 904 octets lus sur le CD, aucune écriture. Une seule copie du magasin 5M inactif créée, contrôlée et retirée sous verrou exclusif. PK, KEK, db, dbx et réglages Secure Boot comparés avant et après. Les écritures ordinaires du firmware et les initialisations autorisées `certdb=04000000`, `VendorKeysNv=01` sont distinctes des opérations du programme. Originaux identiques, verrou libéré.

## Qui pourrait fournir les champs VT-d sous Boot

Le [PE](../../../boot/dynabook-remise/prequalification.c) appelle `relever_plan` après validation de cible. Dans [construire](../../../boot/dynabook-remise/inventaire.h), lignes 113–157, la période lie la carte revérifiée, les unités et le périmètre à l’image. Le point utile se situe après `pages_boot` et avant `nova_preparer`. Le PE exécuté sur le banc y passe toujours une source nulle. Le [lecteur inerte](../../../boot/dynabook-remise/lecteur_boot.c) du lot 3 reste exclu. Aucun fournisseur utilisable identifié dans ces entrées ou dans les pièces examinées. La présence d’un service privé sur le PC demeure inconnue.

| Source consultée | Limite pour ce besoin |
|---|---|
| En-têtes picoEFI 10.8.5, `efi/efipciio.h` lignes 58–84 et [inventaire A8](../../../boot/preparation-a8/inventaire.h) lignes 35–47 | PCI I/O lit la configuration ou un BAR indexé. La fonction I219 ne donne aucun BAR VT-d. Root Bridge I/O offre un transport par adresse, sans mandat de lecture ciblé ni période |
| `efi/efiprot.h` lignes 1431–1458, [GCD](../../../boot/preparation-a8/ressources_mmio.h) lignes 639–660 et 692–706, [attribution PI](../v025-attribution-pi/materiel.md) | Les attributs mémoire et descripteurs de plage ne lient pas un décodeur DRHD au responsable. L’ancienne fenêtre MCHBAR de 128 Kio et son image ne donnent pas de détenteur enfant identifiable |
| [Protocoles et usages](../v025-transfert-uefi/sources.md), [plateforme](../v025-plateforme-ethernet/README.md) | Une ouverture déclare un usage. Les opérations DMA Map, Unmap ou SetAttribute d’EDK II ne rendent pas les registres demandés. Ni exposition de ce protocole au diagnostic ni contrat de remise attestés pour le BIOS 2.90 |
| [R05](../v025-r05-msi/README.md), [voisinage historique](../v025-relais-dynabook/README.md), [relecture](../v025-faisabilite-reprise/relecture.txt) | Quatre unités observées après remise. Le constat historique RTPS seul ne prouve ni traduction ni remappage d’interruptions actifs. Aucune réutilisation de leur état, de leurs adresses ou de leurs BME dans une nouvelle passe |

**Arbitrage utile.** Identifier d’abord le responsable DXE du remappage et la convention de service effectivement publiée par ce BIOS. Lui demander, dans la même période, un relevé borné par unité validée via le [contrat inerte](../../../boot/dynabook-remise/service_boot.h). Il faut une référence indépendante du décodeur, l’identité et la génération du détenteur, la validité de l’accès aligné, non destructif et réellement non caché, la révocation mémorisée et les seuls VER, CAP, ECAP, GSTS, PMEN et bornes PMR annoncées. Le responsable effectue la lecture. Le diagnostic ne reçoit aucun pointeur de table et ne choisit aucune adresse libre. Sans contrat identifiable, aucun branchement justifié. L’intégration d’un tel appel et tout essai demanderaient des décisions distinctes. Un état instantané laisserait à établir le maintien des protections DMA et IRQ, la continuité NVMe, les titres et D2 à D5.

## Décision pour un éventuel premier passif

Une exécution autorisée pourrait préciser le premier refus réel sur le TECRA. Si les contrôles antérieurs passent, elle préciserait la cible, la résolution des chemins et des unités, les BME observables, la classe du voisin et la compatibilité des pages EFI. Les résultats s’arrêtent au premier échec. Aucun certificat de la période firmware supposée, aucune preuve de continuité dès la première reprise effective ou au plus tard au premier EBS, aucune décision favorable de prise.

Avant de proposer un support distinct, préparer un appel explicite depuis un parent maîtrisant le retour hors recherche automatique de démarrage. Vérifier la politique de chargement, l’espace visible et la sortie sans relance. La trace historique de concordance hôte occupe 23 lignes plus cinq de l’appelant avant fin du délai. Sur 80 × 25, il faut condenser ou répartir l’information en respectant le délai borné. Aucun constat du mode vidéo réel du PC. Ne pas modifier le watchdog. Toute préparation de support physique et tout essai, même passif, restent réservés.

## Réception et conservation

- Candidat `9aa52bc9d3018c53724081ffd735de915e238d82` sur `7a98e1c528482b85aedc69110759c7822f8b6ce5`. Deux assemblages contrôlés, neuf verrous inchangés. Aucun changement du Live, d’A8, de e61efb0e ou des fournisseurs.
- Darwin ARM64 et Rosetta x86_64, [21 cas](../../../boot/dynabook-remise/essai_appel.c) par ISA en version optimisée et sous UBSan. Contrôles de sélection et rejet d’une corruption du dernier octet. Huit altérations des preuves rejetées par le lecteur sur chaque ISA.
- Premier écart de comparaison du COFF intermédiaire conservé. Son horodatage variable suffit à expliquer le SHA différent. Reconstitution en mémoire des seuls octets 4 à 7 pour le contrôle, sans modification du fichier ni tolérance sur le PE. Premier contrôle de dépendances interrompu par un répertoire courant incorrect, repris à la racine avant retrait.
- Archive privée `OS-archives/v025-appel-dynabook-1312`, 34 pièces, 900 Kio avec manifeste SHA-256 `bb64fa49fdff06a3f7a1d02bd925beba7c708068b6f05cea76656a3abcf319f7`. Voir `serie.log`, `controle.json`, `vue-3.png`, `vue-4.png`, `comparaison-coff`, `retrait`. Empreintes et lectures vérifiées. Pic mesuré du lot 1 733 388 Kio, temporaire retiré après contrôle des dépendances, images et assemblages compris. Aucun envoi externe.
