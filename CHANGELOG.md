# Journal des versions

## NovaOS v0.26.12 — pannes de stockage, et clôture de la 0.24

[Essais, dont les parties non essayées sur PC](novaOS/docs/essais-v0.26.12.md) · [English](novaOS/docs/essais-v0.26.12.en.md) · [Dossier de clôture de la 0.24](novaOS/docs/cloture-v0.24.0.md)

- **Un `protect` interrompu ne rend plus illisible le fichier suivant.** Avant, le fichier créé ensuite, même par un autre compte, héritait de ses droits.
- **Une clé pleine reste utilisable** : `ls` et `cat` marchent, la session s’ouvre, et retirer un fichier rend la place.
- **Retirer la clé plusieurs fois sans redémarrer ne bloque plus les programmes.** Avant, plus rien ne se lançait après cinq retraits environ.
- **Limite.** Sur une clé tout à fait pleine, un compte neuf ne peut pas avoir son dossier : sa session reste en mémoire.

## NovaOS v0.26.11 — une interruption par carte

[Essais, dont les parties non essayées sur PC](novaOS/docs/essais-v0.26.11.md) · [English](novaOS/docs/essais-v0.26.11.en.md) · [Protection DMA permanente](novaOS/docs/protection-dma-permanente.md)

- **Chaque carte a sa propre interruption**, même quand plusieurs partagent une unité VT-d. Avant, seule la première l’obtenait, et un second contrôleur USB devait être interrogé en boucle.
- **Les cartes restent isolées.** Une route n’accepte que les messages de sa carte. Une table modifiée hors du noyau fait refuser toute nouvelle route.
- **Limite.** 255 routes par unité VT-d. La carte réseau n’a pas de pilote dans le noyau ordinaire : son partage avec l’USB reste à essayer.

## NovaOS v0.26.10 — écran de connexion, ports USB bloqués, verrouillage automatique

[Utilisation, règles et limites](novaOS/docs/securite-v0.26.10.md) · [Essais, dont les parties non essayées sur PC](novaOS/docs/essais-v0.26.10.md) · [English](novaOS/docs/essais-v0.26.10.en.md)

- **Plus de session sans compte.** Une clé neuve ne permet que de créer l’administrateur. Ensuite, un écran de connexion propose de se connecter, d’éteindre ou de redémarrer.
- **Des comptes illisibles ferment le PC** : personne ne se connecte, et aucun nouvel administrateur ne peut être créé.
- **Un administrateur peut bloquer les ports USB**, pour un compte ou pour tout le serveur, avec `usb --block` et `usb --unblock`. Restent admis les claviers présents au démarrage, la clé de sécurité et la clé de démarrage.
- **L’écran se verrouille après 15 minutes sans frappe.**
- **L’attente après des mots de passe faux survit à l’arrêt du PC.** Les essais manqués sont inscrits sur la clé avant la réponse.
- **Connexion plus rapide** : NovaOS n’écrit et ne relit que ce qui change dans le registre des comptes.
- **D’autres clés USB peuvent rester branchées au démarrage.** NovaOS trouve la clé de démarrage et écarte les autres. Devant une copie, il demande.
- **Limites.** L’attente recommence entière à chaque démarrage. Le blocage est lu avec les comptes, quelques secondes après le démarrage. Une clé de la 0.26.9 n’est pas convertie.

## NovaOS v0.26.9 — connexion par clé de sécurité, codes ou carte à puce

[Utilisation, conception et limites](novaOS/docs/connexion-v0.26.9.md) · [Essais, dont les parties non essayées sur PC](novaOS/docs/essais-v0.26.9.md) · [English](novaOS/docs/essais-v0.26.9.en.md)

