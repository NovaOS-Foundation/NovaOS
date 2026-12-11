# Avis au pilote OEM invité et échanges prolongés

**Verdict.** Le pilote NovaDrivers en Ring 3 reçoit les avis par IPC et récolte les descripteurs du lot OEM détenu par le noyau. Sous Q35, les profils TGP et ALX ont achevé chacun 257 puis 513 paires en conservant le lot, le port, l’incarnation et l’armement unique pendant chaque série. La série de 513 paires rend 513 crédits TX et solde 513 prêts RX. Le retrait terminal rend une seule fois les pages et les tables du lot. [Résultats et empreintes](resultats.json)

## Portée de la preuve

Le mode privé `ethernet-oem-ram` exécute le processus, PORTAL, RECEIVE, l’ordonnanceur, l’allocateur invité et le registre de domaines sur le BSP x86_64. Le superviseur attribue la racine RECEIVE au processus titulaire. La progression du contrôleur TGP/ALX, les causes, l’autorité et la consommation de la file d’invalidation sont représentées en RAM. QEMU est démarré avec une vCPU, 384 Mio, `-nic none`, `sata=off` et un disque de démarrage VirtIO-blk. La campagne laisse ouverts la garde de plateforme, les IRQ et le drainage physiques.

## Notification, récolte et fermeture

1. Dans `portail_oem`, le noyau copie la commande issue du vrai processus, examine le titre SEND épinglé, puis appelle le dépôt hors de la garde de l’ordonnanceur. L’action privilégiée `Geste::Avis` vérifie le rang du journal, la progression RAM, la cause de la famille et la case du lot.
2. Sous la garde de l’ordonnanceur, le noyau retrouve le même enfant, la même incarnation, le dépôt détenu, les références générationnelles de la racine et de l’endpoint RECEIVE et leurs droits. Il sérialise la validation et `add_notification` avec la fermeture. L’emplacement unique garde l’avis jusqu’à la récolte. Le doublon est refusé. Un avis distinct reçoit `WOULD_BLOCK` avant consommation de sa cause et peut être repris ensuite.
3. En Ring 3, le pilote vérifie le type, la cause et les champs du message reçu, puis appelle PORTAL pour récolter et solder. Les comptes TX et RX évoluent indépendamment. Les traces rattachent chaque récolte échantillonnée au PID, au rang absolu, à l’index modulo 256 et à une empreinte cumulative des 64 octets effectivement relus. Le lecteur recalcule les octets attendus, y compris les adresses MAC et l’origine de la réponse du pair RAM. Au rang pair, RX est servi à partir de la copie conservée par le pair lors de la transmission précédente. Le DMA simulé ne relit pas un tampon TX déjà rendu.
4. Dans le cas différé, le superviseur retient le premier avis RX jusqu’au vrai `Blocked(Ipc(cookie))` du fil destinataire. Il observe ensuite `Ready`. Ce délai est imposé par le banc. À la perte du titulaire, la purge relève et efface les bits, annule l’attente le cas échéant et invalide la livraison sous la même garde. Le registre conserve les ressources incertaines.

## Scénarios du candidat

Chaque ligne a été exécutée séparément sur TGP et ALX. Les triplets comptent les opérations déposées, récoltées et soldées pour le sens indiqué. Chaque démarrage utilise une nouvelle incarnation du banc.

| Scénario par famille | Avis / récoltes | Compte final TX et RX | Décision |
|---|---:|---|---|
| Deux paires, ordres de récolte alternés | 4 / 4 | 2/2/2 par sens | Rendu unique |
| 257 paires | 514 / 514 | 257/257/257 par sens | Rendu unique |
| 513 paires | 1 026 / 1 026 | 513/513/513 par sens | Rendu unique |
| Mort imposée après livraison de l’avis RX | 2 / 1 | TX 1/1/1, RX 1/0/0 | Bit purgé, lot conservé |
| Fermeture du canal pendant RECEIVE | 1 / 1 | TX 1/1/1, RX 1/0/0 | Attente annulée, remise différée refusée, lot conservé |
| Dernier WAIT du modèle supprimé | 4 / 4 | 2/2/2 par sens | Conservation malgré les soldes |

