# Retrait persistant après programmation des anneaux sans activité

11 décembre 2026 · [English](README.en.md) · [Recette](reproduire.md) · [Soldes](resultats.json) · [Invités](invites.json) · [ELF](produits.json)

**Retrait exécuté sur Darwin ARM64 et x86_64 sous Rosetta.** Le troisième appel peut rendre le lot publié au premier et programmé au deuxième. Il faut avoir choisi cette branche avant publication et conservé le même port, le même lot et la même autorité. Seul le banc fournit cette autorité et les observations de carte. Aucun armement, BME ouvert, prêt de trafic, émission ou accès physique.

## Entrées et contrat

| Dépôt | Entrée | Révision mesurée |
|---|---|---|
| NovaOS | `3d148269725a0c407801a06cce80e581d8ce1326` | `0462ab34f8d3cf3ef20a582be66231035193da31` |
| NovaKernel | `2d121dcda3b81e55fe573969e2e2aa922a904873` | `533c37957637728fee44bfb08afa91b86f1e2201` |
| NovaDrivers | `e166f119f2294446e3767ccb8ce14d7d8847be97` | inchangé |
| NovaNet | `2ec802c3eac30bafda509eaa32a383b2714567de` | inchangé |

Le témoin binaire exact provient de NovaOS `ddd85c890cac15b3358a59343728e9d5495f3c40`, avant la documentation d'entrée. Seul le verrou NovaKernel change parmi les neuf. Les suites de succession incluent des objets Git volontairement manquants.

```text
Domain.oem → Depot<RecuPrive> → Recu → Box<Detention<K,A>>
                                      ├─ K + Lot + Temoin + Proposition
                                      └─ Regie → Transport → Port
UNITES → domaine → FileRetrait → port_oem::retrait::terminer
Exposition → Retrait(Rendre) → Controle → rendre_apres_controle
```

Dans NovaKernel sous `novaOS/kernel/src`, voir `sched/process/ipc/mod.rs` et `hardware/physical_dma/{natif,port_oem}.rs`. Dans NovaOS, voir `novaOS/tests/vtd_natif/reservation{.py,_duree.rs,_ipc.rs,_cas.rs}`.

1. `Detention::avec_fin` exige le contrat privé scellé `FinPersistante`. Les branches de programmation simple, de retrait en un appel et de conservation terminale ne peuvent pas y rattacher un ancien reçu. Le profil de fin exige le type singleton `[u16; 1]`. La comparaison de la tranche complète au SID précède UNITES. Aucune troncature ou limite nouvelle pour d'autres profils.
2. `retirer_programme_oem` passe par `conduire_oem`. La garde de l'ordonnanceur vérifie le processus, son incarnation et son canal. Le dépôt reste occupé quand le reçu en sort. La garde est relâchée avant UNITES. Sous UNITES, les reprises de garde sont brèves et ne font aucune attente IPC. Le fournisseur ne réentre pas. Entre appels, le banc réacquiert UNITES et compare les listes de cadres et tables.
3. `sous_garde` et `operation_avec_fin` rapprochent titre, démarrage, BAR, alias, destination, route, traductions, permissions et plan. Le contrat exige une histoire continue, indépendante du solde terminal. Le banc garde le même témoin depuis l'origine et mémorise les ruptures et activités. Ce journal représente une obligation du futur fournisseur.
4. `extraire_port_pris` déplace une seule fois le port possédé. `terminer_port` réutilise la file du domaine et le terminateur commun. La garde historique encadre les vérifications de fin. Le banc garde le port même sur perte au rangement, avec un emplacement de secours dans la régie. Cette conservation ne donne aucun droit de reprise. Après retour local, les observations restent épinglées sans nouvelle prise PHY.
5. Les contrôles de repos, neutralisation, causes, purge, retraits IRQ/DMA, acquittements, pages et scellement précèdent la décision. Au passage de `Retrait(Rendre)` à `Controle`, la fermeture est sérialisée. Il ne reste aucun contrôle faillible entre cette décision et le rendu. Aucun rendu par destructeur.