- **Un compte peut demander une seconde preuve après son mot de passe** : une clé de sécurité FIDO2 comme une YubiKey (`fido`), sa carte à puce et son code PIN (`piv`), ou les codes à 6 chiffres d’une application (`totp`).
- **Retirer la clé qui tient la session verrouille l’écran aussitôt.** Le rouvrir demande le mot de passe et la seconde preuve.
- **Avec une clé ou une carte, le mot de passe seul n’ouvre plus les fichiers chiffrés**, même sur une copie de la clé USB.
- Un administrateur peut exiger une méthode avec `useradd --force` ou `usermod --force`. Le compte l’inscrit à sa connexion suivante.
- Clé ou téléphone perdus : le mot de passe et le code de secours ouvrent la session.
- **La clé USB de démarrage s’ouvre seule**, sans `Ctrl+O`. Les autres clés USB restent bloquées.
- **Toutes les options sont en anglais.** `protect --duree` devient `protect --duration`, `defaut` devient `default`, et `passwd --secours` devient `passwd --recovery`. Les anciens noms ne sont plus acceptés.
- **Limites.** Une seule clé de sécurité à la fois, et sans code PIN FIDO2. Les codes à 6 chiffres protègent la connexion, pas une copie de la clé USB. Le code de secours ne rouvre pas un écran verrouillé. Une clé de la 0.26.8 n’est pas convertie.

## NovaOS v0.26.8 — tâches planifiées de chaque utilisateur

[Utilisation, comparaison avec cronie et limites](novaOS/docs/taches-v0.26.8.md) · [Essais, dont les parties non essayées sur PC](novaOS/docs/essais-v0.26.8.md) · [English](novaOS/docs/essais-v0.26.8.en.md)

Cette version réalise la phase 0.24.3.

- **Chaque compte planifie ses tâches avec `crontab`**, avec les options, le format et les messages de cronie 1.7.1. Elles passent même si personne n’est connecté, dès que la clé est ouverte.
- **Une tâche a les droits que son compte a au moment où elle démarre**, jamais ceux d’un administrateur. Elle n’ouvre aucune donnée surprotégée. Personne ne lit la table d’un autre compte, sauf un administrateur, et le journal de sécurité le montre.
- La sortie de chaque tâche est dans `/var/log/cron`, que seul son compte peut lire.
- **Windows+L et Ctrl+Alt+L verrouillent l’écran, Ctrl+L l’efface.**
- **Les pages de manuel sont refaites**, avec titres, retraits, gras et souligné. À l’écran du PC, elles sont en français au départ.
- `vi` termine la dernière ligne par un saut de ligne.
- **Limites.** Les tâches passent une par une. `nsh` les exécute, sans redirection. Aucun courrier n’est envoyé. Une clé de la 0.26.7 n’est pas convertie.

## NovaOS v0.26.7 — fichiers chiffrés et données surprotégées

[Utilisation, règles et limites](novaOS/docs/chiffrement-v0.26.7.md) · [Essais, dont les parties non essayées sur PC](novaOS/docs/essais-v0.26.7.md) · [English](novaOS/docs/essais-v0.26.7.en.md)

Cette version réalise la phase 0.24.2.

- **Chaque compte choisit de chiffrer son dossier personnel**, oui par défaut. Qui prend la clé USB n’y lit ni le contenu, ni les noms des fichiers. Un administrateur non plus.
- **`protect` surprotège un fichier ou un dossier, même contre un programme de sa propre session.** Le noyau demande l’accord pour chaque programme : une fois, 15 minutes ou non, puis le mot de passe. `logout` et `lock` retirent les accords.
- `protect --duree` règle cette durée pour chaque compte. `unprotect` rend une copie ordinaire, pour la partager. L’original reste surprotégé.
- **Un code de secours rouvre les fichiers si le mot de passe est oublié.** Il est montré une seule fois et ne sert qu’une fois. `passwd --secours` le remplace.
- Le mot de passe donné par un administrateur est provisoire. Il n’ouvre pas les fichiers chiffrés.
- `ls -l` montre `c` pour chiffré et `S` pour surprotégé. `man protect`, `man unprotect` et `man passwd` existent en français et en anglais.
- **Limites.** Tailles, dates, arborescence et noms des comptes restent visibles. Une ancienne copie de la clé remise en place n’est pas détectée. Sans mot de passe ni code de secours, les fichiers chiffrés sont perdus. Une clé de la 0.26.6 n’est pas convertie.

## NovaOS v0.26.6 — chaque utilisateur a ses fichiers

[Utilisation, règles et limites](novaOS/docs/fichiers-v0.26.6.md) · [Essais, dont les parties non essayées sur PC](novaOS/docs/essais-v0.26.6.md) · [English](novaOS/docs/essais-v0.26.6.en.md)

Cette version réalise la phase 0.24.1 : des autorisations sur les fichiers, gardées après l’arrêt.

