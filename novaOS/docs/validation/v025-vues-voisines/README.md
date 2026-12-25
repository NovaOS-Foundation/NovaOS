# NovaOS v0.25.0 · Vues CPU du réseau et du stockage

13 décembre 2026 · [English](README.en.md) · [Recette et révisions](reproduire.md) · [Lecteur hors ligne](relire.py)

**Le relais froid TGP contrôle maintenant les deux réservations PCI entières et les quatre feuilles avant de poursuivre, puis à chaque borne jusqu’au retour.** Résultat du modèle Darwin sur `c2b0f747`. Tout écart constaté bloque la suite du contrôle. Elle ne donne aucun titre I219. Le cas ALX conserve son voisinage distinct.

| Plateforme | État au 13 décembre 2026 |
|---|---|
| Dynabook TECRA A50-J, I219-V13 | Prise physique non testée. Conditions logicielles d’admission non satisfaites. Faisabilité matérielle indéterminée. |
| MSI GE62, E2400 | Prise physique non testée. Conditions logicielles d’admission non satisfaites. Faisabilité matérielle indéterminée. Le veto GM107 demeure. |

Les essais passifs de `7fde4fa2` restent attachés à leur produit. Live inchangé, A8 fermé, mandat physique 3 non engagé.

## Chemin exécuté

1. Dans NovaDrivers, `novaOS/user/ethernet-pci/lecture_bornee.rs` garde la sélection des puces et tous les décalages de `Mac::pages`. `Mac::vue` et la nouvelle méthode de test `vue_cpu` utilisent `verifier_pages`. La première conserve l’ordre et la fréquence de ses rappels. La seconde valide la totalité des triplets formés du décalage, de l’adresse physique et de l’adresse virtuelle avant le premier rappel. Sur un deuxième décalage invalide, le témoin historique a déjà contrôlé la première feuille. Le nouveau parcours n'en consulte aucune.
2. Dans NovaKernel, `pci_inventory/lab_resources.rs` utilise le même arbitre `inscrire` pour les plages mémoire complètes. `RegistreVues::verifier` conserve les descriptions et les occupations du modèle. Chaque emprunt dépend d’une entrée unique et de son registre d’origine. La racine ou fenêtre parente doit contenir tout le BAR. L’index physique de BAR0 ne vient ni du routage ni d’un ordinal de la liste de ressources. Les bases PCI et physiques CPU sont comparées explicitement. Dans ce profil, toute translation non nulle est refusée. La géométrie seule du pilote est aussi testée avec des bases distinctes.
3. Dans `physical_dma.rs`, `Avant::verifier` choisit le suivi avant la première préparation. `PeriodeSuivie::couvrir` conserve les vetos historiques. L’identité de l’enfant, son BAR et la fenêtre racine viennent de la prise. [Le superviseur hôte](../../../tests/vtd_natif/nvme_froid.rs) livre identité, fenêtre de décodage et détention lors du même emprunt. La confrontation a lieu après libération de `UNITES`. Le profil d’épreuve ne peut pas se rabattre sur le chemin historique quand la vue manque.
4. `vues::Suivi::verifier` recontrôle la largeur, l’instance du registre, l’affectation et les bases virtuelles. `separer` vérifie les demandes ordonnées, les bornes, les alignements, l’unicité et les collisions des seules VA demandées. Le préfixe NVMe de deux pages est celui du profil du superviseur. Sa VA est vérifiée depuis `Bar::va(0)`. La base VA Ethernet est celle du modèle, confrontée aux descripteurs de sa table séparée et maintenue aux quatre bornes.
5. [La projection Darwin](../../../tests/vtd_natif/remise_fermee.py) reprend le corps de `memory::vue_io_exacte`, les limites de l’arène et les fonctions x86 `leaf` et `matches`. Seul l’emprunt du tas est dirigé vers la table du fil d’essai, préparée indépendamment des propositions. Le type UC est représenté. Les bits matériels A/D peuvent varier. Une PA étrangère, une feuille absente, des permissions ou un cache différents bloquent la poursuite. Aucune lecture de PAT, aucune pose ni suppression de mapping matériel. Le chemin natif de `prendre_et_rendre_oem_ferme` conserve `Mac::vue(..., crate::memory::vue_io_exacte)` et n’a pas été invoqué.

Le registre alloue selon les affectations fournies et retourne un refus sur épuisement. Les plans restent empruntés. La vérification à chaque borne n’alloue aucune page de périphérique. Les six index possibles viennent de l’en-tête PCI terminal. Les pages de 4 Kio et les deux fenêtres UC NVMe appartiennent à ce profil. L’étendue PCI du voisin n’est pas fixée par leur taille.

## Géométries et décisions

| Objet du modèle | Étendue réservée et vue demandée | Résultat |
|---|---|---|
| TGP | 128 Kio à `0x80000000`, uniquement `0` et `0x5000` | Accord avec NVMe distinct. Une revendication PCI de 4 Kio dans le trou à `+0x1000` échoue. |
| NVMe | 16 Kio à `0x90000000`, uniquement les 8 premiers Kio | Une revendication à `+0x3000` échoue malgré l’absence de vue CPU sur cette page. |
| ALX | Seule page à `+0x1000` | Ancienne et nouvelle vérifications concordantes sur six descripteurs. AHCI classe `010601h` écarté de l’entrée NVMe `010802h`. Aucun relais NVMe attribué au MSI. |

