# v0.25.0 · Deux fins dans une capture OEM

[English](README.en.md) · [Recette FR/EN](reproduire.md) · [Bilans par démarrage](resultats.json)

**Réception Q35 en laboratoire, 12 décembre 2026.** Les 21 démarrages du profil privé ont donné 14 rendus uniques et 7 conservations. Sur chaque famille, les quatre ordres testés produisent exactement les mêmes trames et le même bilan NovaNet que le témoin à captures séparées. La première récolte laisse l’autre sens dû. L’avis regroupé économise un envoi sur le dialogue court et deux sur le parcours long.

Le même ELF sert aux deux familles et à tous les stimuli mixtes. Chaque démarrage a son propre bail. Sur chaque bail, le pilote et le service partagent le processus Ring 3 n° 1, le client est le processus n° 4, le tiers n° 3. Port logique 71, incarnation et époque 1. Les processus, les pages, les appels PORTAL et RECEIVE et les deux anneaux du lot s’exécutent dans l’invité. Le pair, la carte, le lien, la garde et les acquittements sont représentés. Un seul cœur virtuel. Aucune mesure de débit utile.

## De la fin à la restitution

1. Le pair a reçu les octets TX avant de proposer une réponse. Le calendrier du contrôleur peut différer le DD TGP ou le mouvement du consommateur ALX jusqu’à la fin RX. Aucun DD effacé. L’offre permet de déposer le prêt RX, sans effet sur les soldes.
2. Dans NovaKernel, `Flux::mesurer` et `verifier_causes` rapprochent chaque bit du seul dépôt dû dans son sens. Les rangs viennent du journal protégé. Le Port vérifie le titre, le BAR, la route, le masque et la fermeture. Il épingle le brut avant les contrôles suivants.
3. **TGP** lit ICR une seule fois à 0xc0. Les deux bits donnent 0x81. Le résidu vient du modèle. **ALX** lit ISR à 0x1600, vérifie la stabilité de 0x18000 avant de déposer ce même mot W1C puis contrôle le résidu. Une arrivée visible entre les deux lectures ne rejoint jamais la première capture. Une réaffirmation identique invisible demeure indiscernable.
4. Le noyau vérifie à nouveau les deux cases, attribue un traitement IRQ et garde une preuve par sens. TX repose sur DD TGP ou la tête TPD ALX. RX utilise DD/EOP TGP ou RFD de 8 octets et RRD de 16 octets ALX. Pour 316 octets livrés, le modèle indique respectivement 316 et 320 avec les quatre octets de FCS ALX.
5. Le courtier réutilise le même emplacement IPC. Il contrôle le titre et la racine avant l’envoi. Un seul RECEIVE rapporte les deux bits. Le doublon est refusé alors que la livraison est encore occupée. La seconde preuve reste disponible après la première copie. De nouveaux dépôts attendent la libération de l’emplacement. Aucune attente IPC sous UNITES.
6. Chaque récolte et chaque solde exige sa propre relecture. Le pilote vérifie le retour et les octets avant le solde de son sens. L’attente liée à l’avis disparaît après la dernière copie. Le retrait rapproche les deux progressions, la fermeture, les deux purges et les invalidations jusqu’à la décision sérialisée. La vérification finale du banc reste extérieure à cette décision.

## Résultats par famille

Chaque ligne vaut pour TGP et ALX sauf mention contraire. La première lettre indique la première fin et la seconde la première récolte. Les comptes ont la forme dépôts, récoltes, soldes.

