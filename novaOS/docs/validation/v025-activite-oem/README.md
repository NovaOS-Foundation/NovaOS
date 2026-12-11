# NovaOS v0.25.0 — Activité sous détention OEM persistante

11 décembre 2026 · [English](README.en.md) · [Recette](reproduire.md) · [Soldes](resultats.json)

**Le cycle actif est exécuté sur les deux hôtes Darwin pour TGP et ALX.** Un seul lot traverse la réservation, le dépôt, la publication, la programmation, les deux engagements, leurs fins indépendantes et le retrait. Le contrôleur et le titulaire sont représentés. La branche ne possède aucun fournisseur d'autorité sur PC ou dans un invité.

## Ce qui a changé

Le [retrait précédent](../v025-fin-detention/README.md) exige l'absence historique d'activité. La nouvelle branche est choisie par le superviseur via `Detention::avec_activite` avant la publication. Le contrat privé scellé `ActivitePersistante` exige séparément le droit d'armer le modèle et une garde continue hors verrou. Il n'hérite ni de `FinProgrammee` ni de `FinPersistante`. Le nouveau point d'entrée `depot_prive::activite_oem` suit `conduire_oem`, sans sélecteur public.

```text
Dépôt noyau → reçu → Detention (clé, régie, lot, témoin, plan, Flux)
                       ├── Port pris conservé par la régie
                       └── Journal TX / RX et observations privilégiées
UNITES → domaine → pages et traductions, route, FileRetrait
```

Le dépôt reste occupé pendant l'extraction exclusive du reçu. L'ordonnanceur relâche sa garde avant la prise de UNITES. Sous UNITES, les points de contrôle de l'ordonnanceur sont courts. Le fournisseur ne réentre pas et n'attend aucun IPC. Chaque retour au dépôt conserve les mêmes objets. La vérification d'alias n'admet ici que le singleton exact avant toute construction de tableau. La clôture passe par le même dépôt, même si le titulaire représenté disparaît.

* Le noyau revalide l'origine, la cible, le titre, le BAR, les cartes, l'époque, le DID, l'index, la destination et le port pris. Le port NovaDrivers fournit les dix mots. Le noyau contrôle le plan et ses relectures, y compris l'image chargée ALX. Les bases réellement déposées alimentent l'oracle NovaDrivers.
* L'installation du journal consomme le droit avant le premier effet d'activation possible. L'échec suivant cet effet conserve le lot. Une fermeture antérieure empêche l'armement. Aucun retour à l'annulation privée ou à un retrait sans activité, même après solde.
* La limite d'implémentation du profil est **une paire par incarnation**, une trame de 64 octets par sens, rang 1, index 0. Un nouveau dépôt est refusé. Les 256 cases de chaque anneau existent. Les contrôles couvrent aussi les cases vierges et la fin de la page RFD. Le pas RFD ALX est de 8 octets, les TPD, RRD et descripteurs TGP font 16 octets. L'extension du volume exigerait un suivi par tour et une nouvelle qualification.
* `reservation_activite.rs` raccorde `Nic` de NovaDrivers aux pages du domaine via `MemoireNic`. Hors de l'appel au dépôt, le bus du banc parcourt les quatre niveaux de traduction représentés et vérifie les permissions. Il n'utilise pas une seconde copie des anneaux. Deux trames différentes sont vérifiées octet par octet. La carte RAM modifie les cases, les indices et les causes. L'avis est représenté. Il n'y a ni réveil IPC OEM, ni interruption physique, ni MSI OEM observée.
* Le noyau rapproche cible, cause, rang et progression. Il relit les cases et les tampons lors de la récolte, du solde et du retrait. Le pilote décode séparément l'IRQ, DD Intel ou le consommateur ALX et le retour RX. L'avis seul, une répétition et une incarnation étrangère ne rendent rien. L'ordre des événements est imposé par le banc.
* Le retrait déplace une fois le même Port hors de la régie, passe par `port_oem::retrait::terminer(actif=true)` avec la vraie `FileRetrait` du registre, contrôle le gel, le repos actif, les pointeurs, les deux purges autour de l'invalidation IRQ, le retrait DMA, les sources et les prêts. Le dernier contrôle `Retrait(Rendre)` sérialise la décision. Le rangement en échec conserve le Port dans la régie de secours. Aucun rendu par destructeur.

## Résultats sur hôte

Chaque ISA exécute 44 tests du banc de réservation. Dans le test actif, **35 cas par famille** comprennent trois rendus et 32 conservations. Les cas de fermeture déjà signalée peuvent répondre `Refus` car le dépôt a déjà enregistré la conservation. Le lecteur vérifie l'issue, les rangs, le journal, les avis, le transfert du Port, les purges, les commandes, les soldes et le voisin pour chaque ligne. Le lecteur refuse 48 altérations de traces et six substitutions de fournisseur, toutes effectuées en mémoire. Le reçu NovaNet identifie notamment la nouvelle révision NovaDrivers malgré le verrou NovaNet inchangé.

