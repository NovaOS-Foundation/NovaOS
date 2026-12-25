# Ethernet v0.25.0 · Restitution avant le premier tour

10 décembre 2026 · [English](README.en.md) · [Reproduire](reproduire.md) · [Résultats](resultats.json) · [Plateformes](plateformes.md)

**Retrait court fermé sur les deux modèles RAM sérialisés.** Un bail sans trafic peut être rendu et ses mêmes allocations réemployées. Il reste interdit de prendre les cartes physiques. A8 fermé, v0.25.0 ouverte.

## Cause et correction

À la [base du lot 7](../v025-net7/README.md), le producteur remplissait l'inventaire au fil du trafic et exigeait toutes les entrées à la fermeture. Une case jamais visitée manquait. Il supposait aussi des paires, une dernière offre et une notification ALX. La condition de couverture apparaît dans `27d73320a2064c89456c280e517e7eb3d36a6d5f` (lecture du code). Cette limite du banc pouvait imposer la conservation. Aucun défaut de silicium ni minimum de trafic du contrat noyau n'en découle.

1. Avant maîtrise du bus, sous garde, [initialiser](../../../tests/ethernet_pci/files7.rs) vérifie bases, curseurs, causes, absence de vol et origine du journal, puis lit chaque descripteur nul. Les 512 entrées TGP ou 768 ALX couvrent 256 indices par sens. ALX distingue offre et retour RX. Une sonnette ALX jamais écrite diffère d'un retour à zéro. Les deux écritures de configuration TGP restent comptées séparément des dépôts.
2. Le bus RAM du fournisseur observe les écritures CPU et NIC sur le passage commun, sans alias dans ce modèle. Rang absolu contrôlé, adresse, taille et octets doivent correspondre. Les quatre dernières mutations suffisent au pas sérialisé actuel. Un trou, un dépassement ou un changement même effacé interdit le retour. Cette instrumentation ne serait pas disponible telle quelle sur le matériel.
3. Le [cycle](../../../tests/ethernet_pci/partage.rs) distingue jamais déposé, engagé, terminé en attente et soldé par dernier rang de chaque indice. Une offre interne ouverte reste une dette identifiée jusqu'au retrait sûr. Aucun prêt étranger ni fin non rapprochée n'est accepté. Le profil garde un engagement par sens, un préfixe apparié puis éventuellement un seul sens. Sans trafic il n'y a ni cause ni notification. En activité, TGP sonde et ALX exerce une notification modélisée puis le sondage. Ce décompte est propre au scénario. Aucune bijection MSI générale.
4. Le courtier conserve la garde, le gel, le retrait CPU, le repos par famille, le drainage, les masques et les acquittements IRQ/DMA. Il exige quatre constats complets du même bilan après invalidations, scellement, préparation du retour des prêts et retour du titre local. Chaque constat accepté couvre **toutes** les cases, les octets, les rangs, les têtes, les publications et les causes. La garde reste requise avant restitution. La déclaration du pilote seule ne suffit jamais.

## Preuves nouvelles

Sur **chacune** des deux exécutions Darwin (ARM64 native et x86_64 Rosetta), 52 tests passent et les deux tests sur inventaires privés passent séparément. Le [lecteur](relire.py) recalcule les événements attendus, vérifie les bornes, le voisin et les décisions dans l'ordre et compare les deux ISA. Il refuse 21 altérations hors ligne par ISA. Les cycles ci-dessous sont imbriqués dans les tests.

| Par famille et par ISA | Résultat observé |
|---|---|
| 13 profils, deux incarnations chacun | 0/0 et 1/1 avec et sans offre finale, 4/4, 3/0, 0/3, 3/1, 1/3, puis 255, 256, 257 et 513 paires. Quatre constats par retour. Les nombres désignent le trafic, la profondeur des anneaux reste 256. |
| Réemploi | 13 reprises et une transition supplémentaire de 513 paires vers zéro sans offre. Mêmes allocations et adresses, effacement vérifié, incarnation 5 puis 6, époque 6 puis 7. |
| Refus | Origine inconnue, case omise, vierge altérée, écriture puis restauration, prêt étranger, cause résiduelle, lecture absente, cause tardive après retour local. Une première restitution réussie précède aussi le refus d'une ancienne fin présentée seule au bail suivant. |
| Solde | 29 restitutions, 9 conservations terminales. Chacun de ces refus garde les 258 pages TGP ou 259 ALX et refuse la réadmission dépendante. Le témoin voisin reste intact. Une fin observée dans la NIC ne crédite pas à elle seule le titulaire. |

Le lecteur historique retrouve exactement les 103 bilans par ISA et refuse ses 13 altérations. Les hauteurs de placement RAM 384 Mio, 4, 16, 32, 64 et 128 Gio couvrent les témoins historiques dont 513 paires. Les nouveaux cas utilisent 384 Mio car ni allocation ni traduction ne dépendent du nombre de dépôts. Aucun résultat de pression mémoire. Les 70 refus de trajet sont identiques, veto GM107 maintenu.

Le pair hôte NV25 importe le bus modifié. Sur les deux ISA réunies, 18 échanges sur les couples de trois profils, 4 refus et 22 défis distincts sont relus. Les processus Rust exercent les ports. Python interprète le défi, fabrique la réponse et vérifie le retour. Les deux bibliothèques sans système sont compilées pour les deux cibles, sans exécution sur celles-ci. Deux tests de chaînes de verrous réussissent sur copies isolées.

## Attribution et limites

L'[identité des assemblages](identite.json) distingue les trois fichiers de tests, le seul verrou NovaDrivers et les deux pièces du reçu. 8 735 autres fichiers ou liens sont identiques. Les neuf verrous sont contrôlés, y compris les compositions liées à la nouvelle révision. Aucun changement de contrat, de code invité ni des 48 sélecteurs ABI.

Les résultats invités cités ici restent ceux de `a9c7a51a03fc1c91a181d4c048a13c960b304b30` du lot 7. Seul son dossier de validation change jusqu'à la base. Les trois modules modifiés alimentent les tests hôtes. Les entrées invitées Q35 Ring 3, ArmVirt/GICv2 EL0, 82574L et stockage autonome NVMe/AHCI restent identiques. Aucun redémarrage, nouvelle qualification de ces binaires, mesure ALX ou nouveau protocole. Mort entre consommation TX et DD, ancien DMA ou IRQ achevé matériellement après scellement restent non exercés. La cause du rapport MSI 3/4 reste inconnue.

Au précontrôle, une référence TX hors portée dans une branche de refus a empêché la compilation. Le scénario utilise désormais sa propre charge et reste exercé. La première lecture a aussi attendu à tort la cause tardive TGP sur ALX. Le lecteur vérifie maintenant 1 et 0x8000 respectivement, sans altérer la trace. Les refus de préparation des assemblages et du comparateur sont décrits dans la recette.

La décision restante porte sur les [preuves de plateforme](plateformes.md), puis sur le raccordement et les essais physiques distincts des deux machines. Aucun droit Live ni changement de feuille officielle.
