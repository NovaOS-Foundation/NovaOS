# Deux titulaires pendant les lectures NVMe · v0.25.0

13 décembre 2026 · [English](README.en.md) · [Recette et empreintes](reproduire.md) · [Lecteur](relire.py)

**Q35 a exécuté un Child de contrôle Ethernet en Ring 3 pendant le bail du pilote NVMe.** Les deux titulaires avaient chacun leur propre racine SEND. L’instant où le noyau revalide les deux racines établit leur coexistence. Il reste impossible d’en déduire une garde entre deux contrôles. Les 18 observations de stockage ont toutes rencontré `TitresAbsents` avant tout transfert.

- Dynabook I219-V13 — prise physique non testée. Conditions logicielles d’admission non satisfaites. Faisabilité matérielle indéterminée.
- MSI E2400 — prise physique non testée. Conditions logicielles d’admission non satisfaites. Faisabilité matérielle indéterminée.

Les observations passives sur `e61efb0e` gardent leur portée initiale.

## Ce que le noyau a vérifié

Le profil privé `nvme-titulaire-lab` prolonge le profil de lecture `nvme-vues-lab`. Il exclut les profils OEM, les entrées physiques et les autres compositions. Le candidat NovaOS `e6fbb86f` emploie NovaKernel `c2f783ab`. Les cinq démarrages ont chargé le même ELF sur Q35 x86_64, deux vCPU, 256 Mio, sans NIC et avec un disque synthétique en lecture seule quand le contrôleur est présent.

1. `sched/process/nvme.rs::session` crée le [Child de contrôle](../../../user/nvme_titulaire.rs) après le groupe de stockage. Le noyau lui donne une racine SEND seule, désignée par le canal d’amorçage. Le processus vérifie son niveau de privilège, constate le refus de RECEIVE et envoie son PID et son niveau. Le noyau contrôle l’origine, la taille et la valeur du message. La génération vient du nœud de la table IPC. Aucune clé de canal ne sort dans les traces.
2. Dans `exercise`, les contrôles du [plan I219](../v025-voisin-invite/README.md) et du domaine NVMe précèdent le rapprochement. Le BAR de stockage couvre 16 Kio. Les deux feuilles CPU couvrent 8 Kio. La proposition TGP décrit les seuls décalages `0` et `0x5000`. La vérification des tables du nouveau processus ne trouve aucun alias des cadres privés du stockage. Aucune page Ethernet n’est installée.
3. `Controle::verifier` conserve les emprunts du même domaine et de son registre. Il vérifie le couple PID et époque. `titre_froid` contrôle les deux processus, canaux, nœuds et extrémités sous la même garde de Core. `controler_froid` libère Core avant le contrôle du registre natif. La garde d’UNITES est terminée quand la décision reprend Core. Seuls les emprunts immuables sont consultés par le rappel sous Core. Le retour vérifie de nouveau les deux titres. La communication avec le Child et les attentes se déroulent en dehors de ces sections.
4. Le marqueur `vide=true` signifie que `natif::registre_reseau_vide` a constaté zéro unité native inscrite. La validation IPC exige aussi l’absence de dépôt OEM. Aucun domaine Ethernet avec un jeton n’existe dans cette sélection. La preuve historique `verifier_domaine_oem_vide` sur un domaine constitué reste distincte. `domaine=true` désigne exclusivement le domaine NVMe. Le dossier indépendant est évalué par `superviseur_nvme::observer` et `Dossier::exiger` inchangé.
5. Le retrait de SEND supprime la désignation d’amorçage. La sortie du processus peut suivre immédiatement. L’acteur borne son attente à un million de cessions, seuil de défaillance du test. Le superviseur borne le contact et la collecte à quatre secondes chacun. Un dépassement fait échouer le test. Aucune de ces limites ne fixe la capacité d’une interface. À la fin du bail, les deux emprunts deviennent indisponibles. L’essai du second bail écarte l’ancienne génération de SEND et l’ancien couple de stockage.

## Résultats invités

