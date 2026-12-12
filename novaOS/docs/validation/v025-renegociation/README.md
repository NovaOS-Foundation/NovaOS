# v0.25.0 · Renégociation sur le même bail et consultation du lien

**12 décembre 2026 · Réception acquise pour NET4 RAM sur Q35 et ArmVirt/GICv2.** Sur chacun des deux ports logiques, le même client a lu 100 000, 2 500, 100 000 puis 100 000 Mbit/s et échangé des trames à chaque palier. La quatrième annonce conserve la vitesse. Chaque port garde son titulaire, son lot, son journal et son unique armement. Le contrôle porte sur un lien représenté.

[English](README.en.md) · [Recette, révisions et reproductions](reproduire.md) · [Résultats et empreintes](resultats.json) · [Lecteur consolidé](verifier.py)

## Ce qui a changé

Le [lot précédent](../v025-vitesses/README.md) changeait de bail et validait les formats hôtes. Il manquait la renégociation en place et une lecture courante par un client invité. La valeur mémorisée à l'ouverture du service conditionnel 82574L ne saurait répondre aux changements suivants. Elle garde sa portée historique.

1. `ethernet-renegociation-ram` spécialise le profil NET4 multidébit. Les ports 1 et 2 reprennent les géométries d'anneaux TGP et ALX. Les sept vitesses appartiennent aux deux ports logiques. Aucune capacité nouvelle d'un I219, E2400 ou 82574L n'est déclarée. Les essais négatifs de composition excluent admission A8, photo des décodeurs, VT-d natif Q35 et OEM.
2. Dans NovaDrivers, `Port::renegocier_ram` ferme les nouveaux dépôts et vérifie l'offre avec les capacités locales et du support constantes à 127. Seule l'annonce du partenaire varie. Le courtier `thread_probe.rs::changer` revalide le titre SEND, le titulaire, la clé, les pages et le lot sous la garde de Core. Une demande sur TX ou RX dû échoue avant suspension. L'opération en vol doit se terminer par la voie ordinaire. Le courtier exige une banque libre, le rapprochement du journal et des files et l'absence de cause, bit ou attente IPC en cours.
3. Les commandes privées PORTAL 6 à 9 occupent une enveloppe de 128 octets dans ce profil. L'ancien dialogue initial conserve ses octets réservés à zéro. La génération suivante est contrôlée sur 64 bits little-endian en `[32,40[`. Le courtier suspend, vérifie la proposition, programme le mode RAM, relit puis confirme. Après copie il revalide la liaison, les soldes et la relecture avant de rouvrir les dépôts. Un échec de transition ne réactive pas l'ancien mode. Il n'y a aucune attente IPC sous cette garde.
4. Le pilote (rôle 32) héberge le service privé NovaNet de `backend.rs` sur le véritable `ethernet_v1::protocol::Endpoint`. La station cliente (31) et le pair (33) sont deux autres processus. Le service traite NEGOTIATE et OPEN, envoie SET_LINK en interne depuis le mode confirmé et interroge LINK. Une tentative SET_LINK cliente est refusée. Le client relit LINK avant TX et après STATS. Le protocole privé `NET4SVC1` lie le rang, la configuration et le mot Mbit/s avec duplex à la liaison. La vitesse en bit/s de LINK utilise une multiplication vérifiée par 1 000 000. Le client contrôle les deux unités, la progression TX, QUERY, ACK, RX, RELEASE, les compteurs puis CLOSE.
5. Le format NovaSDK `PortStatus` reste sur 16 bits. `backend::statut_etroit` refuse dès 65 536 Mbit/s avant encodage du corps. Le client obtient le seul en-tête REFUSED (12) à 100 Gbit/s et le corps historique à 2,5 Gbit/s. Zéro, la borne 65 535, le premier dépassement et le débordement de conversion en bit/s sont contrôlés sur hôte. Aucun sélecteur ni droit public ajouté. La voie de consultation large de ce parcours reste privée. Le service autonome `ethernet_82574` conserve OUVRIR et son échantillon initial. Le test ne remplace pas son pilote par un contrôleur à 100 Gbit/s.

## Preuves invitées

Q35 x86_64 Ring 3 et ArmVirt/GICv2 AArch64 EL0, un vCPU TCG. Un démarrage par ISA à 384 Mio et un à 4 Gio, mêmes ELF par ISA. Chaque série contient les deux ports successifs. Les PID numériques coïncident entre démarrages indépendants. À 384 Mio, voici les identifiants observés.

| Port · bail | PID client / service-pilote / pair | Clé SEND | Cadre Q35 | Cadre ArmVirt |
|---|---|---|---|---|
| 1 · 10 | 43 / 44 / 45 | 4611686018427388055 | `ffff800013d6c000` | `ffff000057c34000` |
| 2 · 11 | 46 / 47 / 48 | 4611686018427388067 | `ffff800013f0f000` | `ffff000057dc3000` |