[Les épreuves](../../../tests/vtd_natif/vues_voisines.rs) distinguent les conflits de plages et les alias virtuels. Le NVMe aligné à `0x80008000` recouvre le BAR TGP sans collision des pages demandées. À `0x80020000`, les BAR sont adjacents et acceptés par le registre. Des VA distinctes peuvent alors occuper l’intervalle entre les deux feuilles TGP. Les adresses PCI de cet intervalle restent réservées. Les conflits sur 4 Kio utilisent un tiers fictif aligné. Décaler un BAR de 16 Kio d’une seule page invaliderait d’abord son alignement. La contre-épreuve d’alias virtuel fait coïncider les secondes VA malgré deux réservations PCI disjointes.

| Borne de premier refus | Refus par ISA | Exemples |
|---|---:|---|
| Entrée | 22 | Parent, fonction, index, largeur, provenance, page en trop ou manquante, décalage, translation, alias, descripteur, titre ou référence |
| Transition représentée | 1 | Vue absente |
| Décision | 1 | Vue absente |
| Retour | 9 | Registre substitué, perte de feuille, autre VA, suffixe, route ou SEND |
| Retour complet | 1 accord | Quatre observations, quatre feuilles par borne, seize descripteurs consultés |

Les 34 parcours par ISA totalisent 63 relevés, 162 appels à la sonde, 157 consultations de descripteurs et respectivement 12, 11, 10 et 1 étapes terminées. Cinq vetos de la sonde interviennent avant la consultation correspondante. Le banc contrôle les états des domaines, du voisin et des ressources. Aucun appel de prise physique, de publication ou de trafic. La stabilité des vues aux bornes ne prouve aucune garde continue par le firmware.

## Réception

- Darwin ARM64 et x86_64 sous Rosetta, par ISA, 78 tests réussis dans la sélection étendue dont 8 nouveaux, 16 refus de compilation attendus. Cette sélection exclut les deux cas privés exécutables seulement par `perimetre_dynabook.py` et `projection_r05.py`. Pas de nouvelle collecte. Les suites qui se recouvrent ne sont pas additionnées.
- Par ISA, 70 tests des alias, 53 du registre, 44 de l’emprunt, 20 à froid, 1 de continuité, 62 de réservation, 70 de coopération, 25 de 5U, 18 d’inventaire par sélection avec et sans registre. Les dossiers ont conservé 40 et 30 refus logiciels. ABI à 48 sélecteurs, 13 exclusions de la voie froide et 10 du registre. Cinq consommateurs x86_64 contrôlés en types. Les avertissements des cinq contrôles de types et de la construction NVMe sont identiques à ceux des journaux précédents, dont des éléments inutilisés et la dépréciation de `fetch_update`.
- Incident du lecteur en développement. La première mutation du champ `bornes` atteignait la série d’affectation NVMe, qui emploie la même chaîne. Le lecteur isole maintenant les lignes des vues avant modification. Le contre-exemple est conservé dans `contre-exemple-lecteur`. Huit mutations ciblées refusées par ISA. Aucun commit antérieur du produit en cause.
- [La comparaison des ELF](comparer.py) confirme que la section `.text` de 1 298 212 octets et les quatre acteurs READ (gestionnaire, pilote, bloc, client) sont identiques. Les ELF complets diffèrent. Les 713 548 octets différents de `.rodata` appartiennent à quatre exemplaires de `storage-media.bin`, au shell et à sept utilitaires. `sched/process/ipc/nvme_port.rs::nvme_group` ne sélectionne `storage-media.bin` qu’à partir de `profile::INIT`. La comparaison circonscrit les écarts sans en attribuer la cause ni qualifier les autres sélections. Aucun nouveau démarrage, aucune copie OVMF, aucun verrou pris. Les points 384 Mio, 4, 16, 32, 64 et 128 Gio ne sont pas rejoués. La règle invitée et la géométrie du profil NVMe restent inchangées. Les quatre séries de [4994050f](../v025-alias-nvme/README.md), produit `5b8d2912`, sont relues à leur révision. Elles seules attestent les 30 commandes administratives et 7 READ, sans WRITE ni FLUSH. Les 12 refus de référence Ethernet sur les 4 baux sont historiques.

## Premier raccord possible

Sur un futur profil Q35 fermé, le point de rencontre est `sched/process/nvme.rs::exercise`, juste après `test.verifier(domain, "prepare", plage.1)?` (ligne 578) et avant `Controller::prepare` (ligne 626). À cet instant, `domain.prepare(pid)` et `Suivi::ouvrir` ont relié le processus à son époque et à ses ressources. Emprunter `Domain::registre_nvme` et `Domain::emprunter_voisin` sur ce même domaine, puis comparer sous cet emprunt les deux alias détenus par `Bar` au seul plan Ethernet de laboratoire. Rendre disponibles dans ce profil les prédicats descriptifs seuls. La table de test Darwin et les titres fictifs restent exclus de l’invité.

Critère proposé pour un prochain mandat, même titulaire et époque aux bornes préparée, active et avant fin, constat indisponible après retrait ou quarantaine, refus d’un alias conflictuel sans nouvel accès, mêmes lectures de stockage, aucun changement de `Dossier::exiger`. Le contrôle de géométrie doit pouvoir être observé même si la référence Ethernet complète manque. Aucune demande d’activation.

Ce Q35 sans NIC ne contient ni I219-V13 ni la topologie du Dynabook. Il ne fournit pas la délégation PI/GCD de l’enfant I219, les titres complets du voisin, la route, la continuité NVMe sur l’unité partagée ni la garantie sur ME/SMM. La plateforme ou son moniteur authentifié doit corroborer la garde depuis avant la première exposition jusqu’au retour. Les consommateurs NovaOS ne peuvent pas la recréer à partir d’un relevé tardif.