Les traces des deux premières paires montrent successivement TX 1/1/1 avec RX 1/0/0, puis RX 2/2/2 avec TX 2/1/1. Les rangs 255/256/257 et 511/512/513 utilisent les index 254/255/0, indépendamment par sens. L’adressage conserve le pas RFD ALX de 8 octets et les pas de 16 octets des TPD, RRD et descripteurs TGP. Aux retours d’index, le pilote soumet à nouveau un avis d’un rang antérieur, vérifie son refus et poursuit avec les comptes courants. Le rang absolu est une connaissance du modèle et du journal. Les descripteurs physiques ne fournissent aucune preuve supplémentaire de génération dans ce résultat.

Les refus comprennent aussi l’incarnation périmée avant la programmation et pendant un avis valide, une cause discordante, un second envoi du même avis, l’appel de récolte avant RECEIVE et le double solde. Dans les deux essais de perte, un nouveau processus réellement exécuté vérifie le refus de l’ancien PORTAL et de l’ancienne racine RECEIVE, puis reçoit `WOULD_BLOCK` sur sa racine neuve. La réadmission sur le lot retenu est refusée. Le témoin voisin reste intact. Le lot conserve 258 pages TGP ou 259 pages ALX et cinq tables. [Recette et contre-épreuves de lecture](reproduire.md)

## Révisions et réception du 11 décembre 2026

| Dépôt | Entrée | Candidat mesuré |
|---|---|---|
| NovaOS | `0b681864b017acde293a547c31d47ed051f80dd2` | `45244a61543952a24e9535060d686760e6ace2af` |
| NovaKernel | `b875773a98f89410f4a0f82b3e9fa98a225d428d` | `9220036063b7c05c51b8509900f963bfd0416747` |
| NovaDrivers | `6c4c30c88b3c60188f9d1cdad379912e702d40a3` | `d4d1337c67f1bef9391eb79dc14abc6b75c081e5` |
| NovaNet | `2ec802c3eac30bafda509eaa32a383b2714567de` | `2ec802c3eac30bafda509eaa32a383b2714567de` |

Seuls les verrous NovaKernel et NovaDrivers ont évolué. Les neuf verrous et l’assemblage ont été vérifiés. La pointe de remise ajoute le rapport, les résultats et le lecteur hors ligne. [English report](README.en.md)

| Produit ou banc | Exécution et portée |
|---|---|
| Q35 OEM, `qa2` et `qa3` | 12 démarrages du tableau, puis les six témoins OEM du mandat précédent sur les mêmes ELF du noyau, de l’acteur et du chargeable. Les 12 démarrages préliminaires `qa1` appartiennent à une autre révision. |
| NET4 Q35 Ring 3 et ArmVirt/GICv2 EL0 | Un démarrage à 384 Mio par ISA, avec les ELF propres à NET4. Chaque série comporte 8 140 récoltes et dix réveils. Les lecteurs ont refusé respectivement 793, 30, 54 et 20 altérations hors ligne sur chacune. Les neuf altérations du lecteur OEM sont distinctes. [Reçus NET4](net4.json) |
| Hôtes Darwin ARM64 et x86_64 Rosetta | Par ISA, 44 tests de réservation, refus de compilation E0502 attendu, 55 tests Ethernet ordinaires. Les deux tests spécialisés ont aussi été exécutés dans leur banc de prise et de relecture DMAR. |
| Profils ordinaires et exclusions | Construction et analyse des deux noyaux ordinaires. Cinq combinaisons incompatibles refusées. Marqueurs et symboles privés du fournisseur absents des deux noyaux ordinaires. Les diagnostics physiques, le 82574L et les lectures autonomes NVMe/AHCI gardent leurs propres preuves historiques. |

**Comparaison des ELF.** L’ancienne comparaison des noyaux ordinaires construits à des emplacements différents laissait 458 055 octets chargés inexpliqués sur x86_64 et 409 857 sur Arm. Le témoin a été reconstruit avec son propre assembleur versionné, ses neuf verrous, les mêmes outils, les mêmes options et au même chemin de compilation que le candidat. Dans cette comparaison, les 64 octets différents sur x86_64 et les 59 sur Arm appartiennent à des positions de source en `.rodata`. Aucun écart résiduel dans les segments chargés, après attribution de ces octets. La disposition des segments et le code restent identiques dans cette paire contrôlée. Les ELF bruts demeurent distincts. Pour les deux noyaux NET4, les 855 octets différents sur Q35 et 848 sur Arm sont rattachés aux positions de source, dont 53 dans chaque acteur incorporé. Les ELF OEM ont changé fonctionnellement et ont été démarrés. Les empreintes complètes par produit se trouvent dans [la réception binaire](reception.json).