| Situation | TX déposé, terminé, soldé | RX déposé, terminé, soldé | Décision |
|---|---|---|---|
| Deux engagements | 1, 0, 0 | 1, 0, 0 | Aucun rendu |
| TX en premier | 1, 1, 1 | 1, 0, 0 | Prêt RX ouvert |
| RX en premier | 1, 0, 0 | 1, 1, 1 | Crédit TX engagé |
| Deux soldes, fin certaine | 1, 1, 1 | 1, 1, 1 | Rendu unique |
| Fermeture avant décision, même après les WAIT | 1, 1, 1 | 1, 1, 1 | Conservation intégrale |

Le nominal rend 258 pages TGP ou 259 pages ALX et cinq pages de tables, soit 263 ou 264 au total. DID 1, index IRQ 6, vecteur 0x56 et destination 1 restent réservés jusqu'à la décision. Les positions successives de la file sont 48 et 80 à la publication, puis 112, 160 et 208 au retrait. Les WAIT et relectures sont représentés. L'absence d'un acquittement ou une relecture discordante aux étapes 3 à 5 laisse zéro page rendue. L'autre domaine reste intact. Le second retrait et la réadmission sur le lot conservé sont refusés.

La disparition du titulaire est injectée dans une table hôte. Un second thread tente un accès au dépôt selon un ordre imposé. Les deux ordres fermeture/décision sont testés, sans preuve générale de concurrence SMP. La garde et son historique proviennent d'un témoin de laboratoire. Une rupture suivie d'un retour apparent à l'état initial reste bloquante.

## Provenance et régression

* NovaOS mesuré `c214cb984c0bcd4fb404ae962bc4a1f9e618ee8b`, NovaKernel `baefdd93792ba07eea714bb2304108d848779c3c`, NovaDrivers `08cd874e0e1d09a7bddf27edc492485c585638a8`, NovaNet `2ec802c3eac30bafda509eaa32a383b2714567de`. Deux verrous revus et sept inchangés. Les sources du noyau et de NovaDrivers sont celles de leurs fournisseurs.
* La généralisation du bus de test dans NovaDrivers `08cd874` a rendu deux appels de `partage.rs` incompatibles sur l'assemblage `42d4d6f3` (E0277). L'inférence générique choisissait `RefMut<Bus>`. `c214cb98` passe explicitement le bus emprunté. Le lecteur exige le passage des tests historiques de restitution courte et de réemploi sur les deux ISA. L'échec initial et les premiers ELF NET4 sont conservés séparément.
* Par ISA, 51 tests VT-d, 55 tests Ethernet réussis et deux ignorés par la suite générale, puis contrôle ciblé de prise sous remise et rejeu privé DMAR. Le test des décodeurs observés sur rapports passifs n'a pas été rejoué. Les deux chaînes de succession des verrous sont testées hors ligne. Les 48 sélecteurs, 40 refus Dynabook, 30 refus MSI et veto GM107 sont maintenus.

## Réception des produits

Comparaison au témoin NovaOS `0462ab34f8d3cf3ef20a582be66231035193da31` et noyau `533c37957637728fee44bfb08afa91b86f1e2201` aux mêmes chemins. [Empreintes complètes](produits.json). Architecture, entrée, disposition et permissions des segments chargés inchangées. Le code chargé est identique octet par octet. Les seuls écarts chargés sont des localisations en lecture seule. Les enregistrements visent le même texte source, décalé de 12 lignes dans `ipc/mod.rs` et de 498 dans `physical_dma/natif.rs`. Un diagnostic peut donc afficher un autre numéro de ligne. Aucune équivalence universelle n'est revendiquée.

| Produit | SHA-256 brut, préfixe | Octets différents en lecture seule | Localisations IPC + DMA | Portée |
|---|---|---:|---:|---|
| arm | `36cbe68b9ae7` | 60 | 57 + 0 | smp-test |
| x86 | `0ea16081b089` | 72 | 62 + 3 | smp-test |
| q35 | `d86dadd77102` | 139 | 63 + 36 | 82574L |
| live-admission-a8 | `0ffe0febd4c4` | 72 | 62 + 3 | Compilation et analyse |
| photo-decodeurs | `e4e8a50ab6ed` | 72 | 62 + 3 | Compilation et analyse |
| modele.elf | `4ef78eff481a` | 0 | 0 + 0 | Fichier identique, aucune exécution déduite |

Les avertissements `rust-objcopy` SIGABRT pendant le dépouillement automatique sont conservés. Les compilations ont abouti et les passes explicites `llvm-objcopy` ont produit les dérivés vérifiés. Aucune attribution des écarts à cet avertissement. Les cinq empreintes NET4 du premier assemblage et du candidat corrigé concordent. Les mesures invitées sont attribuées au second uniquement.

## Exécutions invitées ciblées