## Résultats par architecture hôte

| Mesure | TGP | ALX |
|---|---:|---:|
| Scénarios de fin persistante | 35 | 37 |
| Une seule restitution | 2 | 2 |
| Aucun rendu | 33 | 35 |
| Cadres du lot et tables | 258 + 5 | 259 + 5 |
| Écritures 32 bits et relectures de programmation | 10 et 20 | 10 et 18 |

Les deux succès sont le cas nominal et la disparition imposée juste après la décision, avant restitution. Les lots rendent respectivement 263 ou 264 cadres une fois. Le jeton, les pages, les tables et les occupations de domaine et d'interruption sont retirés. Dans les autres cas, les mêmes cadres et occupations restent comptabilisés. Selon la borne, une route ou une traduction peut déjà être retirée. Aucune restauration de route. Le voisin reste intact. Un deuxième retrait, une reprise et le retrait historique sont refusés sans écriture ni rendu de plus.

* Les injections couvrent absence du droit, identité ancienne, appel étranger, plan ou dernière feuille discordants, indisponibilité du port, fermeture avant et pendant l'opération et au retour, histoire inconnue, rupture malgré état apparemment restauré, activité soldée, source ou cause restante, neutralisation manquante et fin incertaine après retour du port. TGP conserve le protocole SWFLAG. ALX garde INTx masqué et exige l'image chargée distincte, avec refus sur absence ou divergence.
* Les positions successives de la file représentée sont 48 et 80 pour la publication, puis 112, 160 et 208 au retrait. Pour chacun des trois derniers ordres, un WAIT manquant ou une relecture contraire conserve le lot. La position publiée seule ne prouve aucun acquittement. Le contrôle final examine encore le solde initial avant décision.
* Un thread hôte distinct tente de reprendre le reçu déjà sorti. L'ordre est imposé, avec et sans fermeture. Le processus et l'ordonnanceur OEM sont représentés. Cette chronologie ne constitue pas un essai SMP général.
* 43 tests de réservation dont la série paramétrée, 51 tests VT-d, 55 tests Ethernet et deux cas privés exécutés séparément. La façade hôte adapte 18 conditions de cible du dépôt. Les 17 cas de détention par famille et les 21/23 de programmation sont rapprochés des résultats antérieurs. La sonde négative `sans_fin` a correctement échoué avec E0277. Sa première attente E0599 était erronée. Le lecteur corrigé vérifie aussi le nom du contrat manquant. Les 32 mutations hors ligne ont été refusées, dont un double rendu et une restitution après WAIT absent.

## Réception des produits

Les chemins de construction sont ceux du témoin. Pour les ELF bruts, même architecture, entrée, disposition et permissions des segments chargés. On compte les octets différents dans l'ordre des quatre PT_LOAD. Les [empreintes complètes](produits.json) distinguent les binaires bruts et les dérivés. Les alertes de suppression des symboles par `rust-objcopy` (SIGABRT, libLLVM non trouvée par dyld) sont distinctes des compilations réussies et de la passe explicite `llvm-objcopy`. Aucune causalité attribuée à ces alertes.

| Produit | Octets différents | Références de code déplacées vérifiées | Portée |
|---|---|---:|---|
| arm | 0/0/57/0 | 0 | smp-test |
| x86 | 0/8393/66/0 | 103 | smp-test |
| q35 | 0/8264/117/0 | 166 | 82574L |
| live-admission-a8 | 0/13059/66/0 | 270 | compilation et analyse seules |
| photo-decodeurs | 0/14714/66/0 | 265 | compilation et analyse seules |
| modele.elf | 0/0/0/0 | 0 | identique |

