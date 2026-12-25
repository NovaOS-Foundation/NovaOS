# Remise coopérative Ethernet sous garde continue · v0.25.0

10 décembre 2026 · [English](README.en.md) · [Rejeu](reproduire.md) · [Mesures](mesures.json) · [Plateformes et collecte proposée](plateformes.md) · [Références](references.md) · [Empreintes](SHA256SUMS)

**Arbitrage demandé.** Retenir le transfert ciblé pour le laboratoire. Maintenir les deux refus physiques. Aucun appel de déconnexion EFI sur machine, aucune nouvelle autorité Live. A8 fermé, v0.25.0 ouverte, gel `33bfa7c6` maintenu.

## Révisions mesurées

| Dépôt | Parent de départ | Candidat technique |
|---|---|---|
| NovaKernel | `611a839e372d97808c9aa6c6f798a5481b02779b` | `f7f3c5a3d8025416e81a2cddb5d52ab0431217c2` |
| NovaDrivers | `cc88f55862b0c1f98bc82041ff73ed849abf39b3` | `bc1e1d82a47221cfe134094d78761163c03bab31` |
| NovaOS | `19ade09a79ae347c4ce36757dc15912f3f37c37f` | `8f2437efc8c5ea0e993eca38c942ec3bb2662f4f` |

Les deux fournisseurs sont des enfants directs. NovaOS avance par 2fda6481, 863710e0 puis 8f2437ef. Le commit de rapport ajoute seulement ce dossier. Le reçu de construction appartient à la pointe technique. Les deux verrous successeurs remplacent un fichier Kernel et deux fichiers Drivers. Les sept autres verrous restent identiques. Les sommes locales ne signent aucune délégation.

## Transfert modélisé

Dans l’assemblage, voir `novaOS/boot/diagnostic-5u/remise_plateforme.rs`, module `partage::cooperation`. Le producteur appartient au composant privilégié. Son adaptateur [Firmware](../../../tests/ethernet_pci/cooperation.rs) et le [moniteur des tables](../../../tests/ethernet_pci/production.rs) s’exécutent sur hôte. La séparation est logique dans ce banc. Aucun appelant Live ni nouveau sélecteur. Les origines historiques froide, dormante et protégée restent distinctes.

1. Avant effet, vérifier le périmètre, les consommateurs, les réservations, le bail, les pages et les ponts. Réserver la génération en rétention. Les noms déclarés n’accordent aucun droit. Comparer les liens déclarés aux mesures indépendantes attendues. Le pilote du bus et celui de la NIC ont chacun un binding et une image, éventuellement sur des handles différents. La provenance cryptographique des images est une entrée supposée du modèle.
2. Le premier profil est volontairement étroit. Une relation racine vers NIC, une gestion de la NIC et un seul enfant terminal du même agent, chacune ouverte une fois. Toute ouverture pertinente supplémentaire, dépendance de démarrage, ambiguïté ou couverture incomplète bloque. Cette borne de profil ne vaut aucune limite UEFI. Avant extension, instruire le graphe complet et ses dépendances.
3. Demander une seule déconnexion ciblée sur NIC, binding du pilote et enfant. La disparition du dernier enfant doit aussi terminer la gestion. Exiger le maintien de la relation racine et des identités, la disparition des deux relations NIC et de l’enfant. Refuser toute réponse manquante ou partielle. Aucun rattrapage global, aucune déconnexion du bus.
4. Exiger séparément repos, révocation, fins d’invalidation DMA et IRQ, absence de prêts, transactions, écritures postées, interruptions et rappels résiduels. L’adaptateur doit assurer la sûreté de l’arrêt avant effet, la couverture des agents persistants et la conservation des ressources même sur abandon. Les soldes sont simulés. Le banc commence avec une dette dans chaque catégorie et exerce chacune sans acquittement.
5. Le point lie démarrage, cible, droits, génération, rang et tentative. La première tranche s’étend depuis la première page jusqu’à la carte après arrêt. Sur rejet de clé, renouveler la carte et la tentative sous la même garde. Les constats précédents ne peuvent servir pour cette tentative. Après le premier appel de sortie, aucune nouvelle consultation de protocole de pilote. Les constats ultérieurs doivent provenir du moniteur privilégié. La reprise n’autorise aucune nouvelle déconnexion.
6. Le consommateur compare le patrimoine, le lot et le périmètre indépendants, consomme le gel une fois, relit la carte finale et le préfixe exact des mesures, puis exige les onze étapes historiques. Chaque nouvelle borne exige un prolongement. Une incertitude interdit le réemploi. La garde obtenue reste limitée à la RAM. L’exhaustivité des capteurs et l’exclusion des autres écrivains sont des hypothèses explicites. Une implémentation EFI devrait préallouer la mémoire avant la carte finale et assurer la rétention hors de la pile du chargeur.

## Pilotes et résultats

