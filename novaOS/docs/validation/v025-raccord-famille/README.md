# Ethernet v0.25.0 · Programmation des anneaux sous bail

10 décembre 2026 · [English](README.en.md) · [Recette](reproduire.md) · [Résultats](resultats.json)

**Avancée de clôture.** Le raccordement logiciel de la préparation des files progresse pour les deux familles. Le chemin RAM passe maintenant du vrai port pilote au contrôle du courtier pour un lot entier, avant armement. La validation porte sur le code et sur les refus de ce chemin. Aucun accès Live ajouté. A8 fermé, v0.25.0 ouverte.

| Dépôt / Repository | Révision / Revision |
|---|---|
| NovaOS base | `fb8bad276c91077371eb95243d60472b31955efa` |
| NovaOS import PHY | `6134e31c675f7dfc8c393331bbb31b950d114885` |
| NovaOS mesure / measured | `0c80b211615222116a5166f19c37e13131211db0` |
| NovaKernel | `22104022e1666f8262b17a5d2ddda0817c0caaf4` → `c05bd53625aeaa4c105df13bcbb33488677d3a75` |
| NovaDrivers | `1f06b218a384a04feb01ea3ddfb92acab393b17d` → `e4f86417a1c883184ce6ae2ea537f3563861a077` |
| NovaNet | `2ec802c3eac30bafda509eaa32a383b2714567de` |

Le commit du présent dossier ajoute la recette et les preuves après mesure. Deux verrous successeurs revus, sept inchangés. Chaque successeur remplace un seul fichier. Les chemins de sources ci-dessous se lisent dans l’assemblage vérifié.

## De la proposition à la décision

Auparavant, `tests/ethernet_pci/partage.rs` appliquait directement dix propositions une à une dans le modèle puis vérifiait les bases finales. Le pilote possédait déjà `Port::soumettre_anneaux`. Le parcours de retrait ne passait pas par cette soumission de lot et son échec sans repli.

* Dans NovaOS, `Gestion::preparer_modele` et `Actif::proposer` raccordent le port au même bail que l’échange et le retrait. Le banc contrôle les identités, la géométrie, les sens des traductions et les pages initiales. L’appel est synchrone dans le processus hôte. Aucun nouvel échange IPC entre processus n’est revendiqué.
* Dans NovaKernel, `kernel/src/hardware/physical_dma/port_oem.rs`, `Retenue::activite` exige une proposition unique de la cible attendue et son succès. `prescription` recalcule les mots depuis les traductions observées côté régie. Pages distinctes non nulles de 4 Kio, alignement, addition vérifiée, partie haute commune au profil RAM ALX. Les tests incluent des adresses au-delà de 4 Gio. Le plan entier, la largeur, l’ordre, les valeurs et la fenêtre sont contrôlés avant le premier dépôt. `programmer` reconfirme garde, domaine, progression et bases aux bornes des opérations. Le dernier contrôle précède l’ouverture existante. Les régies et observations du banc sont modélisées. Cette séparation des calculs n’établit aucune indépendance matérielle.
* Dans NovaDrivers, `tests/ethernet_pci/modele.rs` expose les relectures et fige les neuf paramètres ALX à l’impulsion. TGP exige dix dépôts, dix relectures immédiates puis dix de l’ensemble. ALX relit deux fois neuf paramètres avant la commande 0x1534 et compare l’image capturée. La capture interne au modèle reste à remplacer par une preuve applicable au silicium. Aucun acquittement physique n’est déduit de l’écho d’une commande.
* Une file par sens, 256 entrées et dix mots sont les limites du profil de laboratoire. Toute autre géométrie exige une prescription propre et une nouvelle qualification. Aucun plafond global ajouté. La garde existante, les conditions MAC/PHY, SWFLAG sur TGP, MSI et masque INTx sur ALX, les quatre observations de retrait et le refus de restitution sur dette restent nécessaires.

## Mesures et contre-exemples

Sur **chaque** hôte Darwin ARM64 natif et x86_64 Rosetta, 54 tests passent, dont les deux nouveaux. Les deux tests à entrées privées sont exercés séparément. Les comptes ci-dessous détaillent des parcours inclus ou relus. Ils ne s’additionnent pas comme des suites indépendantes.