| Cas | Observation | Décision par famille |
|---|---|---|
| `tt`, `rt` | TX 1 puis RX 2 récoltés. Après TX, (1,1,1) et (2,1,1) | 26 TX et 21 RX soldés, 46 avis, rendu |
| `tr`, `rr` | RX 2 puis TX 1 récoltés. Après RX, (1,0,0) et (2,2,2) | Même résultat |
| `separe` | Deux captures pour les mêmes trames, 47 avis | Rendu |
| `tour` | TX 256 / RX 257 aux indices 255 / 0, puis TX 257 / RX 258 aux indices 0 / 1. Fins RX avant TX, récoltes TX avant RX. Ancien rang refusé | 257 TX et 258 RX soldés, 513 avis, un réveil, rendu |
| `rx` | Livraison de 1 514 octets sans aucun dépôt TX | Rendu |
| `due` | Perte de lien sur attente réelle. TX (0,0,0), RX (1,0,0) | Attente purgée, conservation |
| `ferme` | Titre fermé après solde TX et avant seconde récolte. TX (1,1,1), RX (2,1,1) | Un avis en cours purgé, conservation |
| `sans` | Bit RX sans nouvelle fin RX. TX (1,0,0), RX (1,1,1) | Aucun crédit TX, conservation |
| `intercale` ALX | 0x8000 puis 0x18000 avant acquittement. Même dette que `sans` | Aucun W1C pour ce mot, conservation |

Les dialogues courts livrent 2 698 octets TX et 3 844 RX. Les tours livrent 23 228 et 25 238 octets. Les résultats du service et du client concordent dans chaque sens. Dans `ferme`, le journal a déjà soldé TX, tandis que le client reçoit une annulation pour ce transfert et conserve seulement la première trame RX. Les compteurs de fragments annulés ne mesurent pas les fragments réellement échangés. Chaque conservation maintient 258 pages TGP ou 259 ALX, cinq tables, le contexte, la route et l’index. Réadmission refusée, voisin intact. Les rendus libèrent ces ressources à la séquence 5, après les confirmations requises.

## Admission et remise sur PC

| Cible | Raccord local restant | Première preuve externe manquante | Essai décisif sous autorisation ultérieure |
|---|---|---|---|
| Dynabook TGP/I219, NVMe | Relier la remise ciblée du gestionnaire PI/GCD et le gel de l’enfant au domaine fermé puis au même titulaire. Confronter les bornes du transfert aux preuves disponibles et refuser toute lacune. | Garde DMA/IRQ dès la première exposition, y compris le NVMe sur l’unité partagée. Origine du démarrage authentifiée, fin des usages Boot, exclusion ME/SMM et exclusivité BAR. | Prise puis restitution sans émission, SWFLAG suivi jusqu’au retour. Contrôler repos MAC/PHY, routes, neutralisation, invalidations et lectures NVMe pendant le bail et après retrait. |
| MSI GE62 ALX/E2400, AHCI | Appliquer le même contrôle d’identité et de transfert aux alias et aux routes DMI/PEG. Conserver le veto GM107 et rattacher l’observation du voisin au bail SATA distinct. | Même garde initiale et preuve de séparation bidirectionnelle DMI/PEG, décodages et absence d’interférence GM107. Une photo des fenêtres ne suffit pas. | Une fois les préconditions établies, prise fermée avec INTx masqué, contrôle indépendant de l’image chargée, retrait ciblé, continuité AHCI et voisin graphique intact. |

**Prochaine étape locale.** Suivre sur les pièces existantes le raccord entre `Observation::relever_mac`, `delegation::Gel`, le gestionnaire de ressources et le registre du domaine. Identifier la première rupture de provenance et tester les refus de mélange de démarrage, d’enfant, de ressource ou de durée avant tout effet. Le passage avec un gel déjà détenu est [déjà testé](../v025-prise-fermee/README.md). Il manque un producteur authentifié de la garde initiale et de la liaison 16/32 octets. L’examen logiciel ne demande aucune manipulation de Thierry. La qualification physique exige ces pièces et une autorisation distincte.

L’attribution de fins réelles, la synchronisation IRQ, le drainage et la préservation des voisins matériels restent ouverts. Le [MSI historique 3/4](../v025-tardif/README.md) et les limites des opérations tardives conservent leurs verdicts. Voir [garanties d’admission](../v025-garanties-admission/README.md), [quatre blocs](../v025-quatre-blocs/README.md), [observateur OEM](../v025-observateur-oem/README.md) et [voisin autonome](../v025-voisin-autonome/README.md). A8 fermé, v0.25.0 ouverte, mandat physique 3 non engagé.
