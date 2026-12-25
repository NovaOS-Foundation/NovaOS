# v0.25.0 · Titulaire OEM en invité Q35

11 décembre 2026 · [English](README.en.md) · [Recette](reproduire.md) · [Six séries OEM](resultats.json) · [Témoins NET4](net4.json)

**Le pilote Ring 3 de chaque famille a programmé, utilisé et fermé le lot dont le noyau détenait le reçu.** La demande PORTAL, l'identité du processus, les allocations, le registre, le contrôle des descripteurs et le retrait ont été exécutés dans l'invité. Le superviseur a aussi arrêté le pilote avec un prêt RX encore dû. Le dépôt a conservé le lot après sa disparition. Le contrôleur, les causes, les traductions de carte, les agents et l'autorité de garde sont représentés en RAM. QEMU a démarré sans carte réseau.

## Révisions et chemin d'appel

| Dépôt | Entrée | Révision mesurée |
|---|---|---|
| NovaOS | `f28ba436b6dc00932de1f09a21dbf336ce11ed69` | `a0d3554e35d7995c84c6ed17936173e3511da1c2` |
| NovaKernel | `62e8dc4c498f5fa09706b10ba62edcb6f3523b57` | `b875773a98f89410f4a0f82b3e9fa98a225d428d` |
| NovaDrivers | `08cd874e0e1d09a7bddf27edc492485c585638a8` | `6c4c30c88b3c60188f9d1cdad379912e702d40a3` |
| NovaNet | `2ec802c3eac30bafda509eaa32a383b2714567de` | Inchangée |

Les neuf verrous ont été relus. Seuls ceux de NovaKernel et NovaDrivers ont changé. Le reçu d'assemblage est `d0a2311294a0f2cfe4bba38ef5d2bfe00d4dba8e3fff9cdae786391e3b97e61d`. Le lanceur effectivement exécuté depuis l'archive a pour SHA-256 `e20249629eb29db9a75b460a844d5866a9ab2a3336d64180c45e5a7a4c36cadf`. Sa version dans `b0add7eb4b700312f03905016b598a4e897e5e93` enlève un saut de ligne terminal. Le lecteur a contrôlé cette différence exacte et relu les six séries.

1. Le superviseur `campagne_oem` crée l'enfant et sa capacité SEND. Il refuse un registre d'unités déjà occupé. Le fournisseur dédié au banc prépare son unité et son voisin avec des cadres de l'allocateur invité. Le chemin `reserver → confier_oem → installer_oem` utilise `Domain.oem`, `Depot<RecuPrive>` et `Detention::avec_activite`. L'épingle conserve le véritable enfant par référence forte. Elle ne contient aucun second reçu.
2. Le pilote NovaDrivers propose les dix écritures depuis son port. `portail_oem` copie une seule requête de 128 octets sous la garde de l'ordonnanceur. Après libération de cette garde, `conduire_oem` emprunte exclusivement le reçu du dépôt, rapproche le titre courant et revalide aux bornes de la machine d'états. Aucune référence empruntée à l'espace utilisateur ne traverse la transition. Une nouvelle validation précède la copie du résultat, puis la consommation unique du droit d'armement représenté.
3. Le modèle lit les pages programmées du lot. TX et RX empruntent leurs chemins de dépôt, d'avis, de récolte puis de solde. Le pilote vérifie les 64 octets TX puis RX, avec les adresses MAC permutées et le dernier octet RX modifié. Il vérifie aussi la complétion propre à sa famille. L'avis RAM ne livre aucune IRQ ni aucun réveil RECEIVE. Le scénario vise le rang 1 et une opération par sens. Les 257 et 513 échanges restent qualifiés sur hôte à leur révision antérieure.
4. Le retrait actif garde la file de l'unité d'origine. Le consommateur RAM lit les commandes écrites, contrôle les deux mots, les bornes, le DID, le SID ou l'index, l'adresse du statut et le numéro de WAIT. Deux groupes sont consommés à la publication, trois au retrait. Le dernier WAIT peut être supprimé après consommation des commandes. Le rendu dépend également du journal, des pages, des causes, de la maîtrise du port et de la décision sérialisée avec la fermeture.

