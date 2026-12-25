# NovaOS v0.25.0 · Réservation PCI et projections CPU du NVMe

13 décembre 2026 · [English](README.en.md) · [Recette, références et preuves](reproduire.md) · [Registre précédent](../v025-registre-nvme/README.md)

**Dynabook I219-V13 — prise physique non testée. Conditions logicielles d’admission non satisfaites. Faisabilité matérielle indéterminée.**

**MSI E2400 — prise physique non testée. Conditions logicielles d’admission non satisfaites. Faisabilité matérielle indéterminée.** Les résultats passifs de `7fde4fa2` restent distincts. A8 fermé, Live inchangé, mandat physique 3 non engagé.

## Avant la première vue CPU

Dans le profil privé `nvme-registre-lab`, le gestionnaire qui a vérifié l’inventaire conserve le BAR0 mémoire entier de `0000:00:06.0` et délivre une seule clé à ce BAR. Le numéro local au noyau ne boucle pas et n’apparaît pas dans les traces. La clé accompagne le déplacement du BAR. Elle ne contient ni PID ni époque de bail. Une autre admission de géométrie identique échoue au contrôle.

Le contrat `Registre::verifier_alias` rapproche la clé, la fonction, l’identité PCI, la classe, l’emplacement physique et l’intervalle complet. Il exige l’unicité et l’absence de conflit sur les 16 Kio réservés. Les deux couples d’adresses physique et virtuelle doivent être alignés, dans l’ordre et exactement aux décalages 0 et 4 096 dans le plan du superviseur. Les deux pages MSI-X et PBA restent exclues de ce plan. Cette géométrie provient du profil Q35. Il n’y a ni quota de 16 Kio imposé aux autres périphériques, ni nouvelle allocation de page de périphérique.

Dans `nvme_domain.rs`, `discover` vérifie le plan complet avant la première pose, sous emprunt exclusif du registre. Seule la dépose confirmée des deux pages permet de former l’admission. Après la décision du gestionnaire Ring 3, `Domain::new` refait le contrôle avant sa première pose. La phase du domaine requiert la même clé et les deux reçus de pose pour lier le titulaire effectif et son époque. Deux baux successifs peuvent partager ces alias du domaine. Un bail retiré ne réautorise aucune pose.

## Contrat mémoire et repli

La fonction historique `memory::map_io` accepte une feuille déjà identique. Ce succès ne permettait pas de savoir qui avait posé la feuille. La sélection privée utilise `map_io_nvme_exclusif` dans le même emprunt des tables. Le prédicat commun `installer_feuille_io` n’appelle l’insertion que si le descripteur est absent. Une feuille déjà présente, même identique, est refusée par la variante exclusive. La voie ordinaire conserve sa réponse historique. Aucun incident réel de double attribution n’a été observé.

- Dans `memory/tables.rs::insert`, les échecs retournés précèdent la publication de la nouvelle feuille. Si seule la première pose a réussi, son reçu est le seul utilisable pour le repli. Si une vérification métier ou la création du moteur échoue après deux poses, le repli vise la seconde puis la première, sans rouvrir l’admission.
- Le retrait confronte le plan et les reçus de pose, puis `unmap_lab_io` vérifie la feuille effective. `remove` retire, invalide et retourne l’adresse physique. La comparaison finale peut échouer après suppression. Une page en cours de retrait reste donc due jusqu’au retour positif. Au premier doute, l’exclusion reste acquise et la tentative s’arrête. `finish` interdit une seconde tentative depuis `Drop`. La quarantaine conserve les alias du domaine et le registre. Le retrait des alias ne libère pas la réservation PCI.
- Un arrêt du noyau en cas d’invalidation TLB sans acquittement ne produit pas de retour exploitable. L’interruption exercée sur hôte utilise des feuilles fictives et un déroulement de pile contrôlé. Aucune panne n’a été injectée en invité.

La preuve de l’ordre en invité repose sur les points de trace après chaque opération, le produit chargé et les sorties des gestionnaires. La comparaison de la clé et des adresses virtuelles s’exécute dans le noyau. Aucun secret ni adresse virtuelle ne sort dans les nouvelles lignes. Le lecteur ne voit pas directement les tables ni le TLB.

## Réception du produit `5b8d2912`

