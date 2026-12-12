# v0.25.0 · Lien cuivre automatique sur le trajet OEM RAM

**12 décembre 2026. TGP/I219 et ALX/E2400 ont chacune échangé à 10, 100 et 1 000 Mbit/s en duplex intégral dans le modèle Q35.** Le mode changé, même sans signal de coupure, exige de rendre le premier lot avant de créer le second. Le droit de reconfigurer un bail OEM en activité reste absent. Aucun débit utile mesuré.

[English](README.en.md) · [Recette et révisions](reproduire.md) · [Vérification hors ligne](verifier.py) · [Résultats et empreintes](resultats.json)

## Mesures par famille et par bail

Un seul couple noyau et acteur pour les 24 démarrages automatiques, Q35 TCG x86_64, 384 Mio, un processeur, sans carte réseau QEMU. Chaque ligne représente deux démarrages, un par famille. Les colonnes de vitesse indiquent le mode effectivement armé en Mbit/s. Le nom de cas porte le préfixe `auto-` et le suffixe de famille.

| Cas | Annonces du partenaire, mots 5 / 10 | TGP | ALX | Baux |
|---|---|---:|---:|---|
| `dix` | 0x4041 / 0 | 10 | 10 | A |
| `cent` | 0x4141 / 0 | 100 | 100 | A |
| `mille` | 0x4141 / 0x3800 | 1 000 | 1 000 | A |
| `descente` | 0x4141 / 0x3800 → 0 | 1 000 → 100 | 1 000 → 100 | A → B |
| `remontee` | 0x4141 / 0 → 0x3800 | 100 → 1 000 | 100 → 1 000 | A → B |
| `changement` | 0x4141 / 0x3800 → 0 | 1 000 → 100 | 1 000 → 100 | A → B |
| `breve` | 0x4041 / 0 | 10 | 10 | A |
| `due` | 0x4141 / 0 | 100 | 100 | A* |
| `vide` | 0x4001 / 0 | — | — | A! |
| `perime` | 0x4141 / 0 | — | — | A! |
| `relecture` | 0x4141 / 0 | — | — | A! |
| `resolution` | 0x4141 / 0x3800 | — | — | A! |

- A est le PID 1, canal `4611686018427387905`, incarnation et époque de domaine 1. B est le PID 4, canal `4611686018427387907`, incarnation et époque 2. Ces identités valent dans chaque démarrage. Pour A → B, même unité RAM `0x13f41000`, même famille, DID 1 et index 6. Les premiers cadres passent de `0x13eaa000` à `0x13eab000`. La file conserve sa tête et ses invalidations progressent de 5 à 10. Ancien titre et avis refusés, réception vide. Les autres lignes ne sont pas des transitions entre démarrages.
- A ou B sans marque désigne un rendu unique, zéro page, table ou route résiduelle. A* conserve la dette RX. A! conserve sans armement après exposition des ressources. Dans chaque cas de conservation, 258 pages TGP ou 259 ALX, cinq tables, contexte et route restent comptabilisés. Nouvelle admission refusée. Le voisin RAM reste intact.
- Chaque famille a 15 baux, dix rendus, quatre refus avant armement et une conservation après activité. Par famille, 21 engagements et 21 soldes TX, 21 prêts et 20 soldes RX. Sur les deux familles, 82 avis reçus et 20 réveils contrôlés. Les avis n'ont libéré aucun prêt.

## Chemin exécuté

Le superviseur de `ethernet-oem-auto-ram` choisit avant le Child les stimuli de [lien_oem.rs](../../../tests/vtd_natif/lien_oem.rs). Le superviseur refuse les noms du profil fixe, les noms inconnus et toute succession non admise avant la création du titulaire. Trois sélections nominales partagent le même numéro de dialogue. Le partenaire fournit annonces et résolution représentée. Le mode retenu vient du calcul cuivre existant et de sa confrontation à cette résolution. La décision « Vitesses Ethernet » reste attachée à la révision documentaire indiquée dans la recette.