Dans l'assemblage mesuré, les points d'entrée sont `novaOS/kernel/src/sched/process/ipc/thread_probe.rs:810,933`, `ipc/mod.rs:357,399,529` et `syscall.rs:585` chez NovaKernel. La programmation et le retrait passent par `hardware/physical_dma/natif.rs:2851,2860`. Voir aussi `novaOS/user/ethernet-pci/acteur.rs:445–633` chez NovaDrivers et [le fournisseur Q35](../../../tests/vtd_natif/invite_oem.rs) dans NovaOS.

## Verdicts par démarrage

Q35 x86_64 TCG, 384 Mio, un vCPU, `-nic none`, démarrage VirtIO-blk. Les comptes TX et RX sont indiqués en ordre **déposés / terminés par le consommateur / soldés**. Les pages de données comprennent les anneaux. Les cinq tables sont comptées séparément.

| Scénario | TX | RX | Dernier état vérifié |
|---|---|---|---|
| TGP nominal | 1/1/1 | 1/1/1 | Un rendu de 258 pages et cinq tables. Contexte et route retirés. |
| ALX nominal | 1/1/1 | 1/1/1 | Un rendu de 259 pages et cinq tables. Index IRQ libre. |
| Mort TGP | 1/1/1 | 1/0/0 | Sortie imposée 125. Les 258 pages, cinq tables et l'index restent réservés. |
| Mort ALX | 1/1/1 | 1/0/0 | Sortie imposée 125. Les 259 pages, cinq tables et l'index restent réservés. |
| Révocation ALX après copie du plan | 0/0/0 | 0/0/0 | La fermeture réelle du titre empêche l'armement. Les 259 pages et cinq tables restent réservées. |
| Dernier WAIT absent, TGP | 1/1/1 | 1/1/1 | Retour attendu 5, lu 0. Le contexte et la route ont été enlevés. `Conserve(Retrait(DmaAvant))` garde 258 pages, cinq tables et l'occupation IRQ. |

Dans les cas de mort, le modèle synchrone avait déjà écrit la réception. Le consommateur n'avait pas encore rapproché cette fin du prêt. Dans chaque cas de conservation, la tentative de nouvelle ouverture a été refusée. Le tiers Ring 3 et la demande portant une incarnation altérée ont été refusés avant effet. Un second solde TX et une seconde fermeture après retrait nominal ont été refusés. Dans les six cas, le contrôle final retrouve le témoin du voisin, son contexte et sa route. Le voisin est synthétique. Les structures de service du modèle restent épinglées jusqu'à la fin du démarrage.

Le [lecteur](verifier.py) rapproche le journal série, le résultat de chaque VM, le chargeur configuré, le pilote incorporé, les empreintes des ELF, le reçu d'assemblage et la continuité des contrôles OVMF. Sept modifications de traces hors ligne sont refusées. Ce sont des tests du lecteur. Le décès du processus, la fermeture du titre et la consommation de commandes avec WAIT manquant ont, eux, eu lieu pendant les démarrages.

## Non-régression et limites

