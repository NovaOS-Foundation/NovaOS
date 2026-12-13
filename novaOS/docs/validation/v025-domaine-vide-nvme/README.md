# Domaine Ethernet fermé et titulaire NVMe dans le même invité

13 décembre 2026 · [English](README.en.md) · [Recette et empreintes](reproduire.md)

**Dynabook I219-V13 — prise physique non testée. Conditions logicielles d’admission non satisfaites. Faisabilité matérielle indéterminée.**

**MSI E2400 — prise physique non testée. Conditions logicielles d’admission non satisfaites. Faisabilité matérielle indéterminée.**

## Ce que contrôle le nouveau profil

Le profil privé `nvme-domaine-lab` ajoute au [contrôle des titulaires](../v025-coexistence-nvme/README.md) un domaine Ethernet constitué en RAM, sans carte réseau. Le pilote NVMe, le service bloc, le gestionnaire, le client et le Child de contrôle s’exécutent dans l’invité. Le seul propriétaire du domaine de stockage est celui créé par le trajet NVMe. L’enfant Ethernet représente le rôle d’un titulaire à froid. Il n’exécute aucun pilote de carte.

| Élément | Source et durée | Limite |
|---|---|---|
| Titulaires | `titre_froid` lit dans Core les deux processus, canaux et titres SEND. `controler_froid` les revérifie à la décision et au retour. | Une perte invalide la période, même si le contrôle précédent a réussi. |
| Stockage | Emprunts du même `Domain` et de la réservation NVMe. SID 48, DID 1, remappeur Q35 `0xfed90000`. BAR PCI de 16 Kio et deux pages CPU sur 8 Kio. | Les pages restantes sont exclues par le registre local. Aucune délégation de plateforme. |
| Ethernet | `DomaineRam::constituer` crée un `Domaine` sous garde privée après la réponse Ring 3, avec la génération de SEND, le démarrage du BSP et sa propre période monotone. SID 8, DID 69 et identifiant symbolique non aligné `0x52414d5f00000001`. | Les valeurs TGP sont celles du modèle. Aucune inscription dans UNITES ni modification du remappeur NVMe. Les DID sont locaux à deux espaces distincts. |
| Décision | `verifier_etat_oem_vide` applique les conditions de `verifier_domaine_oem_vide`. L’identité OEM est relue séparément. Le code historique garde toutes ses conditions sur son voisin représenté. | Le registre natif vide est contrôlé à part. Il ne justifie jamais l’existence du domaine RAM. |

Dans NovaKernel, `sched/process/nvme.rs::coexistence` retire temporairement la période de sa cellule pour l’examiner sans partage mutable. La lecture d’UNITES se termine avant la décision sous Core. Seuls les emprunts immuables sont consultés dans le rappel sous Core. Le retour contrôle à nouveau le domaine et le voisin. Une erreur empêche la remise en circulation d’une période utilisable. Le retrait clôt la désignation RAM. L’ancienne identité opaque ne sert qu’à éprouver son rejet au bail suivant.

La distinction reste observable dans les traces. `COEX ... vide=true` garde son sens historique de registre natif vide. Les lignes `DOMAINE RAM` établissent séparément la présence, l’état et la fin du domaine privé. Le prédicat vérifie l’absence d’emprunt, de moteur, de contexte publié, de page, de table, de feuille, de traduction, de route, d’IRQ et de destination réservée. Aucune pose de page Ethernet, lecture MAC, commande au périphérique réseau, publication DMA/IRQ, prise ou restitution Ethernet.

## Mesures du candidat `c332fc49`

Un seul ELF x86_64 et cinq démarrages Q35 sans NIC, deux vCPU et 256 Mio. Les cinq acteurs embarqués sont identiques à ceux mesurés dans `e6fbb86f` et livrés en `0a914929`. Les identifiants sont locaux à chaque démarrage.

| Scénario | Baux NVMe | Contrôles | Décisions favorables | Confirmations au retour | Admin | READ terminés / livrés | Fin du stockage |
|---|---:|---:|---:|---:|---:|---:|---|
| Lecture | 2 | 6 | 5 | 5 | 16 | 6 / 6 | Deux retraits |
| Retrait du pilote | 1 | 3 | 2 | 2 | 6 | 1 / 0 | Cinq cadres en quarantaine |
| Sortie du client | 1 | 3 | 3 | 3 | 8 | 0 / 0 | Retrait |
| Contrôleur absent | 0 | 0 | 0 | 0 | 0 | 0 / 0 | Aucun domaine constitué |
| Pertes de SEND | 2 | 6 | 3 | 2 | 16 | 6 / 6 | Deux retraits |
| **Total** | **6** | **18** | **13** | **12** | **46** | **13 / 12** | **Cinq retraits, une quarantaine** |

