# v0.25.0 · Observer la progression et le retrait OEM

12 décembre 2026 · [English](README.en.md) · [Recette et révisions](reproduire.md) · [Résultats vérifiables](resultats.json)

**Réception Q35, profil privé `ethernet-oem-observe-ram`.** Sur chacun des modèles TGP et ALX, le même noyau et le même acteur ont servi à dix démarrages. Cinq baux ont rendu leurs ressources une seule fois, cinq les ont conservées. Un client Ring 3 reçoit 1 514 octets sans aucun TX, puis la fermeture aboutit avec le journal TX vierge. L'ancien profil continue d'exiger une progression dans les deux sens.

## Comment la décision est prise

La variante est fixée à la construction avant admission. Le superviseur place la charge dans les mots 14 et 15 du seul client. Le pair produit les arrivées et les réponses. Les annonces, pertes et altérations restent des stimuli du banc. Le lecteur connaît le programme attendu pour détecter les séries incomplètes. Le code qui valide la fin et le retrait n'a besoin d'aucun volume futur.

1. Un `RecuPrive`, un `Depot`, une détention et un Port pris relient le titulaire à ses pages. Dans chaque démarrage observé, pilote et service sont dans le processus 1, le client est le processus 4 et le tiers le 3. Port logique 71, incarnation et époque 1. Les numéros se répètent entre démarrages indépendants. Les espaces Ring 3, PORTAL, RECEIVE et les deux canaux IPC sont réels dans l'invité. Aucun emprunt de Core ou attente IPC sous UNITES.
2. Dans NovaKernel, `CaseLue::fin` et `Flux::mesurer` de `novaOS/kernel/src/hardware/physical_dma/natif.rs` examinent le dépôt protégé, les pages et deux échantillons encadrant la lecture. [Regie::carte](../../../tests/vtd_natif/invite_oem.rs) expose la cible, les causes et, sur ALX, le consommateur TX. Aucun rang fini ou longueur calculée par la régie n'entre par cette interface. Le rang absolu vient du journal avec au plus une opération non soldée par sens. Les 256 cases correspondent à la géométrie des anneaux. Une tête modulo 256 ne donne pas le nombre de tours.
3. Dépôt, avis, récolte et solde restent distincts. Dans `obs-rx`, les trois comptes RX passent par `1/0/0` au dépôt et à l'avis, `1/1/0` à la récolte et `1/1/1` au solde. Les octets de la case et de la charge sont relus. Une seconde demande de solde est refusée. Une cause inconnue ou combinée ne donne pas de crédit.
4. [Controle](../../../tests/vtd_natif/fin_activite.rs) suit séparément poses, fins du contrôleur, captures, relectures et soldes au fil des événements du même lot. Il compare ce relevé au journal, aux pointeurs, au masque, aux avis et au suivi IRQ. La régie conserve des copies pour le diagnostic. Dans cette variante, `soldes_attendus` est exclu à la compilation. Les autres profils gardent leur contrat. Les observations du modèle et les décisions sont séparées dans le logiciel mais partagent le même environnement RAM.
5. Le chemin RX seul exige depuis l'origine la même cible, le même canal et la même époque, la trace de non-soumission du contrôleur, l'absence de premier dépôt TX, les cases TX initiales, les curseurs, le journal, les crédits, captures, causes et avis correspondants vierges. La programmation des bases précède le trafic. Tout premier dépôt TX invalide définitivement cette possibilité, même après solde et retour à l'indice zéro. Il faut au moins un RX soldé. Un lot totalement vide ou TX seul reste refusé. Le bilan service/client est un contrôle extérieur de livraison.
6. `terminer` garde ses bornes, dont la révocation, le masque, les arrêts, le repos, le drainage, les deux purges de part et d'autre de l'invalidation IRQ, les synchronisations DMA, la fermeture des sources, les prêts, le scellement et le retour du Port. La `FileRetrait` du registre traite les commandes et les WAIT modélisés. Les contrôles précèdent la décision sérialisée de rendu. Le rappel PORTAL 8 après succès doit obtenir `REVOKED` pour que le pilote termine normalement. Aucun retour de quarantaine.

## Vingt démarrages du candidat corrigé

Chaque ligne a été exécutée séparément sur **les deux familles**, à 384 Mio. Vitesse représentée de 1 000 Mbit/s duplex intégral, sauf `obs-due` à 100 Mbit/s. TX et RX désignent les soldes, avec le prêt restant indiqué séparément.