**Incidents.** Dans la construction intermédiaire, la variante `Geste::Avis` masquait la structure privée de même nom. Le noyau final distingue leurs noms. Un premier contrôle négatif du lecteur sélectionnait deux lignes candidates. La mutation cible désormais le solde RX attendu. L’arrêt demandé a interrompu les lecteurs Arm après la fin normale de la VM. Après vérification des 304 entrées du manifeste de pause, les lectures des deux séries ont abouti dans de nouveaux répertoires. Aucun redémarrage après la pause. Pour reconstruire le témoin ordinaire, l’assembleur a refusé la révision étrangère. La reconstruction a utilisé l’assembleur et les verrous de cette révision dans une copie locale distincte.

**Limites.** La taille de 384 Mio exerce la livraison et le retour d’indice. Les capacités et la conversion des adresses du profil sont inchangées. Les tailles 4, 16, 32, 64 et 128 Gio, la pression mémoire, la performance et le SMP restent hors de cette réception. Les registres de trajectoires conservent 40 refus Dynabook, 30 MSI et le veto GM107. Le contrôle ABI a retrouvé 257 fonctions, 17 domaines, 48 sélecteurs et 12 paires de fiches FR/EN. La réserve historique MSI 3/4, le décès entre consommation TX et DD et l’ancienne opération DMA/IRQ après scellement restent ouverts. La racine et l’endpoint du nouveau processus ont occupé d’autres emplacements lors des quatre contrôles de purge.

Le passage aux PC dépend encore d’un producteur applicable de garde et de titre actif, de la liaison authentifiée des identités de démarrage de 16 et 32 octets, du transport et des observations MAC/PHY, puis de la preuve effective du routage et du drainage IRQ/DMA de chaque plateforme. Le mandat physique 3 attend son autorisation. A8 fermé, v0.25.0 ouverte.

## Conservation et clôture

Les séries `qa1`, `qa2`, `qa3`, les deux traces NET4, les ELF mesurés, les empreintes des lanceurs, les refus et les bilans avant/après sont conservés dans l’archive privée `OS-archives/v025-avis-oem-1211`. Le catalogue `MANIFESTE` couvre 342 pièces avant nettoyage. `FIN.sha256` le relie aux derniers contrôles. Les magasins originaux ont conservé leurs empreintes, les copies ont été retirées et le verrou QEMU est libre.

L’outil `rust-objcopy` a émis SIGABRT pendant le retrait automatique des informations de débogage (bibliothèque LLVM introuvable). La compilation a abouti. Le lanceur Q35 a produit le chargeable avec sa passe explicite `llvm-objcopy --strip-all`. Les comparaisons portent sur les produits effectivement conservés. Une tentative de réécriture globale du fichier noyau a été refusée lors du développement et abandonnée.

Après vérification des copies archivées et des dépendances, les trois répertoires de compilation privés ont été retirés. Deux tentatives de nettoyage se sont arrêtées avant suppression, la première sur le changement d’avertissement SMB de `lsof`, la seconde sur une sortie temporairement non vide. Le contrôle final a vérifié le montage distinct et l’absence de lecteurs. Le volume de travail affichait 312,03 Gio libres au début, 303,28 avant le retrait et 305,50 juste après. Les trois répertoires représentaient environ 5,41 Gio et l’archive environ 77 Mio. Le total de `OS-build` après retrait était de 4,38 Gio.

Un chantier de développement pour les quatre fournisseurs suivis. NovaOS, NovaKernel et NovaDrivers comptent chacun deux branches locales et un worktree. NovaNet compte une branche locale et un worktree. Les références distantes *en cache* comptent respectivement 1/1/1/0. Aucun accès à GitHub pour un décompte en direct. Les travaux suspendus et le gel `33bfa7c6` sont préservés. Environ 45 minutes actives sur 120, pause exclue, dont environ 33 avant la pause.
