# v0.25.0 — Retrait après programmation des anneaux, sans armement ni trafic

11 décembre 2026 · [English](README.en.md) · [Recette](reproduire.md) · [Soldes et empreintes](resultats.json)

**Critère atteint sur hôtes avec autorité et contrôleurs représentés.** Le dépôt peut rendre une seule fois les ressources d'un lot programmé dans la branche supervisée choisie avant publication. [La programmation seule](../v025-programmation-oem/README.md) conserve toujours son lot. Le [cycle immédiat](../v025-retrait-non-arme/README.md) reste réservé à un lot vierge. Aucun chemin de reprise d'une conservation terminale.

## Décision de restitution

1. Dans NovaKernel, `natif.rs`, `Cycle::anneaux_et_retrait` choisit la suite de `Cycle::Anneaux`. Le dépôt noyau arbitre la fermeture du titulaire. `Recu::publier` conserve sous UNITES la même réservation et les emprunts exclusifs de la régie et du lot. Aucun rappel IPC, allocation ou retour dans UNITES par le fournisseur. Les voies de test ne délivrent aucun droit natif.
2. `programmer_et_retirer` revalide le plan canonique du port NovaDrivers, la cible, la destination et les mappings. `FinProgrammee` transfère le Port par valeur hors de la régie, qui reste occupée. Le noyau garde le même objet local pendant la prise, les dix dépôts de 32 bits, les relectures et le retrait. Il le range même en cas de refus. Aucun emprunt mutable superposé, second prêt ou rendu par destructeur.
3. `ProgrammeSousGarde` passe à `port_oem::retrait::terminer` la FileRetrait de l'unité, du domaine et du jeton retenus. Retenue continue d'obtenir sa file par la voie historique. Le suivi IRQ ouvert à la prise est révoqué et gelé. Les contrôles portent sur le droit, la garde et les agents, l'absence historique de BME, d'armement, de trafic et de prêt et, séparément, la fin des effets du plan exact. Aucune dette après trafic n'est traitée.
4. TGP exige SWFLAG, 20 relectures et trois ordres d'arrêt. ALX conserve INTx masqué, contrôle 18 relectures puis les neuf mots capturés au chargement, et exécute quatre ordres d'arrêt. Après repos et drainage, le fournisseur doit observer la neutralisation des pointeurs. Dans le banc, l'événement de drainage change leur état indépendamment des mots écrits. Aucun reset, geste PHY ou dépôt supplémentaire pour produire cette observation.
5. Les deux premiers WAIT confirment la publication. Le retrait purge les causes de part et d'autre du retrait de route et de l'invalidation IEC (WAIT 3). Les invalidations de contexte et d'IOTLB encadrent la coupure du contexte (WAIT 4 et 5). Suivent fermeture des sources, scellement IRQ, corroboration, contrôle des prêts et des traductions, retour local du port et dernière validation. Les positions de queue observées sont 48, 80, 112, 160 et 208 octets. Un ordre déposé ne prouve pas son acquittement.
6. Jusqu'à la borne sérialisée `Rendre`, le jeton, les cadres, les tables, l'index 6, le vecteur 0x56 et la destination 1 restent réservés. Seul `rendre_apres_controle` solde le lot. Le DID 1 reste celui du groupe. La disparition d'une route ou d'un contexte ne libère pas les réservations. Un refus même après le retour local conserve le lot sans annulation privée, seconde programmation ou réadmission dépendante.

## Mesures par architecture hôte

Darwin ARM64 natif et x86_64 sous Rosetta, macOS 27.2.1, rustc 1.99.1. Les cas sont inclus dans 40 tests de réservation par ISA. Le banc compile le code de production avec une régie de test, des pages RAM, le dépôt adapté à l'hôte et une unité VT-d représentée. Le pilote fournit le plan par son vrai port. Aucun processus pilote invité, appel PORTAL en VM, IRQ ou drainage physique. Les fautes sont ordonnées aux bornes, sans course concurrente réelle.

| Famille | Cas | Rendu unique | Conservations intégrales | Pages et tables par cas | Bornes |
|---|---:|---:|---:|---:|---:|
| TGP | 86 | 1 | 85 | 258 + 5 | 18 |
| ALX | 91 | 1 | 90 | 259 + 5 | 19 |

Les deux succès à l'époque 2 ont un prêt du port, onze rappels, cinq WAIT confirmés et zéro cadre restant. Le voisin SID 24, DID 3, route 5 et ses données sont contrôlés. Les cinq refus initiaux par famille après publication ne déposent aucun mot d'anneau. Les autres cas comprennent histoire inconnue ou activité soldée, autorité perdue, fermeture, cause et source résiduelles, absence ou divergence de charge ALX, perte de SWFLAG ou du masque INTx, absence de neutralisation, dette TX ou RX, dernière feuille altérée et défaut d'acquittement ou de relecture. Le lecteur vérifie chaque ligne et sept mutations hors ligne par ISA.

Le premier lecteur attendait à tort la borne Rendre pour un veto du fournisseur à cet instant. Le veto précède la décision du dépôt, dont la dernière borne atteinte reste RetourPort. Une fermeture au dernier contrôle atteint Rendre. Les deux cas conservent 263 ou 264 cadres. Une erreur d'indentation du lecteur et une mutation visant aussi une série historique ont été corrigées avant validation. Les traces restent intactes.

## Portée et dépendances

| Fonction | Reste à établir pour les PC |
|---|---|
| Garde et remise | Origine dès la première exposition, lien authentifié des identités 16/32 octets, agents, exclusivité BAR et continuité DMA/IRQ. Voir les [portes par PC](../v025-garanties-admission/README.md). |
| Réservation, publication et retrait | Producteur légitime de l'autorité et observations de l'unité réelle. Ce lot avance le retrait sans trafic pour le plan programmé sous la même garde. |
| Programmation et fonctionnement | Transport MAC/PHY autorisé, observation de charge ALX et activation sous bail. Aucun armement ajouté. |
| Fin des accès | Preuves physiques de repos, neutralisation, synchronisation IRQ et drainage. Le retrait après activité reste à raccorder et à qualifier. |
| Pilote isolé | Relier en invité le processus PORTAL au lot OEM réel, aux prêts, notifications, révocations et restitutions. |
| Admission et échanges | Dynabook avec NVMe et SWFLAG préservés. MSI avec SATA, séparation bidirectionnelle et veto GM107. Autorisation distincte avant tout essai. |

Les [écarts de compilation](reproduire.md) bornent la qualification des produits. La réserve MSI 3/4, le décès entre consommation TX et DD et une ancienne opération DMA/IRQ achevée après scellement restent ouverts. Réception antérieure close à 31/60 minutes, mandat 2 clos partiellement à 176/180. Ce complément est distinct. A8 fermé, v0.25.0 ouverte, mandat 3 non engagé.