- **Chaque compte a un dossier privé, `/home/nom`, gardé sur la clé de démarrage.** `login` l’ouvre, `logout` le ferme et efface l’écran. Le SSD du PC n’est jamais touché.
- `/commun` sert au partage. `chmod`, `chgrp` et `chown` règlent les droits, `ls -l` les montre.
- **Le noyau désigne au service de fichiers le compte servi.** Ni `nsh` ni un programme ne peut en annoncer un autre. Les droits sont vérifiés à chaque accès.
- Un administrateur ne lit pas les fichiers des autres sans se les donner, ce qui se voit.
- Un catalogue des droits absent ou abîmé ferme tous les fichiers. Rien n’est réparé en silence.
- Sans compte, `nsh` garde son disque en mémoire et ne voit rien de la clé.
- **L’écran passe à 211 colonnes sur 57 lignes** en 1920 × 1080, avec la police 8 × 16. L’apostrophe courbe s’affiche.
- **Limites.** Les fichiers ne sont pas chiffrés : qui prend la clé peut les lire. Réécrire une image sur la clé efface comptes et fichiers.

## NovaOS v0.26.5 — des comptes utilisateurs sur PC

[Commandes, règles et limites](novaOS/docs/comptes-v0.26.5.md) · [Essais, dont les parties non essayées sur PC](novaOS/docs/essais-v0.26.5.md) · [English](novaOS/docs/essais-v0.26.5.en.md)

Cette version termine la 0.24.0 pour un PC seul.

- **`useradd` crée un vrai utilisateur.** Le premier compte d’une clé neuve est administrateur. `login`, `logout`, `passwd`, `users`, `groupadd`, `usermod` et `userdel` complètent.
- **Les comptes restent sur la clé de démarrage**, dans une partition à part. Le SSD du PC n’est jamais touché. Ctrl+O ouvre la clé, une seconde fois y dépose le journal de démarrage.
- **Les mots de passe ne passent ni par `nsh` ni par un programme.** Le noyau les fait saisir sous la commande, avec le témoin « Saisie protégée par NovaOS » en haut de l’écran, et les remet à un service isolé, qui les vérifie avec Argon2id (64 Mio).
- Ctrl+L ou `lock` masque l’écran jusqu’au mot de passe. Après trois erreurs, l’attente augmente.
- `audit` montre qui a créé, changé, ouvert ou verrouillé quoi. Il est gardé d’un démarrage à l’autre.
- L’invite commence par le compte : `theo@novaos`. Le signe final est `#` pour un administrateur. `%n`, `%m` et `%#` suivent.
- **L’écran démarre en 1920 × 1080**, soit 190 colonnes sur 51 lignes dans `nsh`, avec une police plus grande. Un écran sans ce mode garde la taille choisie par le PC.
- **Limites.** Les fichiers ne sont pas encore séparés entre utilisateurs. Réécrire une image sur la clé efface les comptes. Qui prend la clé peut la copier.

## NovaOS v0.26.4 — l’invite de `nsh` se règle par `PROMPT`

[Codes, exemples et limites](novaOS/docs/nsh-invite-v0.26.4.md) · [Essais, dont les parties non essayées sur PC](novaOS/docs/essais-v0.26.4.md) · [English](novaOS/docs/essais-v0.26.4.en.md)

- **`PROMPT` accepte une partie des codes de zsh** : heure, date, dossier, signe final, couleurs, gras et plusieurs lignes.
- À l’écran d’un PC, `nsh` démarre avec une invite sur deux lignes : l’heure et le dossier, puis `-> %`. Au port série et dans les scripts, rien ne change.
- Rien n’est exécuté depuis l’invite. `$(…)` et tout code inconnu s’affichent tels quels.
- Un guillemet ou une apostrophe non fermés attendent la suite sur la ligne suivante, au lieu d’une erreur. Ctrl+C puis Entrée abandonne la saisie.
- Le terminal sait écrire en couleur et en gras. Seul `nsh`, propriétaire de la session, peut le demander : un programme ne peut pas imiter l’invite.
- Le SDK reste en 0.2.3 et le format du disque ne change pas.
- **Limites.** Essayé sous QEMU seulement. `PROMPT` n’est pas gardée d’une session à l’autre. `%n` et `%m` restent vides tant que NovaOS n’a ni compte ni nom de machine.

## NovaOS v0.26.3 — `vi` enregistre par-dessus un fichier existant