1. NovaKernel vérifie Child, capacité SEND et génération. Le pilote Ring 3 de NovaDrivers ouvre le Port. L'opération PORTAL 5 programme et relit les anneaux du même lot. La détention retient treize mots et l'époque de la source. Le pilote reçoit la copie de 128 octets. L'identité synthétique est `1234a5bc` ou `3456789b`. Il n'existe aucun titre PC issu de cette observation.
2. Dans `phy.rs`, `Instantane::automatique` exige le premier BMSR positif, les capacités locales constantes `01e1/0200`, le support cuivre de ce profil et les champs autorisés. `interpreter` et `accord_cuivre` confrontent l'accord à STATUS TGP (03, 43, 83) ou au mot 17 ALX (2800, 6800, a800), en hexadécimal. Identité relue et dernière lecture BMSR obligatoires. Un demi-duplex prioritaire ne se transforme pas en plein duplex plus lent. La bibliothèque générale garde ses résolutions 10/100 en demi-duplex. Aucun mode supérieur à 1 Gbit/s dans cette variante.
3. `Port::sonder_automatique` et le courtier calculent chacun l'accord. L'opération 6 compare proposition, duplex et époque à l'original du courtier, après rééchantillonnage. `registres::preparation_mac` dépose puis relit sans activer. TGP conserve SWFLAG, IMS masqué et RX/TX fermés. Mots `5008=8000`, `100=04000000`, `400=400f8` aux trois vitesses. ALX conserve le contrôle distinct de l'image chargée, files, DMA et moteurs fermés et INTx masqué. À `1480`, masque `0630fcef`, `101ce0` pour 10/100 et `201ce0` pour 1 000. Le MAC seul ne distingue donc pas 10 de 100.
4. Après copie de la réponse, validation sérialisée de l'autorité, du titulaire, de la fermeture, du lot, des treize mots, de l'époque et du MAC avant consommation unique. Une seconde proposition échoue. Pas d'attente IPC sous UNITES. Le [lecteur indépendant](../../../tests/vtd_natif/lire_auto_oem.py) recalcule les priorités en Python et rapproche l'original, la proposition reçue au PORTAL, les accès et les observations. Il ne dispose pas d'une capture physique ni d'une seconde copie brute de la mémoire utilisateur.
5. Le même Port utilise les pages du bail. Le pair RAM compare les requêtes IPv4/ICMP NovaNet et le destinataire Ring 3 vérifie les réponses. Rang 1, TX utile 47 complété de 13 zéros, RX 60. Rang 2, 157 octets dans chaque sens, sans arrondi. Bornes, octets voisins, empreintes, cases, rangs, avis et soldes sont rapprochés. TX soldé avant RX au rang 1, ordre inverse au rang 2. Un seul encours par sens. L'injection de perte au troisième dépôt utilise une proposition valide sans créer artificiellement une dette locale. Le pilote vérifie son propre retrait puis le courtier contrôle le rendu et refuse le second.

## Limites de reprise et refus

`descente` et `remontee` montrent BMSR `0/0/0`, puis `0/24/24`. L'époque de la source passe à 3. Dans `changement`, BMSR reste à `24/24/24`, le nouveau mode suffit pour fermer, époque 2. Aucun de ces parcours ne reconfigure le bail A sur place. `breve` consomme la perte mémorisée à la première lecture, les suivantes sont positives. Sans trace dans les observations accessibles, une coupure invisible reste indiscernable. Le stimulus est ordonné par le banc.

`due` impose la perte au contrôle de RECEIVE bloqué. TX est soldé, RX reste dû, l'attente est annulée, les avis sont purgés et le lot conservé. `vide` n'a aucune intersection. `resolution` oppose une résolution à 100 à un accord à 1 000. Le pilote refuse ces deux observations et signale l'absence d'accord. Le courtier refuse depuis sa propre lecture. `perime` soumet une époque ancienne et `relecture` altère le premier dépôt MAC. Aucun ne conduit à un armement.

## Réception et portée