| Cas | TX / RX | Octets TX / RX du service | Sort du lot pour TGP et ALX |
|---|---:|---:|---|
| `obs-rx` | 0 / 1 | 0 / 1 514 | Rendu après livraison en 16 fragments IPC |
| `obs-court` | 26 / 21 | 2 698 / 3 844 | Rendu, dialogue NovaNet et réponses volontairement absentes |
| `obs-mini` | 31 / 27 | 3 155 / 4 398 | Rendu, longueurs variables |
| `obs-asym` | 257 / 258 | 23 228 / 25 238 | Rendu après un tour |
| `obs-long` | 513 / 514 | 45 948 / 47 958 | Rendu après deux tours |
| `obs-due` | 0 / 0 | 0 / 0 | Perte de lien, RECEIVE bloqué puis annulé, un prêt RX dû |
| `obs-absent` | 0 / 1 | 0 / 1 514 | Conservation, origine TX absente |
| `obs-discordant` | 0 / 1 | 0 / 1 514 | Conservation, position TX incohérente |
| `obs-etranger` | 0 / 1 | 0 / 1 514 | Conservation, incarnation étrangère |
| `obs-curseur` | 26 / 21 | 2 698 / 3 844 | Conservation, position RX incohérente malgré tous les soldes |

Par famille, l'addition de dix journaux distincts donne 853/853/853 en TX et 846/845/845 en RX (dépôts/fins/soldes). Le premier RX précède tout TX. Dans la série longue, les rangs RX 22 à 24 arrivent à TX 26 puis 26 à 28 à TX 27. Aux rangs 255/256/257 puis 511/512/513, chaque sens utilise les indices 254/255/0. Le client et le service concordent sur 707 fragments IPC en TX et 729 en RX. Le pilote reçoit 1 027 avis, avec un réveil observé. Les trames sont rapprochées par rang, descripteur et contenu. Les empreintes FNV des bilans sont des contrôles complémentaires. Aucun débit utile mesuré.

Dans chaque succès, deux purges IRQ et la séquence de file 5 précèdent le bilan à zéro page et zéro table, sans route, contexte ni index occupé. Sur les refus, restent 258 pages TGP ou 259 ALX, cinq tables, index 6, vecteur 86, contexte et route, séquence 2. Réadmission refusée. Voisin préservé dans les vingt cas. Les quatre injections sur dossiers soldés précèdent le retrait. Le cas dû laisse une attente annulée et zéro avis livré. Ces chronologies sont imposées par le banc.

## Sources des observations et frontière physique

| Observation | TGP représenté → Dynabook | ALX représenté → MSI | Preuve restant à produire |
|---|---|---|---|
| Prise et lien | SWFLAG, STATUS et résolution cuivre | INTx masqué, résolution et image chargée distincte | Titre BAR valable, garde continue, identité authentifiée et exclusion des autres agents sur chaque plateforme |
| TX | Descripteur de 16 octets avec DD et contenu relu | TPD de 16 octets et déplacement exact du consommateur RAM | Progression attribuable au bon moteur, ordre des écritures et protection contre une fin ancienne |
| RX | DD/EOP et longueur hors FCS | RFD de 8 octets, RRD de 16, rang et longueur incluant 4 octets FCS | Visibilité DMA et sémantique FCS effectives. Pour 1 514 octets livrés, longueurs brutes 1 514 et 1 518 |
| Interruption | Capture ICR représentée, bits 1 et 0x80 | Causes 0x8000 et 0x10000, W1C contrôlé | Route, masquage et fin des agents. Une réaffirmation identique invisible demeure indiscernable |
| Repos et restitution | État des anneaux et MDIC, voisin NVMe visé | État MAC et MDIO, voisin AHCI visé, veto GM107 | Observateur indépendant continu de la soumission, neutralisation, drainage et invalidations applicables au vrai domaine. Les tests hybrides ont deux baux distincts |

## Incidents et portée

- Premier candidat `f759df85` avec NovaDrivers `fe33e196`. Douze cas complets puis `obs-absent-tgp` interrompu après le refus attendu. Le pilote quittait le rendez-vous des bilans sur `REFUSED`. Le client attendait encore la marque 29. Le rendez-vous réservé au succès remonte à `284fee38`. La première reproduction du défaut dans cette variante est celle du premier candidat. `3ccb5f0c` attend la comparaison après ce veto puis propage la même erreur 12. Les vingt cas ont été rejoués. Les traces incomplètes restent refusées.
- Le lecteur consolidé initial appliquait aussi 1 000 Mbit/s à `obs-due`. Le profil 25 prescrit 100 Mbit/s. `refus-bilan` conserve le contre-exemple. [Les tests](test_verifier.py) contrôlent le mode et l'unité des deux côtés. Le rapport distingue aussi la lecture DD du jalon actif du 82574L après rectification d'un relevé intermédiaire. [Détail des mesures](reproduire.md#82574l).
- Les témoins historiques de RX, NET4 et du 82574L sont séparés dans la recette. La réserve MSI historique 3/4 reste ouverte. Aucune admission PC, aucun accès physique et aucune nouvelle garantie matérielle. A8 fermé, v0.25.0 ouverte, mandat physique 3 non engagé.

**Prochain développement local.** Vérifier au sein du trajet observé le traitement de deux fins de sens différents visibles avant une même capture. Aujourd'hui la cause combinée entraîne un refus prudent. Il faudra conserver les deux relectures, les deux rangs et le caractère indépendant des soldes, sans faire d'un bit réaffirmé une preuve d'origine. Une décision distincte reste nécessaire avant d'étendre ce comportement.