[Règles et limites](novaOS/docs/vi-v0.26.3.md) · [Essais, dont les parties non essayées sur PC](novaOS/docs/essais-v0.26.3.md) · [English](novaOS/docs/essais-v0.26.3.en.md)

- `:w`, `:wq` et `:x`, avec ou sans `!`, remplacent le fichier ouvert. Avant, il fallait choisir un autre nom.
- **L’ancien fichier reste entier jusqu’à ce que le nouveau soit prêt.** NovaFS écrit le nouveau à part, puis change le nom en une seule fois. Une coupure laisse l’un ou l’autre, jamais un mélange.
- `:w! nom` remplace un autre fichier existant, après `OUI`. `:w nom` le refuse.
- Un fichier changé par un autre programme pendant l’édition n’est jamais écrasé, même avec `!`.
- Un disque plein est annoncé par « espace insuffisant ».
- SDK 0.2.3 : le contrat des fichiers décrit la nouvelle portée `SELECT_REPLACE`. Les applications faites avec la 0.2.2 n’ont pas à être reconstruites. L’ABI native et le format du disque ne changent pas.
- La notice de licence de l’image donne maintenant l’adresse publique des sources exactes de NovaFS. L’ancienne menait à un dépôt devenu privé.
- **Limites.** `cp` et `mv` refusent toujours un nom occupé. Il faut la place des deux fichiers à la fois.

## NovaOS v0.26.2 — `nsh` à l’écran du PC

`nsh` et ses commandes dans le noyau ordinaire des PC x86_64, avec l’écran et les claviers du PC. [Essais, dont les parties non essayées sur PC](novaOS/docs/essais-v0.26.2.md) · [English](novaOS/docs/essais-v0.26.2.en.md)

- `nsh` remplace l’invite `nova>`, qui recopiait seulement le texte. `ls`, `cat`, `cp`, `mv`, `more`, `vi`, `wc` et les autres commandes s’utilisent au clavier interne ou à un clavier USB accepté.
- **Les fichiers sont en mémoire.** Un disque NovaFS de 8 Mio est créé à chaque démarrage et disparaît à l’arrêt. Il survit à `exit`, qui rouvre une session. Ni le SSD ni la clé USB ne sont utilisés.
- `vi` prend tout l’écran. Un nouvel avis USB prend sa première ligne, quelques secondes ou jusqu’à la réponse.
- `vi` accepte `:w!`, `:x!` et `:wq!`. Le `!` ne force rien : un fichier existant n’est jamais remplacé. Après `:w`, `:wq` quitte, alors qu’il était refusé.
- **Défaut corrigé.** La mémoire libre semblait baisser après la première session. Ce n’était pas une fuite : les tables de la protection DMA du disque étaient créées pendant cette session, puis gardées. Elles le sont maintenant au démarrage.
- Le registre ABI de NovaSDK suit une ligne déplacée du noyau. L’ABI et le SDK 0.2.2 ne changent pas.
- Le verrou de NovaShell accepte des versions successives, comme ceux de NovaKernel et NovaNet.
- **Limites.** `nsh` n’a pas de redirection `>`. `vi` refuse Début, Fin et Suppr. `Ctrl+L`, `Ctrl+N` et `Ctrl+O` restent réservés à l’USB.

## SDK `nova-system` 0.2.2

La bannière garde 0.26.1. Les sources du noyau, ses pilotes et l’ABI ne changent pas. `nsh`, `cp`, `more`, `vi` et `wc` sont seulement recompilés avec le nouveau numéro du SDK.

- `make abi-check`, donc `make kernel`, passe de nouveau. Deux liens du registre ABI visaient d’anciennes lignes du noyau depuis la 0.26.0.
- Les applications ARM faites avec le SDK portent les pastilles BTI. Les construire demande la chaîne `nightly-2026-12-18`. Une application ARM faite avec la 0.2.1 est à reconstruire. Les applications x86_64 restent sur Rust stable.
- **Essayé sur PC**, le 26 décembre 2026, sur le Dynabook : démarrage du noyau ordinaire avec l’option `etapes-ecran`, protection DMA, IBT, clavier et journal sur la clé. **Non essayé sur PC :** les commandes recompilées et les applications du SDK, essayées sous QEMU, et cette version sur le MSI. Les commandes n’ont pas été rejouées sur ARM.

## NovaOS v0.26.1 — Journal sur la clé de démarrage