| Parcours par ISA | Observation |
|---|---|
| 17 TGP et 19 ALX à 384 Mio représentés | Un nominal par famille échange une paire et rend les pages. Les 16 autres TGP et 18 autres ALX refusent le retour et la réadmission dépendante. Les 258 ou 259 pages restent réservées, témoin voisin vérifié. |
| Avant dépôt | Garde perdue avant traitement de la proposition, bases indisponibles, incarnation périmée, largeur, ordre, adresse voisine ou dernier mot faux. Zéro dépôt d’anneau, même lorsque seule la fin du plan est invalide. |
| En cours de programmation | Perte de garde après trois dépôts, quatrième écriture incertaine, deuxième lecture absente, dérive d’un mot déjà relu, réponse perdue après programmation. Aucun armement. ALX refuse aussi une charge absente ou étrangère. Les dépôts comptent les tentatives, y compris l’impulsion sans effet injectée. |
| Après armement | Cause résiduelle, prêt étranger, événement tardif au retour local, perte de pilote **injectée** au rang 257. Ce dernier cas garde un TX et un RX non soldés. |
| Relecture indépendante | Ordre et valeur des accès confrontés aux constantes de la fixture, droits et soldes confrontés aux verdicts. 14 altérations hors ligne rejetées, en plus de 21 et 13 dans les deux lecteurs antérieurs. |
| [Retrait court](../v025-retrait-court/README.md) et [lot 7](../v025-net7/README.md) | 76 observations courtes et 103 bilans historiques identiques selon leurs lecteurs, réemploi inclus. Les hauteurs 384 Mio, 4, 16, 32, 64 et 128 Gio sont représentées sur mémoire clairsemée. Aucun changement de politique d’allocation ni mesure de pression réelle. |

Le premier précontrôle attendait à tort dix lectures sur la dérive ALX. Le mot 0x1580 est le deuxième de la seconde passe. Le refus à la onzième lecture est correct. Le lecteur vérifie sa position. La première mise au point du lecteur a aussi corrigé son ordre attendu, nominal en tête. Aucun journal réécrit.

## Compilation et portée

L’entrée autonome `courtier_invite.rs` ne déclarait pas `phy`, nécessaire à `registres::implantation`. Régression E0432 reproduite à l’introduction du verrou NovaOS `b2f30dcf5c37de29fca37745488861fda865c1ee` (NovaDrivers `627789da558e092657d367536920fa60aaa39afc`) et à la base. Son parent NovaOS `4e57431d890a75e91b6e2ca2d736c05ecbdc739e` compile. Le correctif séparé déclare le module existant. La [régression de construction](construire_invite.py) exige l’édition de liens autonome et conserve les deux négatifs.

[Assemblages](identite.json) et [produits](produits.json) distinguent cette correction du raccord. Entre témoin corrigé et candidat, les segments chargeables et produits sans symboles concordent pour les noyaux x86, Arm, Q35, les deux profils passifs et le courtier autonome. Les ELF x86 complets des noyaux diffèrent. Le courtier autonome et le noyau Arm concordent aussi intégralement. Avertissement de dépouillement automatique rust-objcopy (libLLVM absente de sa recherche). La passe explicite llvm-objcopy et les comparaisons aboutissent. Les constructions ne sont pas des démarrages.

Le seul implémentant de `ActiviteModele` est le banc hôte. Arm exclut ce module noyau. La déclaration PHY répare la compilation de l’ancien binaire autonome sans changer son traitement. Aucun scénario invité ne consomme ce nouveau raccord. Aucun démarrage, menu, firmware ou rejeu VM, à aucune taille. Les témoins NET4 Ring 3/EL0, 82574L et NVMe/AHCI restent attribués à `25ef9789b68511590ff9863b8725bb6800ef87e9` dans leur portée historique. Leurs chemins fonctionnels restent inchangés. Aucune nouvelle mesure réseau physique, de performances ou de stockage. Mort entre consommation TX et DD et fin matérielle après scellement non exercées. MSI 3/4 de cause inconnue.

8 743 entrées communes identiques entre les trois assemblages. Les neuf verrous et les deux suites de chaîne passent. Les messages Git d’objet absent proviennent des deux négatifs sur copies isolées. Registre sur 900 chemins, 9 tests ABI et 5 tests de registre, 257 fonctions, 17 domaines, 48 sélecteurs et 12 paires de fiches FR/EN. La relecture des trajets retrouve exactement 40 refus TGP et 30 ALX. Le banc NV25 distinct, qui importe le modèle modifié, retrouve au total 18 échanges et 4 refus avec 22 défis distincts. Les deux bibliothèques sur cibles nues y sont seulement compilées. Ce témoin ne passe pas par le nouveau courtier.

## Limite de clôture

Les [prérequis de plateforme](../v025-retrait-court/plateformes.md) restent ouverts. Pour Dynabook, origine de garde dès les premières pages, titre PI/GCD et exclusivité BAR, agents persistants, continuité NVMe et preuve de repos MAC/PHY et SWFLAG. Pour MSI, origine et remise, trajets bidirectionnels DMI/PEG, GM107, SATA et livraison puis purge MSI sous masque INTx. Les 70 refus et le veto demeurent. Pour les deux, il manque une source admissible de garde et d’observations, le raccord privilégié aux ressources effectivement admises et la qualification distinctement autorisée de prise, échange, protocoles et restitution. Aucun changement de droits, de menu ou de feuille officielle.
