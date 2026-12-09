# Ethernet v0.25.0 · Unité VT-d partagée et retrait des deux profils

9 décembre 2026 · [English](README.en.md) · [Reproduire](reproduire.md) · [Sources et décisions physiques](sources.md) · [Mesures](comparaison.json)

**Résultat de laboratoire.** TGP et ALX accomplissent sur RAM un cycle actif avec stockage voisin, puis rendent leurs pages lorsque toutes les preuves du modèle concordent. Les 23 cas incertains conservent tout le lot. Aucun producteur Live, droit matériel ou changement d’ABI. Les deux PC restent refusés. A8 fermé, gel `33bfa7c6` maintenu, v0.25.0 ouverte.

| Dépôt / Repository | Départ / Base | Révision mesurée / Measured revision |
|---|---|---|
| NovaKernel | `fd043c839b93e6e72fb49a10debaedeb1570f267` | `38c001d2d3db05d49c94d2759288833feabf6e62` |
| NovaDrivers | `9f176eb7f2eeb5cd2a23f44b211a7cbfd9980934` | `3878789b0908c81b759bf161f6fef67705a563bc` |
| NovaOS, hôtes / hosts | `6cda3bc2772daa295dd3c20ea44956afb6bc5a21` | `b0080c1f146d59e39e6b71f25dd52f8ae3bf1db1` |
| NovaOS, invité / guest | `b0080c1f146d59e39e6b71f25dd52f8ae3bf1db1` | `5fcbe637374a6b8bffc4d00e7d46bbe4f5ec6b6d` |

| Verrou / Lock | SHA-256 | Imports | Notices |
|---|---|---:|---:|
| [Kernel](../../../../components/novakernel.lock.json) | `5a60f162bc80834e8fd63fbdba39884cf44b7e89c5606b41d46291f62cca0d93` | 252 | 9 |
| [Drivers](../../../../components/novadrivers.lock.json) | `73193b4448faabb8fbcc82a7933577488c0001abfa4758bb8767c86b86dc5c4b` | 165 | 1 |

## Qui détient quoi

- **Unité VT-d, NovaKernel.** Dans `diagnostic-5u/remise_plateforme.rs`, l’origine supplémentaire conserve une racine traduite active, les tables de service, les domaines, routes et réservations des voisins. Elle vérifie les plages et les traductions en identité imposées par les RMRR. Aucun arrêt global de l’unité. Les voies froide et dormante gardent leurs propres contrôles.
- **Groupe PCI.** Profil prudent à cible unique sans alias ni réservation sur la cible. Ponts justifiés individuellement, alias voisins suivis, GPU et fonctions opaques refusés. Les tests de groupe couvrent aussi ponts, réservations, routes et conflits. Le modèle positif commun invente une NIC et un SATA sur la même unité. Il ne reproduit aucune carte mère.
- **Bail.** Le titre emprunté lie démarrage, génération, titulaire, incarnation, SID, domaine, BAR, destination d’interruption et pages. La garde vérifie le patrimoine déclaré et un journal contigu depuis la première page, reprises EFI incluses, carte finale, recouvrement et noyau. Chaque observation prolonge exactement le préfixe et couvre sa borne. Les onze étapes de remise fermée restent contrôlées. Rupture après réservation, ambiguïté ou abandon imposent l’isolement de la cible. L’isolement conserve les ressources incertaines.
- **Limite de confiance.** Le producteur simulé fournit horloge, inventaire exhaustif, identifiants des preuves DMA, IRQ, PCI et agents, exclusion et notification persistante des incidents. Le consommateur vérifie leurs relations. Il ne mesure pas leur authenticité ni l’absence d’interférence entre observations. Le raccord des deux titres est dans le [banc](../../../tests/ethernet_pci/partage.rs). Aucun titre physique ne peut être déduit de ces valeurs.
- **Bornes.** Profil de traduction à quatre niveaux, IOVA sur 48 bits, pages de 4 Kio et table de 256 entrées d’interruption. Le journal a un plafond logiciel provisoire de 1 Mio logique divisé par la taille d’un intervalle. Refus si la couverture ou l’allocation manque. La comparaison du préfixe et les contrôles de recouvrement coûtent davantage avec la population. Avant élargissement, mesurer cette charge et qualifier une continuité incrémentale authentifiée ainsi que les autres géométries. Aucun plafond mesuré de machine.

## Files et restitution

NovaDrivers conserve le contrat privé du pilote utilisateur. `domaine.rs` énumère la carte complète et contrôle sa correspondance. `port.rs` suit phase, liaison, séquences TX/RX, cause pendante et ordre des acquittements. Chaque file compte 256 positions. Deux ensembles de 128 pages portent les tampons de 2 048 octets, en lecture TX et écriture RX du point de vue du contrôleur.

| Profil | Anneaux et preuve TX | Traitement des causes sur modèle | Total |
|---|---|---|---:|
| I219-V13 TGP | Deux pages mixtes, DD du descripteur attendu | Lecture ICR | 258 pages |
| Killer E2400 ALX | Deux pages lues, une page de retours écrite, index consommateur et série | Acquittement MAC W1C et PHY pour la liaison | 259 pages |

La NVM reste en lecture seule. La liaison tombe, une émission est refusée puis la liaison revient. Une cause ne rend aucun crédit TX. INTx reste masqué pendant le cycle actif simulé, MSI et MSI-X désactivés. Le banc interroge les causes, sans livraison d’IRQ TGP ou ALX. La lecture PHY est modélisée.