Clés et disques USB dans le noyau ordinaire des PC x86_64, pour un seul usage : garder le journal du démarrage. [Essais, dont les parties non essayées sur PC](novaOS/docs/essais-v0.26.1.md) · [English](novaOS/docs/essais-v0.26.1.en.md)

- **Une clé ou un disque branché reste bloqué.** `Ctrl+O`, depuis un clavier autorisé, permet un seul dépôt du journal ; `Ctrl+N` refuse. Sans clavier autorisé, la clé reste fermée.
- NovaOS n’écrit que sur la clé qui a démarré le PC, et seulement dans la partition NOVALOGS, lisible sous macOS et Windows. Chaque dépôt est relu. Un ancien journal n’est jamais effacé : la clé en garde huit.
- Les protocoles BOT et UAS sont pris en charge. Tailles et réponses annoncées par l’appareil sont vérifiées ; à la première incohérence, il est abandonné.
- Une clé qui se présente aussi comme un clavier, ou comme un autre appareil, est refusée.
- `boot/novalogs/cle.py` fait l’image de la clé à partir de l’ISO.
- **Limites.** NovaOS ne montre pas les fichiers d’une clé et n’en copie aucun. Le journal n’est pas chiffré et s’arrête à 64 Kio. Un pilote USB pris en main pourrait écrire ailleurs sur une clé branchée.
- **Défaut connu depuis la 0.26.0.** `make abi-check`, donc `make kernel`, s’arrête : deux numéros de ligne du registre ABI de NovaSDK sont périmés. L’ABI ne change pas.

## NovaOS v0.26.0 — Pile USB

Claviers et hubs USB dans le noyau ordinaire des PC x86_64. [Essais, dont les parties non essayées sur PC](novaOS/docs/essais-v0.26.0.md) · [English](novaOS/docs/essais-v0.26.0.en.md)

- Le pilote xHCI tourne hors du noyau, un programme par contrôleur. Le noyau contrôle chaque accès aux registres et VT-d limite la mémoire que la carte peut lire ou écrire. Sans VT-d utilisable, l’USB reste coupé.
- **Un nouveau clavier USB est bloqué.** Avec un clavier déjà autorisé, `Ctrl+O` l’accepte et `Ctrl+N` le refuse. Sans clavier autorisé, il faut recopier sur lui un code à six chiffres affiché à l’écran. Trois codes faux imposent une attente, qui double à chaque fois.
- `Ctrl+L` interdit ou autorise les nouveaux appareils. Ce n’est pas encore un verrouillage de session.
- Tout autre appareil est refusé : clé, disque, souris, webcam, lecteur de carte.
- Une ligne de l’écran est réservée aux messages de l’USB.
- **Limites.** Pas de répétition d’une touche maintenue ni de voyants. Un clavier accepté peut taper ce qu’il veut. Les clés et disques USB sont prévus en 0.26.1.

## Clôture de la 0.25

La bannière garde 0.25.3 : le noyau et les programmes x86_64 ordinaires ne changent pas d’un octet. [Dossier de clôture](novaOS/docs/cloture-v0.25.0.md) · [English](novaOS/docs/cloture-v0.25.0.en.md)

- ARM : sur un processeur doté de BTI, `nsh` et le service NovaFS étaient arrêtés dès leur premier saut indirect, car aucun programme ne portait les pastilles attendues. Tous les programmes livrés les portent maintenant, `core` compris. La construction refuse un programme ARM sans pastille et `proc-test` vérifie qu’un saut vers une cible non marquée est toujours arrêté.
- ARM : le chargeur Limine livré transmet toute la mémoire au noyau. Sans ce correctif, environ un démarrage sur deux était refusé sur `-cpu max`. Le chargeur x86_64 ne change pas. [Chargeur ARM](novaOS/boot/limine-arm/README.md)
- Les programmes C et C++ de laboratoire sont construits avec `-fPIE` sur x86_64, comme les autres programmes.
- `make net-host`, `make net-profile` et `tests/threads.py` emploient le compilateur daté du noyau. Le banc de démarrage attend l’aléa propre au processeur émulé.
- **Limite.** Une application ARM faite avec le SDK 0.2.1 n’a pas de pastilles. Elle est refusée à la construction de l’image. Les applications x86_64 ne sont pas concernées.

## NovaOS v0.25.3 — Protection DMA permanente

