# NovaOS v0.25.0 — Retours d’index sous détention OEM active

11 décembre 2026 · [English](README.en.md) · [Recette](reproduire.md) · [Résultats hôtes](resultats.json)

**La limite d’une paire par lot est levée dans le code de production de NovaKernel exercé sur hôte.** Pour TGP et ALX, Darwin ARM64 et x86_64 sous Rosetta ont exécuté 257 puis 513 paires et une séquence de 257 TX pour 3 RX. Chaque scénario a son propre lot. Dans chaque série, le noyau conserve le même lot sous un seul armement du modèle jusqu’au retrait. Le pilote NovaDrivers et les contrôles du dépôt s’exécutent sur hôte. L’ordonnanceur, l’autorité, la carte, les avis et les acquittements sont représentés.

## Révisions et portée

| Entrée | Révision mesurée |
|---|---|
| NovaOS | `91f8a2671c09c396500deb93cbfc90648d08ad20` |
| NovaKernel | `62e8dc4c498f5fa09706b10ba62edcb6f3523b57` |
| NovaDrivers | `08cd874e0e1d09a7bddf27edc492485c585638a8` |
| NovaNet | `2ec802c3eac30bafda509eaa32a383b2714567de` |

La base documentaire NovaOS `3c83a6f4fecb1f32020a90653453d053d659565c` contient le [bilan précédent](../v025-activite-oem/README.md). La comparaison utilise son assemblage mesuré `3837f98f3d0a1782f5db2303b6aed276c3155270`, noyau `baefdd93792ba07eea714bb2304108d848779c3c`. Seul le verrou NovaKernel change parmi les neuf, pour `novaOS/kernel/src/hardware/physical_dma/natif.rs`. Les autres modifications du candidat concernent les tests d’intégration de NovaOS.

## Comment le noyau attribue une fin

Dans NovaKernel, `natif.rs` relie `operation_active` (2482), `verifier_cases` (2050), `encours` (2112) et `clore_port` (1624). Le journal reste dans `suivi_irq.rs` (332–399). Dans NovaOS, `novaOS/tests/vtd_natif/reservation_activite.rs` contient `echanger` (448) et le test `retrait_actif_persistant` (1144). L’oracle inchangé de NovaDrivers est `novaOS/tests/ethernet_pci/modele.rs` (327–397, 426–437).

1. La branche active est choisie avant publication. Après publication et programmation, le dépôt revalide le propriétaire, le bail, les traductions, le port pris et l’histoire de garde à chaque reprise. Le journal privilégié refuse le second encours du même sens et les trous. Son rang suivant vaut le dernier dépôt plus un, avec addition vérifiée. Le rang zéro est réservé aux commandes de cycle.
2. Chaque sens avance indépendamment. L’index vaut `(rang - 1) % 256`, le curseur de fin vaut `rang % 256`. Avant réemploi, le contrôle de toutes les cases distingue celles jamais offertes, les cases soldées et l’unique encours éventuel par sens. Cette déduction repose sur les dépôts consécutifs depuis l’état initial vérifié. Les anneaux TGP, TPD et RRD ont un pas de 16 octets. Le RFD ALX a un pas de 8, avec contrôle des 2 048 octets hors anneau. Le noyau vérifie le retour TGP avant remplacement. Pour ALX, le RRD n’est consommé et remis à zéro qu’après relecture concordante lors du solde RX.
3. Chaque tampon de 2 048 octets est résolu dans la feuille du domaine correspondant à son index. L’oracle NovaDrivers accède aux cadres du registre au travers des traductions représentées. Les 64 octets par trame codent le sens et le rang. Les tests comparent les octets au passage de la carte et sur la page. Le lecteur recalcule indépendamment les cumuls FNV-1a des trames aux frontières. Ces cumuls facilitent la relecture, sans authentifier les données.
4. Le modèle expose ses propres compteurs absolus de fins et ses curseurs. Le noyau vérifie leur monotonie, les rangs du journal, les causes, la case et les octets. Un retour visible sans progression est ambigu. Les demandes d’un ancien tour et les doublons sont refusés sans solde. Ni les bits DD, ni le RRD, ni le consommateur ALX, ni des octets identiques n’encodent le tour. Le compteur absolu de la carte RAM est spécifique au laboratoire. Un matériel sans cette observation exige une autre preuve de synchronisation avant réemploi.
5. Le retrait actif garde la file du registre, les contrôles de repos, les pointeurs neutralisés, les purges, les invalidations et la décision finale sérialisée. La branche ne revient ni au retrait vierge ni à une annulation privée. Le plafond de 256 cases, les trames de 64 octets et un encours par sens décrivent ce profil. Les 513 échanges constituent une borne d’essai. L’épuisement du rang sur 64 bits refuse un nouveau dépôt. Le suivi existant réserve trois bits de son mot pour les états et signale un incident en cas de dépassement des 61 bits de comptage. Le cumul de contrôle des octets est seul calculé modulo 2⁶⁴.