Les identités sont locales au démarrage. La lecture nominale et la variante ont créé les groupes pilote/bloc/client 3/4/5 et 7/8/9, les Child 6 et 10 et les générations SEND 22 et 44. L’époque NVMe passe de 1 à 2. Le deuxième groupe utilisait 6/7/8 dans la série de référence. Les quatre images de stockage sont identiques. Les colonnes de décisions indiquent les confirmations au retour à chacune des trois bornes.

| Scénario | Baux | Préparation | Actif | Avant fin | Admin | READ effectués / livrés | Sort du stockage |
|---|---:|---:|---:|---:|---:|---:|---|
| Lecture | 2 | 2 | 2 | 1 | 16 | 6 / 6 | Deux retraits confirmés |
| Retrait du pilote | 1 | 1 | 1 | 0 | 6 | 1 / 0 | Cinq cadres en quarantaine |
| Sortie client | 1 | 1 | 1 | 1 | 8 | 0 / 0 | Retrait confirmé |
| Contrôleur absent | 0 | — | — | — | 0 | 0 / 0 | Arrêt avant création |
| Pertes de SEND Ethernet | 2 | 2 | 0 | 0 | 16 | 6 / 6 | Deux retraits confirmés |

Sur les 18 contrôles, 13 décisions ont été favorables et 12 ont survécu au retour. Pour la variante, le premier retrait de SEND sur processus vivant précède la décision. Le deuxième intervient après la décision et avant sa confirmation. Au deuxième bail ordinaire, le pilote avait déjà quitté avant la dernière borne. Dans le scénario de retrait NVMe, le titre avait été révoqué. Ces deux refus sont observés sur cette série. L’ordre de sortie du pilote peut varier.

Les quatre scénarios historiques reproduisent 30 commandes administratives et 7 READ. Le contrôleur a lu 10 752 octets, le client en a vérifié 10 240. Les 512 octets terminés en quarantaine ne sont pas crédités. La variante reproduit les 16 commandes administratives et les 6 READ de la lecture, soit 10 240 octets vérifiés en plus. Les LBA 0, 2047 et 1024 ont fourni 512, 512 et 4 096 octets par bail nominal. Zéro WRITE ou FLUSH. Les retraits confirmés laissent huit cadres de service dans le bilan invité. La quarantaine en laisse treize, dont les cinq conservés. Le [lecteur indépendant](../../../tests/vtd_natif/coexistence_nvme.py) vérifie les séquences et les octets. Les mutations s’exécutent sur copies hors ligne.

## Première preuve restante pour l’I219

Le prochain raccord utile se situe dans `physical_dma/natif.rs`. Séparer dans `relever_froid` le contrôle du domaine réseau par `verifier_domaine_oem_vide` de la description figée de son voisin de test. Conserver la voie historique. Pour le banc uniquement, confronter un domaine réseau constitué et fermé, sans ressource publiée, à l’emprunt du vrai pilote NVMe. Le constructeur actuel de [domaine_froid](../../../tests/vtd_natif/invite_oem.rs) installe déjà son voisin. Ne pas ajouter un deuxième stockage ni assimiler les deux unités. Une telle composition demande une décision distincte.

Critère de sortie proposé — établir le lien du jeton au Child courant sous UNITES, en présence d’un seul propriétaire du stockage. Refuser avant effet une unité discordante, un jeton périmé, une feuille ou une route résiduelle et une perte du voisin au retour. Si les unités ne peuvent être rapprochées, conserver le refus. Cette évolution donnerait une preuve sur l’état logiciel du domaine. L’I219 et la topologie du Dynabook restent absents de Q35.

Pour le Dynabook, il manque toujours la garde authentifiée antérieure à l’exposition et maintenue jusqu’au retour, la délégation exclusive de l’enfant et des pages BAR par le gestionnaire, la maîtrise des agents persistants dont ME/SMM et la continuité NVMe avec sa route sur l’unité partagée. Le registre local et la scrutation ne fournissent ni ces titres ni une route. Sur MSI restent notamment les alias, l’isolement DMI/PEG, INTx, GM107 et la continuité AHCI. Aucune préparation, publication DMA/IRQ, prise, émission ou restitution Ethernet n’a été engagée.