Quatre démarrages Q35 x86_64 séquentiels, 2 vCPU, 256 Mio, sans NIC. Un seul ELF et quatre acteurs identiques à ceux de `78688864`. Les trois essais avec périphérique utilisent BAR0 à `0xc000000000`. Les seuls offsets de pages projetés sont 0 et 0x1000. Chaque passage pose les deux pages dans cet ordre. Quand elles sont retirées, l’ordre est inversé.

| Scénario | PID pilote / bloc / client et époque | Poses / retraits / conservations de pages | READ / fins QEMU / lectures client | Issue du domaine |
|---|---|---|---|---|
| Lecture | 3/4/5 à 1 puis 6/7/8 à 2 | 4 / 4 / 0 | 6 / 6 / 6 | Deux baux retirés, huit cadres de service |
| Révocation après dépôt | 3/4/5 à 1 | 4 / 2 / 2 | 1 / 1 / 0 | Quarantaine, huit cadres de service et cinq retenus |
| Sortie client | 3/4/5 à 1 | 4 / 4 / 0 | 0 / 0 / 0 | Retrait confirmé, huit cadres de service |
| Sans contrôleur | Aucun | 0 / 0 / 0 | 0 / 0 / 0 | Aucune admission |

Les six contrôles de plan précèdent les six premières poses de phase dans les trois démarrages avec contrôleur. Les confirmations portent sur 12 poses et 10 retraits de pages. Dans le scénario de quarantaine, le noyau conserve les deux alias du domaine sans tentative de retrait. La fin observée par QEMU ne crédite aucune lecture client. Les sept READ représentent 10 752 octets lus par le modèle, dont 10 240 vérifiés par le client. Les 30 commandes administratives et les sept READ correspondent à la référence. Zéro WRITE, FLUSH ou commande ajoutée.

Les 16 demandes de réservation concurrentes sont refusées, dont quatre après clôture du bail. Le superviseur constate quatre baux et douze refus `TitresAbsents` avant tout examen favorable de la référence Ethernet. Il manque séparément les titres de plateforme, l’affectation corroborée, la provenance de période et la route vérifiée. Aucune préparation réseau.

Les défaillances de pose et de retrait, les substitutions et le refus de réemploi sont exercés sur Darwin ARM64 et Rosetta. Le témoin historique de transition démarre désormais du registre ayant autorisé les alias, avant la liaison. Sa substitution par un registre neuf est testée séparément comme refus. Les [tests Rust](../../../tests/vtd_natif/alias_nvme.rs) exécutent les boucles communes avec des callbacks inertes. Le [lecteur](../../../tests/vtd_natif/alias_nvme.py) contrôle la chronologie, les pages et les comptes. Les 33 mutations d’alias par ISA portent sur des copies.

## Point commun avec le voisinage I219 et NVMe

Le point commun actuel est `physical_dma.rs::superviseur_nvme::Dossier::exiger`. Le consommateur invité reprend l’emprunt du vrai domaine. Sur hôte, `Attribution::du_domaine` puis `Attribution::reference` utilisent ce même contrôle dans le relais froid. Une référence complète exigerait aussi la confrontation de la détention au périmètre, à l’unité partagée et à la continuité du voisin. Cette partie du relais est réservée à la projection hôte. Aucun registre conjoint I219 et NVMe n’a été construit en invité.

**Prochain changement logiciel proposé.** Partager le contrôle descriptif des décalages de pages et de leur non-recouvrement entre le gestionnaire de réservations et le contrôle de `Mac::vue` dans `lecture_bornee.rs`. Conserver l’origine des plages, la distinction entre adresse bus et adresse CPU et le contrôle de feuille existant `memory::vue_io_exacte`. La sortie attendue sur hôte est d’accepter la vue discontinue TGP aux décalages 0 et 0x5000 avec un voisin disjoint, puis de refuser avant effet une intersection même limitée au suffixe NVMe non mappé, une substitution de fonction ou une page Ethernet en trop. Le registre de Q35 est spécialisé pour un NVMe émulé. Sa clé ne peut pas servir de référence I219.

Une autorité de plateforme reste nécessaire avant la première exposition, avec continuité jusqu’au retour, justification des usages persistants et de chaque délégation d’enfant et de pages. Pour le Dynabook, la continuité NVMe sur l’unité partagée et la route restent à établir. Pour le MSI, les alias, le voisin AHCI, les contraintes INTx et la non-interférence GM107 restent distincts. Aucun transfert PI/GCD, titre de plateforme, drainage physique ou réussite d’admission n’est déduit de ces essais.