L'adresse virtuelle de registre `fffff00100004000` est réemployée entre baux après rendu. L'identité repose sur l'ensemble des pièces et l'ordre des événements. Les rangs 5, 9 et 13 déclenchent un changement d'annonces. La valeur attendue du lecteur ne pilote jamais la sélection.

| Configuration | Annonce | LINK observé en bit/s | Q35 TX/RX du service | ArmVirt TX/RX du service | STATS cumulés TX/RX/retours |
|---|---:|---:|---:|---:|---:|
| 1 | 127 | 100 000 000 000 | 4/4 | 4/4 | 4/4/4 |
| 2 | 15 | 2 500 000 000 | 4/2 | 4/2 | 8/6/6 |
| 3 | 95 | 100 000 000 000 | 4/3 | 4/3 | 12/9/9 |
| 4 | 127 | 100 000 000 000 | 4/4 | 4/4 | 16/13/13 |

Chiffres par port. Les 16 premiers TX et les 13 RX correspondants traversent le service. Sa fermeture laisse le même port NET4 actif pour 10 TX et 7 RX de dialogue puis 384 paires UDP. Le lecteur rapproche les octets entre les trois acteurs pour les 26 TX et 20 RX du dialogue, puis les compteurs, octets et empreintes des répétitions. Chaque bail atteint 410 TX et 404 RX soldés, soit 71 434 et 71 066 octets. L'absence de réponse sur certaines trames est prévue par le dialogue.

| Mbit/s | Baux concernés | Q35 TX/RX soldés | ArmVirt TX/RX soldés |
|---:|---|---:|---:|
| 10 | 16 | 410/404 | 410/404 |
| 100 | 12, 17 | 820/808 | 820/808 |
| 1 000 | 13 | 410/404 | 410/404 |
| 2 500 | 10, 11, 18 | 418/408 | 418/408 |
| 5 000 | 19 | 410/404 | 410/404 |
| 10 000 | 14 | 410/404 | 410/404 |
| 100 000 | 10, 11, 15 | 1 222/1 208 | 1 222/1 208 |

Par démarrage du nouveau profil, le courtier accepte la sélection, la configuration, le mode actif et la circulation dans les deux sens aux sept vitesses. La consultation du client de service couvre les deux vitesses du premier tableau. Les autres vitesses couvrent le transport NET4 et les essais de formats hôtes. Les transferts de la dernière configuration sont comptés à leur vitesse effective. Les dettes conservées ne figurent pas dans les soldes.

À 384 Mio sur les dix baux, les répétitions UDP de 16 puis 256 octets donnent par sens 292 571–341 333 puis 2 520 615–2 808 686 bit/s sur Q35 et 236 308–409 600 puis 2 457 600–3 389 793 sur ArmVirt. Estimation en ticks invités, trois tours de 64 allers-retours par taille, hors session de service. Ces débits utiles du banc ne mesurent ni un PHY ni une capacité de ligne.

## Refus, retrait et limites

- Ancien acquittement, duplex contradictoire puis seconde confirmation refusés. À la suspension et à la reprise, le superviseur tente de réannoncer la cause TX déjà soldée via `Livraison::verifier`. Résultats REVOKED puis REFUSED. Aucun crédit sur avis. La chronologie est imposée. Aucune IRQ physique n'est injectée. Une nouvelle assertion indistinguable d'une cause identique pendant un futur encours reste hors preuve.
- Sans mode commun, refus invité avant premier armement. La perte d'accord en cours de transition, l'échec de confirmation et l'épuisement du compteur sont couverts sur hôte. Le chemin de coupure du modèle et la perte du pilote ne permettent pas une reprise sur le titre ancien. Les baux 12 et 13 (perte de lien imposée par le pair, opération 35, puis mort du pilote) et 16 et 17 (révocation) conservent chacun une dette par sens. Les admissions 14, 15, 18 et 19 utilisent des ressources distinctes. Six rendus uniques et quatre conservations. Aucun recyclage d'un lot retenu. La reprise du trafic après cette coupure recourt à un autre lot. La restitution puis la réattribution du même lot après coupure restent hors de ce résultat.
- Pour chaque série de renégociation, 8 140 récoltes, 10 réveils, 12 doublons et 37 purges sur le parcours NET4. À 384 Mio, par ISA, 626 altérations chronologiques et 47 de la série spécifique refusées, plus 793 NET4, 30 isolation, 54 pages et 20 notifications. Les altérations sont hors ligne. Les tests invités démontrent des opérations ordonnées sur un vCPU.
- Les fenêtres historiques de décès entre consommation TX et DD, d'ancienne opération DMA/IRQ après scellement et la réserve MSI 3/4 restent ouvertes. Le modèle ne produit aucune preuve d'authenticité, de négociation ou de drainage PC. La qualification des futurs contrôleurs multidébits et la voie large des clients publics restent distinctes. A8 fermé, v0.25.0 ouverte, mandat physique 3 non engagé.

[Non-régressions, incidents, intégration et conservation](reproduire.md#reception)
