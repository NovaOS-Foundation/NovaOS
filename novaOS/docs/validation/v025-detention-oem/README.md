# Détention OEM persistante hors UNITES

11 décembre 2026 · [EN](README.en.md) · [Recette](reproduire.md) · [Soldes](resultats.json) · [Produits](produits.json)

**Le dépôt du noyau garde le même lot et la même autorité entre deux appels.** Les tests exécutent le code de production sur Darwin ARM64 et x86_64 sous Rosetta avec une unité, un fournisseur d’autorité et une table de processus représentés. Aucun fournisseur OEM natif ne peut ouvrir ce parcours. Les essais invités mesurent séparément la non-régression des profils existants.

| Composant | Témoin | Candidat mesuré |
|---|---|---|
| NovaOS | `7db9cfbb6959e04cd870572a2884589e987ffba0` | `34f4074234ef2202283ac231bfe669fde850249e` |
| NovaKernel | `0614080cacdba128928cdac3e0678b4a7b15fc59` | `ab0d48c2ff556ef5ee64ac26bc9908c06abd9750` |
| NovaDrivers | `e166f119f2294446e3767ccb8ce14d7d8847be97` | inchangé |
| NovaNet | `2ec802c3eac30bafda509eaa32a383b2714567de` | inchangé |

## Propriété et ordre des verrous

Dans NovaKernel, sous `novaOS/kernel/src`, voir `sched/process/ipc/mod.rs` (module `depot_prive`) et `hardware/physical_dma/natif.rs` (module `reservation`). Le superviseur choisit `installer_oem` sur un dépôt ouvert, avant la première publication. La branche historique garde son contrat. Un lot déjà publié par celle-ci reste inéligible.

```text
Domain.oem
└── Depot<RecuPrive>  [titre du noyau, état, emplacement exclusif]
    └── Recu          [jeton, cible, destination, mappings]
        └── Box<Detention<K,A>>  [clé, autorité A, lot A::Lot, témoin A::Temoin]
UNITES → domaine du même jeton → cadres, tables, contexte, route
```

1. L’allocation précède les verrous. Le noyau possède les valeurs par déplacement. La contrainte `Send + 'static` exclut les emprunts de pile. Aucune conversion depuis un titre passif, aucun `unsafe Send/Sync`, pointeur auto-référent ou destructeur de restitution.
2. Sous garde de l’ordonnanceur, `conduire_oem` contrôle le titre et réserve l’emplacement. Le reçu sort seul. La garde est relâchée avant l’accès aux alias puis au mutex UNITES. La réservation du dépôt survit à cette sortie.
3. Sous UNITES, les consultations du fournisseur sont bornées et sans allocation, verrou, IPC ou réentrée. Seules les décisions du noyau reprennent brièvement la garde de l’ordonnanceur dans cet ordre. Après libération de UNITES, la remise du reçu au dépôt arbitre aussi une fermeture survenue après la dernière borne.
4. Le contrat scellé `Persistance<K>: Publication<K>` couvre tout l’intervalle depuis l’origine, y compris les périodes hors mutex. Le témoin doit couvrir l’authentification des identités de démarrage de 16 et 32 octets, les titres, la garde continue et la maîtrise des agents, BME fermé, moteurs arrêtés et absence de trafic. Une lecture finale favorable ne suffit pas. Seule la régie hôte implémente le contrat.
5. Les contrôles de publication passent avant exposition, après les contextes et après la route. Seule la réussite de la nouvelle branche ouvre `Detenu`. Chaque `reprendre_oem` vérifie le processus vivant, le nœud, le canal, la génération, le démarrage, le RID et ses alias, l’unité, le DID, l’index, le vecteur, la destination, les pages et permissions, les tables et le témoignage continu sur le même lot et le BAR initial. Cette opération de contrôle ne programme rien.
6. Si la fermeture précède l’exposition, le rendu privé nécessite encore le contrôle de l’intervalle et de la non-publication. Après exposition possible, fermeture, révocation, perte d’autorité ou incertitude imposent la conservation. Le dépôt ne revient ni à l’annulation ni à un cycle antérieur. `retenu_oem` retrouve le PID et le nombre de pages du reçu revenu en conservation, même après disparition du processus. Les tables restent comptées dans le domaine. Aucune libération au seul motif qu’un handle disparaît.

## Qualification hôte

Par ISA, 41 tests de réservation et de retrait, dont un scénario paramétré sur 17 cas pour chacune des deux familles. Le banc compile le texte de `natif.rs` et le module du dépôt, en remplaçant les seize conditions de cible du dépôt pour l’essai. Les sondes négatives vérifient notamment l’insuffisance de Publication seule (E0277), le double déplacement (E0382) et le double emprunt mutable (E0499).