Sur les quatre x86 modifiés et NET4 x86, le déplacement de `Recu::annuler_pour` décale le bloc contigu. Le lecteur rapproche les bornes, chaque instruction et les destinations des déplacements relatifs modifiés. Les deux listes d'écarts résiduels par produit sont vides dans `detail-x86.json`. Les autres différences chargées correspondent aux localisations de source vérifiées à texte et colonne identiques. IPC se décale de huit lignes, `natif.rs` de 151. Q35 en comporte 63 et 36, les autres x86 62 et 3. Arm et NET4 Arm ont chacun 57 localisations IPC. Les octets originaux sont conservés sans normalisation. Aucune équivalence générale déduite.

## Exécutions invitées ciblées

* [NET4](net4.json) utilise des ELF distincts. Q35 Ring 3 charge `d90a7cda5521…` issu de `6f40cf835c9a…` et ArmVirt/GICv2 EL0 charge `72ba38459d5a…`. Les écarts chargés sont respectivement 0/12017/66/0 et 0/0/57/0, avec les mêmes catégories que les noyaux ordinaires. Le désassemblage x86 rapproche 203 références modifiées. Les acteurs sont identiques aux témoins et incorporés une fois. Par ISA, huit lots inhibés, dix actifs et 27 refus. Les processus, PORTAL et notifications de ce profil RAM sont exécutés. Sur 4 104 TX et 4 044 RX, 4 100 et 4 040 sont soldés. Les quatre dettes par sens restent comptées. Chaque lecteur d'avis dénombre 8 140 récoltes, 37 purges et 12 doublons.
* Le 82574L émulé Q35 réalise deux retraits de huit cadres sans prêt restant dans chacun des profils `multi-msi`, `multi-msix`, `multi-reprise` et `multi-neuf`. Dans `retard`, TX sans collecte, RX offert sans livraison, attente purgée et aucune réadmission. Le canari `sata.raw` relève de VirtIO-blk, avec `sata=off` et `virtio-blk-pci,addr=06.0,drive=interne,disable-modern=on,romfile=` dans `novaOS/tests/vtd_natif/banc.py`. Les lectures NVMe et AHCI restent celles du lot PCIe 2. Aucune nouvelle qualification de la suite longue.
* Les deux noyaux ordinaires exécutent `smp-test` à un vCPU et 1 000 tours chacun. Les [neuf démarrages](invites.json) à 384 Mio ciblent les produits reconstruits et le dépôt commun. Ils ne sollicitent pas le fournisseur OEM. Les contrôles avant et après démarrage portent sur les magasins inactifs, dont PK, KEK, db et dbx. Copies retirées et verrou libéré.
* Les tailles 4, 16, 32, 64 et 128 Gio sont omises. Aucune modification du placement des pages invitées, des conversions d'adresses ou du dimensionnement selon la RAM. Aucune conclusion de pression mémoire ou de concurrence SMP générale. Menu physique, UTM et autres profils non exécutés.

## Conditions encore ouvertes

| Condition | Dépendance et preuve attendue |
|---|---|
| Garde continue et titre actif | Producteur réel depuis la première exposition, maîtrise des agents et liaison authentifiée des identités 16/32 octets pour le démarrage effectif. |
| Dynabook TGP | Attribution et exclusivité BAR, transfert sélectif sans toucher au NVMe, repos MAC/PHY et SWFLAG observés sur la variante admise. |
| MSI ALX | Isolement DMI/PEG et local bidirectionnel, exclusion GM107, SATA préservé, INTx masqué, causes MSI et image chargée effectives. |
| Chemin OEM actif | Appelant sous titre réel, transport MAC/PHY autorisé, droit d'armement distinct, prêts et notifications OEM reliés au processus, bilan puis drainage après activité. |
| Qualification physique | Décision distincte après satisfaction des prérequis. Les deux fenêtres historiques, décès après consommation TX avant DD et ancienne opération DMA/IRQ après scellement, restent ouvertes. MSI 3/4 reste inexpliqué. |

Les 48 sélecteurs, 40 refus Dynabook, 30 refus MSI et veto GM107 sont maintenus. Aucun nouveau droit public. A8 fermé, v0.25.0 ouverte, mandat physique 3 non engagé.