Le courtier privilégié `physical_dma/port_oem.rs` raccorde le cycle simulé au retrait existant. Il vérifie la commande, les bornes, le retrait CPU, le masquage, le repos du profil, le drainage, les invalidations IRQ et DMA, le scellement et les prêts RX. La restitution TGP inclut SWFLAG. Un succès nominal retire les traductions de la cible et solde le dernier prêt. Une seconde restitution échoue. Une incertitude sur la garde interdit de conclure à l’arrêt matériel, même si le modèle a coupé la commande. Aucun redémarrage implicite.

## Qualification nouvelle

- À chemin constant, le témoin passe 32 tests Ethernet par hôte. Le candidat en passe 34, ainsi que 46 tests VT-d et 2 tests isolés de suivi IRQ sur chacun de Darwin ARM64 natif et x86_64 sous Rosetta. Les décomptes se recouvrent.
- Dans les quatre tests filtrés de fin de bail, **35 cas de partage par hôte** donnent les mêmes résultats. Douze cas nominaux couvrent deux profils et six placements de pages à 384 Mio, 4, 16, 32, 64 et 128 Gio. Le bus de RAM clairsemée traduit les adresses. Chaque succès rapproche 257 paires TX/RX de 1 514 octets, franchit le tour d’anneau et vérifie la ligne du voisin, sa page témoin et le témoin interne. Le pair et les traductions sont simulés. Aucune marche de table physique ni mesure de capacité.
- À 384 Mio, onze incidents par profil et l’acquittement PHY manquant sur ALX retiennent respectivement toutes les 258 ou 259 pages. Sont exercés le journal, le voisin, la commande, l’ordre, la route, le trafic en vol, un prêt, le délai, la génération, un incident après scellement et une TX sans solde. Les tests complémentaires refusent les géométries et causes incohérentes.
- Verrous successeurs contrôlés depuis leurs ancêtres, sept autres verrous inchangés. Six contrôles historiques Kernel, deux de chaîne et neuf communs réussis. Index privé de 865 chemins, neuf contrôles ABI, 257 fonctions, 17 domaines, **48 sélecteurs**, douze paires FR/EN et cinq contrôles des fiches. NovaSDK et NovaNet inchangés.
- Compilations hors ligne des noyaux x86_64 et AArch64, des profils x86 passifs `photo-decodeurs` et `live-admission-a8`, du noyau Q35 et du modèle invité. Les quatre premiers gardent leurs segments chargés, point d’entrée et produits dépouillés identiques au témoin. Seul ARM garde aussi tout le fichier brut identique parmi ces quatre. Q35 et le modèle changent. Six échecs de dépouillement interne `rust-objcopy` par révision, bibliothèque LLVM introuvable, sont conservés. Le passage explicite par `llvm-objcopy` de la recette réussit. Bibliothèque VT-d compilée pour les deux ISA sans OS et UEFI. Bibliothèques Ethernet sans OS compilées aux deux ISA à la révision invité.
- **Exécution Q35, 82574L uniquement.** Le second commit mesuré ajoute au lecteur un profil explicite et son test. Les deux implantations ont été désassemblées. Les 88 octets couvrant les deux appels observés sont identiques, les empreintes des pilotes diffèrent. Un profil croisé est refusé. Les contrôles du banc, du verrou et du lecteur réussissent. Cinq démarrages à 384 Mio avec pair local isolé. Les deux incarnations MSI donnent 2/2 puis 4/4 IRQ invitées/remappages. Le précédent 3/4 reste inexpliqué. MSI-X donne 4/4 à chaque cycle avec drainage 2 puis 4. Faute et perte de pilote retiennent 6 et 8 cadres. IRQ inattendue aboutit au refus terminal prévu, sans rapprochement de page WAIT dans ce cas. Les quatre autres cas permettent ce rapprochement. Treize altérations de traces sont refusées séparément. La copie unique du magasin inactif a été contrôlée sous verrou avant et après chaque démarrage, bases protégées et variations autorisées vérifiées, puis retirée. L’original a été revérifié.
- **Non exécuté.** Le modèle ELF autonome reste compilé seulement, sa recette historique exporte une autre révision. Aucun ArmVirt, UTM, démarrage physique, essai de menu ou invité de 4 à 128 Gio. Le nouveau placement est celui du banc clairsemé et les quatre produits système ci-dessus conservent leurs segments. Le profil de régression Q35 est fixe. Aucune extension des anciennes qualifications. Les contrôles de démarrage et validations physiques applicables restent requis avant fusion.

## Anomalies corrigées et limites

1. Le banc `88899c7a` attendait à tort un refus froid par le seul partage. `3d605018` distingue le voisin indépendant accepté et sa réservation en identité refusée par le chemin froid. Le contrat historique reste intact.
2. La première garde `945ace1` pouvait relire la même borne. `38c001d` exige une progression, vérifie aussi la destination au drainage et éprouve le rejeu avant et après remise.
3. Le bus `6587e1f` confondait attente de drainage récupérable et perte définitive de garde. Échec du test historique reproduit sur le candidat intermédiaire à `b3443641`, 33/34 en ARM64. `3878789` et `b0080c1f` distinguent l’isolement terminal, conservent le cas récupérable et refusent la libération tardive après perte de garde.

Les deux révisions mesurées diffèrent uniquement par le lecteur Python Q35 et son test. La livraison de ce dossier ajoute le rapport, les mesures et la relecture. Le réemploi est limité aux entrées identiques. Les sommes locales ne portent aucune signature.

Le prochain arbitrage porte sur un producteur indépendant de preuves bornées et une population plus représentative en laboratoire. Les [obstacles distincts des deux PC](sources.md) interdisent encore tout essai actif.