* [NET4](net4.json) utilise des ELF distincts. Q35 Ring 3 charge `af43a7c8cd2a…` issu de `50f021033815…` et ArmVirt/GICv2 EL0 charge `af188b7a4d4e…`. Les écarts chargés sont respectivement 0/0/72/0 et 0/0/60/0, avec les mêmes catégories que les noyaux ordinaires. Les acteurs sont identiques aux témoins et incorporés une fois. Par ISA, huit lots inhibés, dix actifs et 27 refus. Les processus, PORTAL et notifications de ce profil RAM sont exécutés. Sur 4 104 TX et 4 044 RX, 4 100 et 4 040 sont soldés. Les quatre dettes par sens restent comptées. Chaque lecteur d'avis dénombre 8 140 récoltes, 37 purges et 12 doublons.
* Le 82574L émulé Q35 réalise deux retraits de huit cadres sans prêt restant dans chacun des profils `multi-msi`, `multi-msix`, `multi-reprise` et `multi-neuf`. Dans `retard`, TX sans collecte, RX offert sans livraison, attente purgée et aucune réadmission. Le canari `sata.raw` relève de VirtIO-blk, avec `sata=off` et `virtio-blk-pci,addr=06.0,drive=interne,disable-modern=on,romfile=` dans `novaOS/tests/vtd_natif/banc.py`. Les lectures NVMe et AHCI restent celles du lot PCIe 2. Aucune nouvelle qualification de la suite longue.
* Les deux noyaux ordinaires exécutent `smp-test` à un vCPU et 1 000 tours chacun. Les [neuf démarrages](invites.json) à 384 Mio ciblent les produits reconstruits et les scénarios de régression retenus. Ils ne sollicitent pas le fournisseur OEM. Les contrôles avant et après démarrage portent sur les magasins inactifs, dont PK, KEK, db et dbx. Copies retirées et verrou libéré.
* Les tailles 4, 16, 32, 64 et 128 Gio sont omises. Aucune modification du placement des pages invitées, des conversions d'adresses ou du dimensionnement selon la RAM. Aucune conclusion de pression mémoire ou de concurrence SMP générale. Menu physique, UTM et autres profils non exécutés.

## Périmètre du banc et conservation

Les cinq contrôles de magasins [consignés](invites.json) regroupent neuf démarrages séquentiels. Les copies ont été retirées et les verrous libérés. Le noyau ordinaire x86 chargé est le dérivé `f62b19819730…`, le noyau 82574L le dérivé `a7d594fede89…`. Aucune image matérielle livrée. Les deux tests de la suite générale ignorés par défaut dépendent d'entrées privées. Le test DMAR a été exécuté séparément, le décodage photographique reste historique.

La première compilation de la sonde a détecté un conflit d'emprunt et un import manquant. Les essais intermédiaires 3 et 6 ont respectivement refusé des imports inutilisés et un fichier de test mal préparé. L'essai 7, puis l'assemblage verrouillé, ont passé les deux architectures. L'étape automatique de dépouillement a signalé six SIGABRT dans le journal général et deux dans NET4. La chaîne d'outils n'a pas été modifiée.

Construction sous OS-build, pic prévu de 10 Gio supplémentaires. Les trois répertoires de ce mandat occupent ensemble 5,97 Gio au dernier relevé invité. Plus de 309 Gio sont restés disponibles aux relevés. Un chantier actif avec un arbre par dépôt Foundation concerné. Inventaire local NovaOS, NovaKernel, NovaDrivers et NovaNet respectivement 2, 2, 2 et 1 branches, avec 1, 1, 1 et 0 références distantes hors HEAD en cache. Aucun contact GitHub. Les 11 arbres du dépôt historique OS restent séparés de cette qualification, sans opération sur les suspensions.

## Ce qui reste ouvert

| Fonction | Dépendance et preuve encore nécessaires |
|---|---|
| Garde et titre actif | Producteur réel depuis la première exposition, lien authentifié des identités 16/32 octets et garanties de plateforme D1–D5 ou M1–M5, chacune sur son propre démarrage. |
| Transport et activation sur PC | Autorité légitime, observations du contrôleur et code spécifique TGP ou ALX pour les moteurs, la liaison et le PHY. Le banc ne positionne aucun BME réel. |
| Pilote isolé OEM | Raccord au titulaire invité réel avec la même détention, livraison IPC et IRQ, contrôle des complétions et pertes. NET4 ne fournit pas cette preuve. |
| Retrait après trafic physique | Observation indépendante de l'arrêt, des agents, des pointeurs, des files, des causes et des invalidations sur la plateforme admise. La représentation RAM ne lève aucun refus. |

La réserve MSI 3/4, le décès entre consommation TX et DD et l'ancienne opération DMA ou IRQ achevée après scellement restent ouverts. A8 fermé, v0.25.0 ouverte. Aucun mandat physique 3 engagé.

Archive privée `OS-archives/v025-activite-oem-1211`. Les ELF exacts du candidat, du témoin et du contre-exemple de construction sont conservés pour la réception et la reproduction, jusqu'à validation d'une preuve de remplacement et contrôle des dépendances. Aucune image de VM archivée.