- 24 démarrages automatiques et 36 du profil de référence à 1 Gbit/s intégral. Pour la référence, 38 baux, huit rendus et trente conservations attendues, dont le 100 cohérent toujours refusé sur les deux familles. L'édition automatique a sa propre sélection explicite. Sur les traces automatiques mesurées, le lecteur rejette 5 280 altérations chronologiques et 10 532 mutations de champs. Les quatre archives antérieures ont fourni 78 verdicts de comparaison pour les lecteurs.
- NET4 fixe et NET4SVC1 ont chacun démarré sur Q35 Ring 3 et ArmVirt/GICv2 EL0, un processeur, 384 Mio. Pour chaque série, 8 140 récoltes, dix réveils et 37 purges. Les deux ports logiques du service gardent leur renégociation sur place, dont 100 000 → 2 500 → 100 000 Mbit/s, et les sept modes. Le client lit 100 000 000 000 bit/s sur l'échange privé. Aucun de ces modes supérieurs au gigabit n'est attribué au matériel OEM.
- Darwin ARM64 et Rosetta x86_64, par ISA, 7 tests OEM automatiques, 3 OEM fixes, 4 NET4 fixes, 6 multidébits, 10 de renégociation, deux suites de 3 tests de service. L'extrait de dialogue impose la phase consommée, avec six transitions contrôlées et refus du 100 dans le profil fixe. Le trajet complet est mesuré dans l'invité. 67 tests communs ordinaires, puis les deux cas réservés aux pièces privées, par ISA. 9 + 5 contrôles ABI, 48 sélecteurs, six combinaisons de profil refusées et trois tests de filiation réussis.
- Deux démarrages hybrides Q35. Chacun utilise le noyau courant et son acteur historique épinglé, trois lectures autonomes de 512 octets par le noyau, dont la dernière après la borne de retrait. NVMe puis AHCI émulés, veto QMP, zéro écriture ou FLUSH supplémentaire, rendu certain dans ces deux témoins. Les baux réseau RAM et stockage restent distincts. Ailleurs, le disque de démarrage ou le canari VirtIO-blk ne qualifie aucun de ces deux contrôleurs.
- Cinq témoins Q35 avec le 82574L émulé, `multi-msi`, `multi-msix`, `multi-reprise`, `multi-neuf` et `retard`. Le dernier exerce la purge d'une attente avec dette. Ils restent distincts des causes TGP et ALX du modèle.

## Défaut, régressions et incidents

Dans la première variante automatique, `Port::preter_rx` vérifiait le bail et l'état du port, puis réservait une case alors que le lien restait coupé. Le test `aucune_dette_avant_accord_ni_reouverture_apres_perte` a reproduit la création indue du rang 1, index 0, sur les deux ISA. La forme historique du contrôle remonte à NovaDrivers `87ea0d44b6990e91a08cc255df1fe99f1bb81084`. La reproduction concerne la variante en développement. Dans cette seule variante, `accord_ram` exige maintenant le même accord actif pour TX et RX avant de créer la dette. Les journaux avant et après correction sont conservés dans `pilote/avant` et `pilote/valide`.

Les premiers essais de développement ont relevé une accolade excédentaire, une dépendance absente de l'extrait de dialogue, une mutation de doublon qui laissait le texte identique et une erreur de guillemets. Ces défauts ont été corrigés avant réception. La première invocation de `test_implantation_retrait.py` manquait les quatre arguments ELF et s'est arrêtée avant les tests. La recette corrigée vérifie deux implantations, puis dix cas du lecteur Q35. L'acteur courant ne correspondait pas à l'empreinte imposée par le banc hybride. Ce contrôle a précédé tout démarrage hybride. Les deux témoins ont conservé l'acteur historique prévu.

La suppression auxiliaire des symboles par `rust-objcopy` a émis SIGABRT, bibliothèque `@rpath/libLLVM.dylib` introuvable. Les compilations brutes ont abouti. Les dérivés nécessaires au chargement sont issus d'une passe explicite distincte de `llvm-objcopy` et identifiés séparément. Aucune attribution des écarts à cet avertissement ou à LLVM.

## Exécutables et portée des rejeux

Sur 24 comparaisons avec la réception [NET4SVC1](../v025-renegociation/README.md), seul `82574-candidat.elf` est identique. Le Q35 qui l'embarque a changé. [Le relevé](resultats.json) distingue noyaux, acteurs, chargeables et témoins. Les entrées et chemins des compilations ont été fixés pour ce lot. Les différences avec le lot antérieur restent qualifiées uniquement dans les scénarios exécutés.