## Résultats par famille et par hôte

| Cas | TX déposés / terminés / soldés | RX déposés / terminés / soldés | Issue |
|---|---|---|---|
| Premier retour | 257 / 257 / 257 | 257 / 257 / 257 | Un rendu après 514 avis |
| Deux retours | 513 / 513 / 513 | 513 / 513 / 513 | Un rendu après 1 026 avis |
| Asymétrique | 257 / 257 / 257 | 3 / 3 / 3 | Un rendu après 260 avis |
| Case occupée, rupture suivie d’un rétablissement apparent | 1 / 1 / 1 | 256 / 256 / 256 | Conservation avant la nouvelle offre |
| Ancienne fin, retour prématuré, lecture absente, perte du titulaire | 1 / 1 / 1 | 257 / 256 / 256 | Dernier prêt dû, conservation |
| Cause résiduelle ou dernier WAIT absent | 1 / 1 / 1 | 257 / 257 / 257 | Conservation malgré les soldes |

Les rangs 255, 256, 257 puis 511, 512, 513 occupent les indices 254, 255, 0 deux fois. Au dernier retour RX, le journal affiche encore TX 513/512/512, puis le dernier TX est soldé séparément. Le refus d’une ancienne fin à l’index zéro est testé avec le compteur 1 au lieu de 257. Une autre injection réécrit le retour de la première réception après le dépôt 257 sans progression. Les injections sont ordonnées. Aucune conclusion de concurrence générale.

Les 263 cadres TGP ou 264 ALX, tables comprises, restent réservés dans les huit cas incertains. Les trois succès par famille rendent chaque cadre une seule fois après les cinq commandes observées aux positions 48, 80, 112, 160 et 208. Les tentatives de réadmission sur conservation et de double retrait échouent. Le voisin reste intact. Le scénario de perte représente la disparition du titulaire dans le banc hôte.

Les 44 tests de réservation par ISA incluent les 35 scénarios courts par famille et les 11 nouvelles séries. Les 78 relevés de frontière et 22 bilans de série par ISA sont contrôlés par [le lecteur](verifier.py). Les 92 mutations de traces et six substitutions de fournisseur sont refusées. Les premiers essais ont signalé un homonyme interne `retour` et un appel déprécié à `fetch_update` dans le banc. Le décodeur est devenu `retour_rx` et le banc utilise un échange atomique vérifié. Les journaux des essais 1 à 5 sont conservés.

## Réception des produits

macOS 27.2.1, rustc 1.99.1, LLVM 23.1.1. La suite VT-d compte 51 succès par ISA et la suite Ethernet 55 succès avec deux cas privés écartés du lancement général. Les contrôles dédiés relisent les déclarations DMAR et les trajets. La prise sous remise est aussi rejouée séparément. 40 refus Dynabook, 30 MSI, veto GM107, 48 sélecteurs et 12 paires de fiches FR/EN. Les tests de succession retirent délibérément des objets dans des dépôts jetables.

[Empreintes SHA-256 complètes](produits.json). Les écarts indiquent des octets différents par segment PT_LOAD, dans l’ordre du fichier.

| Produit | SHA brut, début | SHA dérivé, début | Octets | Portée |
|---|---|---|---|---|
| `arm` | `36cbe68b9ae7` | `3ea09efbca78` | 0 / 0 / 0 / 0 | smp-test |
| `x86` | `800ca493a1be` | `e14c4f6e5e0d` | 0 / 0 / 5 / 0 | smp-test |
| `q35` | `f252be5d2311` | `41b6f23c2d9f` | 0 / 0 / 55 / 0 | 82574L |
| `live-admission-a8` | `ea2fd3856adf` | `3a7f375c6f85` | 0 / 0 / 5 / 0 | analyse |
| `photo-decodeurs` | `8bb6ef47d765` | `559696b97abf` | 0 / 0 / 5 / 0 | analyse |
| `modele.elf` | `4ef78eff481a` | — | 0 / 0 / 0 | identique |