* Darwin ARM64 et x86_64 sous Rosetta ont exécuté chacun 44 tests de réservation et 55 tests Ethernet. Deux tests Ethernet exigent les pièces privées, relues séparément. La matrice des 40 refus Dynabook et 30 MSI, avec veto GM107, correspond au témoin. Le registre conserve 48 sélecteurs. Aucun ajout de droit public.
* Le profil OEM est incompatible à la construction avec Arm, l'admission Live A8, le diagnostic des décodeurs, VT-d natif Q35 et NET4. Les deux noyaux ordinaires compilés ne contiennent aucun des quatre marqueurs ni des symboles OEM recherchés. Les déclarations du fournisseur et de son constructeur sont conditionnées à la construction OEM RAM.
* NET4 a été rejoué à 384 Mio en Ring 3 Q35 et EL0 ArmVirt/GICv2 sur ses propres ELF. Sur chaque ISA, 4 104 TX engagés, 4 100 soldés et 4 dus, puis 4 044 RX engagés, 4 040 soldés et 4 dus à travers les scénarios. Les quatre dettes par sens correspondent aux scénarios de conservation. Les lecteurs et leurs contre-épreuves sont restés conformes.
* Aux chemins de construction maîtrisés de NET4, les acteurs diffèrent de 37 octets chacun dans des numéros de ligne. Les différences des noyaux chargés se trouvent dans ces acteurs incorporés et dans des localisations du noyau, respectivement 815 octets de localisation sur Arm et 826 sur x86. Les PT_LOAD exécutables sont identiques aux témoins. Sur les noyaux ordinaires, le premier rapprochement avec l'archive d'un autre chemin a montré 244 591 et 341 957 octets différents en données en lecture seule. La majeure partie se trouve dans douze exécutables incorporés sur chaque ISA. La reconstruction indépendante du témoin de départ au même chemin que le candidat laisse 77 et 86 octets de numéros de ligne, sans autre différence dans les PT_LOAD. Les textes sources désignés sont identiques. Les noyaux ordinaires sont analysés sans démarrage dans cette tranche.
* Un premier assemblage `0cc645cc59a43e654d7441d7960bf2d33f289fd8` a été refusé par le compilateur. Le contrôle final comparait trois compteurs à un couple. La correction `a0d3554e` contrôle les trois compteurs. Les six régressions et les résultats initiaux sont conservés. Le dépouillement automatique `rust-objcopy` signale un SIGABRT et une libLLVM introuvable. La construction a abouti et la passe explicite `llvm-objcopy` a produit l'ELF mesuré. Aucune cause d'écart binaire n'est attribuée à cet avertissement. L'assembleur a également refusé à juste titre la demande de reconstruire un ancien verrou avec les outils courants. Le témoin à chemin constant réutilise la composition initiale vérifiée.
* Les autres points de 4 à 128 Gio, la pression mémoire, le SMP, la réception par un pair externe, la performance et les protocoles complets sur OEM n'ont pas été exercés. Le périmètre est celui du premier aller-retour du titulaire. Le 82574L et la continuité NVMe/AHCI restent à leurs révisions et preuves antérieures. Leurs chemins matériels sont exclus du profil et aucun de leurs essais n'est compté ici. Les fenêtres matérielles tardives et MSI 3/4 restent ouvertes.

## Critères restant ouverts

| Étape | Pièce manquante pour conclure |
|---|---|
| Admission de chaque PC | Garde dès la première exposition, titre de programmation, continuité de la remise et liaison authentifiée des identités 16/32 octets. |
| Échange actif sur I219 ou E2400 | Transport MAC/PHY autorisé, observations réelles du contrôleur et livraison de la cause au bon destinataire. Une trame transformée dans le modèle ne prouve pas sa livraison sur câble. |
| Retrait après trafic physique | Preuves propres à chaque plateforme du repos, des prêts, du traitement des IRQ et de la fin des DMA, avec NVMe ou SATA préservé. |

A8 fermé. v0.25.0 ouverte. Aucun essai physique, USB, publication, fusion ni mandat 3. La feuille de route officielle reste inchangée.

## Conservation et banc

L'archive privée `OS-archives/v025-titulaire-invite-1211` occupe 63,1 Mio. Les 165 entrées du manifeste ont été revérifiées avant suppression des temporaires. Son SHA-256 est `add70516b5e0c7ea1e3f96d57689da63a50a4fbccaea1ffce3bcf2847ac2b9d0`. Le fichier [reception.json](reception.json) donne les écarts mesurés dans les ELF. Les écarts, les journaux d'échec et le reçu de nettoyage restent dans l'archive.

Le pic de travail prévu était de 5 Gio. Les deux répertoires temporaires occupaient ensemble 3,95 Gio à leur dernière mesure. L'espace libre initial était de 314,26 Gio, son minimum échantillonné de 310,15 Gio et la mesure après nettoyage de 312,14 Gio. OS-build est revenu à ses 4,38 Gio initiaux. Ces valeurs sont des mesures du volume partagé. Elles ne permettent pas d'attribuer toutes ses variations à la campagne.

Les huit démarrages ont leurs contrôles de magasin. Les copies temporaires ont été retirées. Aucun processus QEMU ni verrou détenu à la clôture. Les deux répertoires de construction ont été supprimés après contrôle des lecteurs, des liens, des images et des dépendances. Les travaux suspendus et les fichiers locaux préexistants n'ont pas été modifiés.

Un chantier de développement sur trois fournisseurs, avec un checkout par dépôt examiné. NovaOS, NovaKernel et NovaDrivers ont chacun deux branches locales, NovaNet une. Les références distantes hors HEAD disponibles localement sont respectivement 1, 1, 1 et 0. Le décompte sur GitHub n'a pas été actualisé, conformément à l'absence de contact extérieur. Aucun worktree ajouté ou retiré. Le plafond de 120 minutes est partagé avec les deux étapes hôtes déjà reçues, évaluées à 69 minutes au début de la tranche invitée.