| Produits | Localisation et traitement |
|---|---|
| OEM automatique et fixe | Code et données modifiés. Entrée précédente du fixe `0xffffffff800bea00`, automatique `0xffffffff800d5c10`, fixe actuel `0xffffffff800bead0`. Pas de comparaison interne à bornes égales. Les deux couples ont été exécutés. |
| NET4SVC1 et NET4 fixe | Données en lecture seule différentes, dont 55 et 34 octets respectivement dans les acteurs de chaque ISA. Au-delà des ELF incorporés, les noyaux diffèrent encore de 398 et 399 octets pour le service, 390 et 391 pour le fixe, dans l'ordre Arm et Q35. Quatre parcours rejoués. |
| Arm, x86, Q35, live-admission-a8, photo-decodeurs et leurs dérivés | Entrées et segments exécutables identiques. Les écarts chargés sont contenus dans les ELF incorporés, respectivement 8 sur 29, 16 sur 30, 16 sur 34, 17 sur 32 et 17 sur 32. Q35 exercé avec le 82574L. Les autres produits restent en compilation et analyse. |
| `modele.elf` | Code et données différents. Compilation et comparaison seules. |

Les 71 démarrages à 384 Mio couvrent les échanges, le changement de bail et les régressions touchées. La géométrie des anneaux, la profondeur des prêts et le dimensionnement mémoire sont inchangés. Les points 4, 16, 32, 64 et 128 Gio, les séries de 257 et 513 trames, le menu complet, UTM et les essais physiques ne sont pas rejoués. Les preuves de [prise fermée](../v025-prise-fermee/README.md), de [lien initial](../v025-lien-oem/README.md) et de [perte en activité](../v025-perte-active/README.md) gardent leurs propres révisions.

Le processus, ses capacités, PORTAL, RECEIVE et les cadres sont réels dans l'invité. Le cuivre, le contrôleur, la garde, les routes et acquittements OEM sont représentés. Autorité de démarrage authentifiée, maîtrise des agents et drainage des deux PC restent sans preuve. Réserves ouvertes sur MSI 3/4, le décès entre consommation TX et DD, les opérations DMA ou IRQ antérieures après scellement et la réaffirmation d'un même bit de cause indiscernable à la relecture. Les 40 refus Dynabook et 30 MSI, le veto GM107 et le gel `33bfa7c6` demeurent. A8 fermé, v0.25.0 ouverte, mandat physique 3 non engagé.

## Clôture du banc

- 69 démarrages Q35 et deux ArmVirt/GICv2, séquentiels sous verrou. Empreintes des originaux inchangées, PK, KEK, db et dbx vérifiés avant et après chaque démarrage, copies inactives retirées et banc libéré. La campagne et les trois travaux parallèles partagent la même fenêtre. Environ 43 minutes sur 180 à la rédaction, dont environ 13, 15 et 13 minutes simultanées pour le pilote, le courtier et les preuves.
- Archive privée `OS-archives/v025-auto-oem-1212`. Avant retrait, 868 fichiers relus, empreinte SHA-256 de `MANIFESTE-AVANT` `eb21f91694b9fe5d29cd3aa617134fea18682e58dc7f6fc546b9e25812d5249c`. Les produits exacts, lecteurs et contre-exemples servent à la réception. Réexaminer leur besoin lors d'un remplacement vérifié. Les 85 fichiers d'image temporaires ne sont pas archivés. Contrôle de 337 QCOW, 933 liens et 272 482 configurations ou recettes de proximité de 1 Mio au plus. Aucun consommateur identifié. Cible privée de 3,99 Gio retirée.
- Espace disponible relevé de 282,52 à 277,23 Gio après retrait, minimum mesuré 273,37 Gio, réserve 30 Gio. OS-build à 4,38 Gio avant et après. Les archives locales passent de 134,22 à 134,41 Gio. Ce total local dépasse déjà la cible initiale de 100 Gio d'archivage externe. Le contenu historique est préservé en attente de revue des dépendances et d'une restauration vérifiée. Aucune conclusion sur l'occupation du support externe. La variation globale du volume ne mesure pas la seule occupation du chantier.
- Un chantier Ethernet. Dans l'ordre NovaOS, NovaKernel, NovaDrivers et NovaNet, les branches locales passent de 9/5/5/3 à 11/6/6/3 et les arbres de travail de 8/4/4/2 à 10/5/5/2. Les quatre arbres supplémentaires des agents sont propres, environ 1,49 Gio. Les commits d'origine ont une filiation distincte des reprises locales. Conserver ces arbres et les précédents jusqu'au contrôle de publication et à la revue de récupération. Références de suivi locales 1/1/1/0, état GitHub non consulté. Ancien OS préservé avec ses 67 branches locales, 47 suivis et 11 arbres. Aucune publication ou fusion.