Version corrective de la 0.25. Résumé pour les PC x86_64 : [protection DMA](novaOS/docs/protection-dma-permanente.md) · [English](novaOS/docs/protection-dma-permanente.en.md)

- À chaque démarrage, l’accès des cartes à la mémoire est coupé juste après la sortie du firmware. VT-d n’ouvre ensuite que les pages utiles à un pilote. Sans VT-d utilisable, les cartes PCI restent coupées.
- Les interruptions des cartes à l’ancien format sont refusées. Avant la pose, le noyau relève et masque toutes les entrées de l’IOAPIC, qu’il n’utilise pas : un firmware peut en laisser une ouverte.
- Le noyau ordinaire utilise l’horloge de chaque processeur (LAPIC) et relève le clavier à chaque tic. L’ancienne horloge du PC ne répond pas sur certains portables.
- L’écran et le rapport de la clé diagnostic tirent leur numéro de la même source.
- Filtre des appels : dès qu’un programme pose une restriction, tout numéro hors de la table termine le programme. Un futur appel ne peut plus y échapper.
- Aléa des programmes : l’appel est refusé, sans aucun octet, si le processeur n’a pas de générateur matériel en état.
- Le SDK `nova-system` passe en 0.2.1 : applications à adresse fixe, archive complète, modules `random` et `filter`.
- **Parties non essayées sur PC**, vues seulement sous QEMU : refus du filtre et de l’aléa, cartes hostiles ou branchées à chaud, service Ethernet complet, NovaAuth, stockage sur de vrais disques, programmes du SDK et toute la version ARM. [Détail des essais](novaOS/docs/essais-v0.25.3.md) · [English](novaOS/docs/essais-v0.25.3.en.md)
- NovaFS garde la version v0.9.13 P9, l’ABI native la version 1. Les commandes et `nsh` gardent leur numéro 0.20.0.

## NovaOS v0.20.0 — Clôture du jalon Rust et livraison du SDK 0.2.0

- `JoinHandle::join(&self)` conserve le droit de collecte après une attente annulée. En 0.1.0, le passage du handle par valeur déclenchait son détachement à la sortie en erreur. Les deux invités QEMU ont vérifié le transfert du droit à un autre thread du processus et la collecte unique du résultat. [Contrat et qualification](novaOS/docs/rust-sdk-phase2-v0.20.0.md)
- Le SDK source permet la compilation croisée hors dépôt. L’archive contient la crate, les définitions ABI, le script de liaison et l’exemple à deux threads. La matrice des anciens et nouveaux clients couvre AArch64 et x86_64. [Archive et empreinte](distribution/README.md) · [Matrice de compatibilité](novaOS/docs/compat-rust-sdk-v0.20.0.md)
- Les deux phases sont intégrées dans `main`. La livraison officielle comprend le SDK et sa documentation. Le gel porte sur la propriété du droit de jonction, sa conservation après annulation, son transfert et la collecte unique. Les signatures Rust restent expérimentales. NovaFS porte la version v0.9.13 P9 et l’installateur UTM la version v0.17.0. [Dossier de clôture](novaOS/docs/cloture-rust-v0.20.0.md)

## NovaOS v0.20.0 — Intégration source de la phase 1 Rust et threads