Dans `novaOS/user/ethernet-pci/{acteur,port}.rs`, les deux pilotes isolés lient désormais le même cycle à l’accord cuivre du profil privé gigabit duplex intégral, aux deux premiers prêts RX et à la commande MAC. Chaque réponse IPC doit correspondre exactement. Une incertitude consomme le cycle local. Le courtier garde ses comptes. Les prêts suivants utilisent le même contrôle. IRQ, complétions, arrêt et quarantaine restent exercés. ALX sans MSI reste en arrêt incomplet, INTx masqué. Aucun accès NVM en écriture. Quelques lignes voisines ont été reformatées sans effet fonctionnel.

| Contrôle nouveau | Portée et résultat |
|---|---|
| Darwin ARM64 natif et x86_64 sous Rosetta, par ISA | 51 tests unitaires VT-d et 43 tests hôtes réussis, deux entrées privées traitées séparément. 8 tests P25 et 5 de restitution antérieure rejoués. Les trois tests détaillés sont inclus dans les 43. |
| Remise, par profil et ISA | Sortie directe à 384 Mio et deux reprises à 384 Mio puis 4, 16, 32, 64 et 128 Gio. RAM clairsemée, 257 paires par parcours nominal, contrôles des pages, routes, réservations et témoin stockage. |
| Refus, par profil et ISA | 44 variantes avant cession, dont quatre ruptures transitoires rétablies pendant la reprise. Comparaison de la mémoire avant/après hors compteurs d’incident attendus. Après remise, quatre fautes à 384 Mio retiennent 258 pages TGP ou 259 ALX par cas. |
| Q35 x86_64 Ring 3 et ArmVirt GICv2 AArch64 EL0, chacun à 384 Mio | 9 cycles, 18 processus, 2 restitutions et 7 rétentions. Les 1 771 lignes BAIL concordent octet pour octet avec le témoin précédent. 30 altérations de traces refusées par lecteur, distinctes des exécutions. |
| Intégration | Inventaires DMAR privés, 70 directions inchangées en refus, 9 contrôles ABI, 48 sélecteurs, 5 contrôles des fiches, 2 tests de chaînes de verrous et 9 tests communs. |

Les processus invités sont isolés. Le matériel Ethernet, les interruptions et les trames de ces parcours sont modélisés. Le producteur coopératif n’a pas été exécuté dans le firmware invité. Les invités ont exercé le pilote et le courtier existant indépendamment du nouveau banc de remise. Aucune continuité physique déduite. Les autres tailles invitées sont omises, car les chemins d’allocation et de traduction invités sont inchangés. Aucun rejeu UTM, des menus Live ou du parcours 82574L dédié. Aucune qualification de démarrage physique. Les originaux inactifs ont été contrôlés, les copies retirées sous verrou, les bases préservées. Seules les deux initialisations Q35 admises ont été relevées comme exceptions.

## Contre-exemples conservés

Le premier banc 2fda6481 ne compilait pas à cause des imports globaux concurrents de Cas, Gestion et Solde. 863710e0 nomme les imports. Deux attentes introduites à 2fda6481 ont ensuite échoué. Le stimulus de perte de lien ne touchait que le statut MAC Intel, alors qu’ALX lit le registre PHY 17. Le test exigeait aussi un moniteur encore utilisable après une clé répétée. 8f2437ef cible la bonne lecture et exige l’arrêt du journal tout en comparant indépendamment la mémoire du voisin. Aucun refus de production relâché. Les régressions restent dans [partage](../../../tests/ethernet_pci/partage.rs) et le banc coopératif. Les journaux d’échec restent privés.

Avertissement de construction historique reproduit lors du retrait des informations de débogage par rust-objcopy, libLLVM.dylib indisponible. Les constructions ont abouti et les invités ont démarré. Aucun résultat revendiqué sur ce retrait. Aucun résultat binaire antérieur réattribué.

## Limite de confiance et prochaine décision

Le consommateur utilise ses propres attentes, le registre du gel et la relecture des tables. Les deux côtés partagent les mêmes capteurs de laboratoire. L’intégrité du producteur, la mesure des images, le droit de fermer, le gel persistant et la couverture temporelle sont des hypothèses du banc. La rétention survit à la disparition de l’adaptateur dans le modèle. Aucun essai de coupure électrique. La première tranche agrège les opérations avant la première carte. L’autorisation préalable doit donc garantir la sûreté de chaque effet, même en cas de perte du retour. Un échec après effet laisse la cible retenue.

Les compteurs de rang et de tentative refusent le débordement. Le journal réutilise la limite de travail de 1 Mio par vecteur logique et refuse la saturation ou l’échec d’allocation. Plusieurs journaux peuvent coexister. Cette borne d’implémentation ne garantit aucun budget global EFI. Dimensionner et réserver les tampons avant tout portage, puis qualifier leur épuisement. Les deux prêts et le profil gigabit sont propres au banc invité.

Sous réserve d’arbitrage, le prochain incrément consisterait à produire dans un firmware de laboratoire contrôlé les relations réellement ouvertes et les changements de carte, avec moniteur indépendant avant la première page protégée et jusqu’au retrait. Mesurer les effets réels d’un arrêt partiel sur une cible virtuelle. Préserver les refus des deux PC. Aucune collecte physique à engager sur ce seul résultat.