Les deux constructions emploient les mêmes chemins contrôlés. L’architecture, l’entrée, les attributs des segments et les octets exécutables concordent. Les différences x86 concernent trois localisations par produit, sauf Q35 qui en compte 36. Elles décalent les références à `natif.rs` de 107 lignes. Le texte source visé a été comparé aux deux révisions. Les listes de résidus sont vides. Cela ne démontre pas une équivalence universelle.

Le dépouillement automatique par `rust-objcopy` signale six SIGABRT dans le journal général et deux pour NET4, avec échec de chargement de libLLVM. Les compilations et les passes explicites `llvm-objcopy` ont abouti. Rien ne rattache ces avertissements aux écarts de localisation. Aucun outil installé ni reconfiguré.

## Exécutions invitées ciblées

* [NET4](net4.json) utilise des ELF distincts. Q35 Ring 3 charge `dc4f93c04066…` issu de `d2a967604434…` et ArmVirt/GICv2 EL0 charge `af188b7a4d4e…`. Les écarts chargés sont respectivement 0/0/5/0 et 0/0/0/0, avec les mêmes catégories que les noyaux ordinaires. Les deux démarrages Arm gardent le témoin apparié des lecteurs communs avec des produits identiques. Les acteurs sont identiques aux témoins et incorporés une fois. Par ISA, huit lots inhibés, dix actifs et 27 refus. Les processus, PORTAL et notifications de ce profil RAM sont exécutés. Sur 4 104 TX et 4 044 RX, 4 100 et 4 040 sont soldés. Les quatre dettes par sens restent comptées. Chaque lecteur d'avis dénombre 8 140 récoltes, 37 purges et 12 doublons.
* Le 82574L émulé Q35 réalise deux retraits de huit cadres sans prêt restant dans chacun des profils `multi-msi`, `multi-msix`, `multi-reprise` et `multi-neuf`. Dans `retard`, TX sans collecte, RX offert sans livraison, attente purgée et aucune réadmission. Le canari `sata.raw` relève de VirtIO-blk, avec `sata=off` et `virtio-blk-pci,addr=06.0,drive=interne,disable-modern=on,romfile=` dans `novaOS/tests/vtd_natif/banc.py`. Les lectures NVMe et AHCI restent celles du lot PCIe 2. Aucune nouvelle qualification de la suite longue.
* Les deux noyaux ordinaires exécutent `smp-test` à un vCPU et 1 000 tours chacun. Les [neuf démarrages](invites.json) à 384 Mio ciblent les produits reconstruits et les scénarios de régression retenus. Ils ne sollicitent pas le fournisseur OEM. Les contrôles avant et après démarrage portent sur les magasins inactifs, dont PK, KEK, db et dbx. Copies retirées et verrou libéré.
* Les tailles 4, 16, 32, 64 et 128 Gio sont omises. Aucune modification du placement des pages invitées, des conversions d'adresses ou du dimensionnement selon la RAM. Aucune conclusion de pression mémoire ou de concurrence SMP générale. Menu physique, UTM et autres profils non exécutés.

## Conservation et limites

L’archive privée `OS-archives/v025-rangs-oem-1211` conserve les entrées, les refus, les exécutables hôtes et les ELF des comparaisons. Les conserver jusqu’à reproduction vérifiée des mêmes produits ou décision de retrait de la réserve de réception. Aucune image de VM ni copie de magasin n’est une preuve permanente. Dépôt contrôlé par `SHA256SUMS`, archive par `MANIFESTE` et `FIN.sha256`. [Recette de relecture](reproduire.md).

| Fonction restante | Dépendance et preuve attendue |
|---|---|
| Propriétaire OEM invité | Raccorder le titulaire réel et PORTAL à cette détention, observer décès, réveil, révocation, avis, récoltes et bilan du même lot. |
| Origine de la garde | Établir le producteur de garde dès la première exposition, le titre actif, le lien authentifié des identités de 16 et 32 octets et les pièces de chaque démarrage D1–D5 ou M1–M5. |
| Transport et réemploi matériels | Observer la progression et les barrières propres à TGP ou ALX avant réemploi, avec port, accès MAC/PHY, routes, agents, voisin et droits réellement admis. |
| Retrait après trafic physique | Vérifier indépendamment repos, pointeurs, files, causes, purges et invalidations avant restitution sur chaque PC autorisé. |

Aucune mesure de performance, qualification de protocoles complète, preuve de livraison au réseau ou de drainage physique n’est tirée de ces trames. La réserve MSI 3/4, le décès entre consommation TX et DD et l’ancienne opération DMA ou IRQ achevée après scellement restent ouverts. A8 fermé, v0.25.0 ouverte, mandat physique 3 non engagé.