| Cas | Observation |
|---|---|
| Publication puis deux reprises | Cinq contrôles d’intervalle, adresses de l’autorité, du lot, du témoin et des deux listes stables. Toutes les adresses de cadres et tables sont comparées. Le banc reprend le mutex non réentrant entre appels. Aucune nouvelle commande lors des reprises. |
| Accès concurrent | Un second thread Darwin partage le même dépôt. Il tente la reprise après extraction, avant UNITES, puis ferme dans une variante. L’ordre est imposé. Aucun essai de course SMP générale. |
| Fermeture intercalée, à la restitution du reçu, sortie, remplacement du processus ou révocation | Refus ou conservation. Le signal de mort et la table sont simulés. Le contrôle final retrouve le titulaire initial. |
| Origine absente, perte même réparée, annulation incertaine, WAIT manquant, dernière table, route, époque ou incarnation altérée | Conservation du lot, seconde clôture et ancienne annulation refusées, aucune nouvelle admission dépendante. Le témoin de rupture RAM est un compteur monotone contrôlé par le test. |
| Branche historique | Aucun rattachement. Les scénarios antérieurs de retrait immédiat et de retrait programmé sans trafic restent dans la suite. |

TGP détient 258 pages et cinq cadres de tables, ALX 259 et cinq. Avec les dix cadres de la fixture hors lot, les comptes (alloués, rendus) restent respectivement (273, 0) et (274, 0) après exposition. La seule fermeture privée certaine aboutit à (10, 263) et (10, 264). Les valeurs 48 et 80 désignent des positions successives de la file d’invalidation représentée, sans valeur d’acquittement matériel. L’absence du premier WAIT laisse 48 seul. Le voisin garde son témoin, sa traduction et sa route.

Par ISA, 51 tests VT-d et 55 tests Ethernet réussis, deux cas privés exclus de cette dernière suite et contrôlés séparément. 40 refus Dynabook, 30 MSI et veto GM107 conservés. Neuf verrous contrôlés, seul NovaKernel révisé. Registre de 48 sélecteurs inchangé.

## Réception des produits

| Produit / Product | SHA-256 brut / raw (12) | RW · RX · R · RW | Entrée / Entry |
|---|---|---|---|
| arm | `8d01077ec6dd` | 0 · 0 · 77 · 0 | = |
| x86 | `9332d114807e` | 0 · 821306 · 3997821 · 957 | ≠ |
| q35 | `eba3f771f7d2` | 0 · 1246485 · 3951874 · 383 | ≠ |
| photo-decodeurs | `6b8d9db2ad84` | 0 · 1281633 · 1407684 · 1047 | ≠ |
| live-admission-a8 | `1e18117f2390` | 0 · 1165029 · 694642 · 529 | ≠ |
| modele.elf | `4ef78eff481a` | RX · R · RW = 0 · 0 · 0 | = |

Nombre d’octets différents à indice égal par PT_LOAD, longueur excédentaire incluse. Ni normalisation ni hypothèse d’équivalence. Le détail des segments, tailles, adresses et permissions est dans `segments.json` de l’archive. Les témoins et candidats proviennent du même chemin de compilation successif. Sur Arm, les 77 octets différents dans .rodata correspondent à 57 localisations de `kernel/src/sched/process/ipc/mod.rs` décalées de 84 lignes, à texte source et colonne identiques. Le code RX et l’entrée concordent. Les diagnostics passifs sont compilés et analysés uniquement. Sur x86, la représentation du reçu change. Les déplacements et différences dans les segments ne permettent pas une équivalence générale.

Darwin ARM64, macOS 27.2.1, rustc 1.99.1. L’alerte `rust-objcopy` SIGABRT du dépouillement des scripts de construction hôtes réapparaît six fois par construction générale et deux fois pour NET4. Les cinq passes explicites `llvm-objcopy` de chaque construction générale aboutissent. L’alerte n’explique pas les écarts par elle-même.

### Incidents traités

* L’auto-revue a refusé la reconstruction de deux sources depuis HEAD pour éliminer les écarts de formatage. Aucune réécriture de ce type. Seuls les 14 blocs dont le formatage rustfmt a été reproduit séparément ont été retirés par correctif vérifié.
* Le premier contrôle de route comptait l’altération de l’IRTE injectée par le banc parmi les dépôts du noyau. La régression exige exactement l’événement supplémentaire (1, 96, 0) avant reprise, puis aucun dépôt. Le premier échec est archivé. Le Pid privé de la façade hôte a aussi été aligné sur la visibilité du fournisseur pour compiler avec avertissements interdits.
* Les reçus d’assemblage transportent des champs historiques de l’intégrateur. Le lecteur compare explicitement les neuf empreintes de verrous et les projections, en distinguant ces métadonnées des révisions de fournisseur. Les deux reçus complets sont conservés.