- La bibliothèque Rust `nova-system` 0.1.0 expose les capacités IPC, le processus, le tas, l’horloge et les opérations de fichiers et de répertoires délégués. Les applications Rust `no_std` utilisent la porte native v1 et le chargeur ELF statique existant. [API Rust](https://github.com/NaviStorm/NovaOS/blob/ee372d682aa18fe2322f0659c8d142e2ecc3adb9/novaOS/libs/nova-system/src/lib.rs) · [ABI](novaOS/docs/abi.md)
- Neuf appels ajoutent aux processus admis la création de threads dans le même espace mémoire, la terminaison, la jonction, le détachement, l’annulation coopérative, le TLS expérimental et l’attente/notification sur mot atomique. Le témoin de phase 1, compilé hors dépôt, a exercé ces interfaces sur QEMU AArch64 et x86_64 à 1, 2 et 4 vCPU. [Contrat et résultats de phase 1](novaOS/docs/rust-threads-v0.20.0.md)
- Le numéro 0.20.0 des manifestes et bannières identifie cette phase. À cette étape, les travaux suivants et la clôture de la version exigeaient une nouvelle décision MOA/MOE. [Qualification finale de la phase 1](novaOS/docs/qualification-rust-threads-v0.20.0.md)
- Les ISO de développement utilisent VirtIO-blk et le polling par défaut. L’archive installable UTM AArch64 porte la version v0.17.0 et le moteur NovaFS la version v0.9.13 au format P9. [Distribution](distribution/README.md)

## NovaOS v0.19.0 — Pilote NVMe isolé sur Q35

- Le pilote utilisateur NVMe identifié par le profil `nvme-lab` accède au namespace virtuel par des capacités de lecture, d’écriture et de synchronisation distinctes. Le courtier vérifie la complétion, les bornes du bail et l’état du domaine Intel VT-d. [Contrat matériel](novaOS/docs/nvme-phase2-contrats.md)
- NovaFS v0.9.13 P9 conserve les deux barrières de publication et rend l’état incertain lorsque F2 échoue. Le client peut alors lire le CID et le statut de la complétion en erreur. Les campagnes QEMU utilisent des disques jetables en secteurs de 512 et 4 096 octets. [Qualification NVMe](novaOS/docs/nvme-phase3-v0.19.0.md)
- Les ISO ordinaires AArch64 et x86_64 conservent VirtIO-blk et le polling. L’archive UTM distribuée reste celle de v0.17.0. [Versions et preuves de compatibilité](novaOS/docs/validation/nvme-phase3-compatibilite.json)

## NovaOS v0.18.0 — Découverte matérielle et isolation des pilotes

- Découverte ACPI et PCI bornée, validation des BAR et attribution de ressources MMIO et IRQ au pilote EDU isolé sous QEMU. Le laboratoire qualifie la révocation et la destruction du pilote sur un, deux et quatre vCPU. [Découverte matérielle](novaOS/docs/materiel-v0.18.0.md) · [Qualification MMIO/IRQ](novaOS/docs/materiel-phase2-v0.18.0.md)
- Le profil expérimental Intel VT-d contrôle les traductions DMA de l’EDU directement raccordée à la racine Q35 x86_64. Les cadres restent épinglés si la fin de commande ou l’invalidation ne peut être confirmée. Le refus d’une écriture est vérifié indépendamment de sa notification. [Qualification finale et limites matérielles](novaOS/docs/materiel-phase4-v0.18.0.md)
- La version des sources passe à v0.18.0. L’archive UTM AArch64 distribuée porte la version v0.17.0. NovaFS conserve la version v0.9.13 et le format P9. [Contrôles de fusion](novaOS/docs/fusion-materiel-v0.18.0.md)

## NovaOS v0.17.0 — SMP et retrait des réservations DMA

- Le noyau démarre les processeurs secondaires sur AArch64 et x86_64. Les résultats couvrent 1, 2 et 4 vCPU. L’archive UTM AArch64 utilise un vCPU, le stockage classique, le polling VirtIO-blk et NovaFS v0.9.13 P9. [Qualification SMP et archive](novaOS/docs/fusion-smp-v0.17.0.md)
- Une expiration IPC fermait l’attente de l’appelant tout en laissant ouvertes les 256 pages réservées sur un autre canal. Le noyau ferme désormais l’admission avant le réveil et conserve les cadres d’une commande soumise jusqu’au retrait matériel confirmé. Le premier refus spontané AArch64/512 reste inexpliqué. [Cycle de vie et requalification](novaOS/docs/reservations-dma-v0.17.0.md) · [Diagnostic initial](novaOS/docs/qualification-stockage-v0.17.0.md)

## NovaOS v0.16.6

- Le stockage classique reste actif dans la distribution. Les pairs négocient la voie PAGE sur leur canal. Les composants de la v0.16.5 peuvent continuer à employer leurs interfaces publiées.
- VirtIO-blk conserve le propriétaire de chaque cadre DMA jusqu’au retrait confirmé et maintient en quarantaine les cadres encore accessibles. Le pilote utilise le polling par défaut.
- Les E/S groupées, le transfert multipage immuable et l’attente IRQ se qualifient dans des constructions expérimentales explicites. NovaFS reste en v0.9.13 P9. [Configuration, image et rapport de qualification](novaOS/docs/integration-v0.16.6.md)

## NovaOS v0.16.5

- Progression du montage P9 et copie par plage dans une destination sélectionnée par capacité. [Rapport de version](novaOS/docs/es-v0.16.5.md)