Chaque bail comporte une préparation, une vérification en activité et une vérification avant fermeture. À chacune de ces trois bornes, le domaine est contrôlé avant la décision et au retour. Sur 36 constats, 28 trouvent le domaine utilisable pour la seule vérification de coexistence. Les huit autres enregistrent son indisponibilité. Les 18 interrogations du dossier Ethernet s’arrêtent à `TitresAbsents`.

| Période RAM | Pilote NVMe / époque | Bloc / client | Child Ethernet / génération SEND | Rejet du jeton précédent |
|---|---|---|---|---|
| 1 | 3 / 1 | 4 / 5 | 6 / 22 | Sans objet |
| 2, lecture et pertes | 7 / 2 | 8 / 9 | 10 / 44 | Deux rejets observés, un par démarrage |

En lecture, le pilote du premier bail est sorti avant la dernière décision. Dans la référence, cette sortie anticipée concernait le deuxième bail. Dans le scénario de pertes, la révocation de SEND du Child vivant précède la décision au premier bail et intervient entre décision et retour au second. Aux deux dernières bornes, le pilote NVMe avait aussi perdu SEND, tandis que le pilote de la série précédente le détenait encore. Ces différences d’ordonnancement n’ont changé ni les commandes ni leur résultat. La quarantaine conserve treize cadres au total contre huit au nominal. Aucune reprise après cette quarantaine.

Les LBA 0, 2047 et 1024 livrent respectivement 512, 512 et 4 096 octets par bail de lecture réussi. Le contrôleur a lu 20 992 octets. Le client en a vérifié 20 480. Les 512 octets terminés en quarantaine ne donnent aucun crédit. Zéro WRITE, FLUSH ou commande supplémentaire.

## Défaut de relecture corrigé

La substitution globale introduite en `3a66b2c6` et reprise en `6c5c9a4d` visait le premier `disponible=false`. Sur la nouvelle série de retrait, la ligne 56 concerne le retour du domaine RAM et la ligne 60 la fin de l’emprunt NVMe. Le lecteur de stockage a accepté la première altération, qui ne touchait aucun de ses champs. L’échec est conservé dans `mutation-initiale`. Le [lecteur de réception](relire.py) cible désormais l’événement avec son producteur. Sur une copie réempreintée, altérer la seule ligne RAM doit préserver la lecture NVMe et provoquer le refus RAM. L’autre copie doit échouer à la fin de l’emprunt. Les lecteurs historiques, le noyau et les données de campagne restent inchangés.

Les 35 altérations appliquées à deux bornes sont des tests sur hôte. Les 62 mutations du [lecteur indépendant](../../../tests/vtd_natif/domaine_nvme.py) portent sur des copies des traces invitées. Les pertes de SEND et les rejets des anciennes identités ont été réellement exercés dans Q35.

## Décision pour l’I219

Ces essais épuisent la question de coexistence sous cette garde privée. Un autre démarrage sans NIC ne pourra établir ni l’existence d’un remappeur partagé par les deux fonctions réelles ni la délégation de leurs ressources.

Le premier producteur manquant est celui de la détention du stockage, à la frontière du gestionnaire PCI et du superviseur NVMe. Dans NovaKernel, `hardware/physical_dma.rs::superviseur_nvme::Constat::dossier` reçoit le bail et la géométrie mais laisse `titres`, `preuve_bar` et `origine` absents. `Dossier::exiger` s’arrête d’abord à `TitresAbsents`. Le moteur de scrutation Q35 ne fournit aucune route exploitable. Le contrôle `couverture_bar` et le type `TitreBar` de `boot/diagnostic-5u/remise_plateforme.rs` sont des outils hôtes.

L’intégration utile serait un emprunt révocable, fourni par le gestionnaire qui détient réellement l’affectation du stockage et le titre exclusif de toutes les pages. Le superviseur doit confronter séparément fonction, étendue complète, propriétaire, génération, DID et époque du même démarrage. Il doit invalider l’emprunt dès une perte ou une modification, y compris au retour. Le critère de sortie est la couverture vérifiable depuis cette source indépendante, avec rejet d’une dernière page étrangère malgré deux vues CPU correctes. La décision sur la preuve d’affectation, l’origine et la route doit ensuite rester indépendante. Copier les occupations de `pci_inventory/lab_resources.rs::Registre` ne satisferait pas ce critère.

Seul le gestionnaire de plateforme ou son moniteur authentifié peut établir la garde dès avant la première exposition, sa continuité, l’exclusivité PI/GCD de l’enfant, la maîtrise des agents persistants dont ME/SMM et la continuité NVMe sur l’unité partagée. Aucune source de ce type n’a été établie sur les PC. Pour le MSI restent notamment les alias, les trajets DMI/PEG, INTx, la non-interférence GM107 et la continuité AHCI. Le témoin passif `e61efb0e` garde sa portée initiale.