## Invités et portée

[Mesures invitées](invites.json) · [Bilans NET4](net4.json)

* Les deux noyaux NET4 ont leur propre ELF et leur propre acteur. Sur Arm, les 78 octets de .rodata différents correspondent à 58 localisations de `ipc/mod.rs` (57 décalées de 84 lignes, une de deux). Sur x86, les écarts par segment sont 0, 1 069 308, 4 238 095 et 672 octets. Les acteurs sont identiques au témoin NET4 de `f981d6c75283b33f1fdae0686b705f4e4ecc2178` et incorporés une fois. Le premier lecteur de comparaison cherchait le chemin historique `net4-produits` après validation des deux journaux. La reprise utilise `produits`, vérifie les empreintes des deux jeux et ne redémarre aucun de ces invités.
* NET4 Q35 Ring 3 et ArmVirt/GICv2 EL0 exercent les processus, PORTAL, les notifications et le dépôt de laboratoire. Par ISA, 8 lots inhibés, 10 actifs, 27 refus, 4 104 TX engagés dont 4 100 soldés et 4 044 RX dont 4 040 soldés. Les quatre dettes par sens sont conservées. Les 10 lots actifs totalisent 1 557 pages rendues et 1 038 retenues. Les lecteurs rapprochent les échanges Ethernet, IPv4/IPv6, DHCP, DNS, UDP et TCP et refusent les 793 mutations NET4 et les 24 altérations du bilan de lot. Les altérations de traces sont des essais hors ligne.
* 82574L émulé Q35, profils `multi-msi`, `multi-msix`, `multi-reprise` et `multi-neuf` avec deux retraits de huit cadres par profil et aucun prêt restant. `retard` conserve le TX sans collecte et le RX offert, sans réadmission. Dans `novaOS/tests/vtd_natif/banc.py`, les cinq profils utilisent `sata=off` et `virtio-blk-pci,addr=06.0,drive=interne,disable-modern=on,romfile=` pour le canari `sata.raw`. Aucune lecture autonome SATA/AHCI ou NVMe rejouée. Les preuves PCIe 2 restent historiques.
* Les deux noyaux ordinaires exécutent `smp-test` avec un seul vCPU et 1 000 tours IPC chacun. Les neuf démarrages à 384 Mio couvrent le changement de disposition x86 et les binaires modifiés. Les magasins inactifs ont été contrôlés avant et après chaque démarrage, les copies retirées et le verrou libéré. Aucun essai de charge, de contention SMP générale ou de pression mémoire. Les points 4, 16, 32, 64 et 128 Gio sont omis car aucune traduction nouvelle, géométrie d’anneau ou politique d’allocation dépendant de la RAM invitée n’est introduite. Aucun menu physique, UTM ou profil supplémentaire. La nouvelle détention n’a aucun appelant invité.

## Limites de clôture

| Reste à établir | Dépendance et preuve attendue |
|---|---|
| Garde initiale et continue, titre actif, origines liées | Un fournisseur légitime doit établir les intervalles réels, la correspondance authentifiée 16/32 octets et les droits sur la plateforme et le démarrage effectifs. Les refus Dynabook et MSI demeurent distincts. |
| Programmation sous détention persistante | Le contrôle entre appels ne prête aucun port. Le raccord des ressources admises au vrai transport MAC/PHY et au pilote isolé reste absent. Les anciens cycles supervisés restent limités à leurs emprunts. |
| Armement, prêts, notifications et fin après activité | Droit distinct à arbitrer, appels et observations OEM à raccorder. Il faudra rapprocher les dettes TX et RX, neutraliser les sources, synchroniser les handlers et démontrer le drainage DMA et IRQ avant restitution. NET4 ne fournit aucune de ces observations physiques. |
| Qualification physique | Aucune autorisation. Réserve MSI 3/4, décès entre consommation TX et DD, ancienne opération DMA/IRQ après scellement toujours ouverts. A8 fermé, v0.25.0 ouverte, mandat 3 non engagé. |

Les ELF, journaux et reçus privés sont conservés dans `OS-archives/v025-detention-1211` pour identifier et relire cette livraison. Les conserver jusqu’à vérification indépendante d’une copie restaurable ou décision de remplacement de la preuve. Aucune image disque de campagne conservée.
