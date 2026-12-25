# Programmation des anneaux sous détention OEM persistante

11 décembre 2026 · [English](README.en.md) · [Recette](reproduire.md) · [Soldes](resultats.json) · [Invités](invites.json) · [ELF](produits.json)

**Programmation exécutée sur les deux hôtes, avec ressources et autorité de laboratoire.** Le premier appel publie. Le second programme les dix mots une seule fois. Le troisième retrouve le même port à l'état pris. Entre chaque paire d'appels, le banc réacquiert UNITES et compare chaque adresse de cadre et de table. Aucun cadre n'est rendu, y compris au succès. Le mandat n'ajoute aucun armement, BME, prêt, trafic, retrait ni geste PHY.

## Références et propriété

| Dépôt | Entrée | Révision mesurée |
|---|---|---|
| NovaOS | `4f02cbb6baaefeade9ac58d0fa679b0c20ae1f4d` | `6e6d9b69b260eab04c71496132f555fdb50fe34b` |
| NovaKernel | `ab0d48c2ff556ef5ee64ac26bc9908c06abd9750` | `2d121dcda3b81e55fe573969e2e2aa922a904873` |
| NovaDrivers | `e166f119f2294446e3767ccb8ce14d7d8847be97` | inchangé |
| NovaNet | `2ec802c3eac30bafda509eaa32a383b2714567de` | inchangé |

Le témoin binaire exact est celui de NovaOS `34f4074234ef2202283ac231bfe669fde850249e`, avant le commit documentaire d'entrée. Seul le verrou NovaKernel change. Les neuf verrous et les refus des chaînes de succession sont contrôlés localement.

```text
Domain.oem → Depot<RecuPrive> → Recu → Box<Detention<K,A>>
                                      ├─ clé, lot, témoin et proposition acceptée
                                      └─ autorité du banc → Transport → Port, titres PCI et pages RAM
UNITES → domaine du jeton → cadres, tables, contexte et route
```

Dans NovaKernel sous `novaOS/kernel/src`, voir `hardware/physical_dma/natif.rs`, `port_oem.rs` dans le même répertoire et `sched/process/ipc/mod.rs`. Le constructeur `Detention::avec_anneaux` exige le contrat privé scellé `ProgrammationPersistante` avant la publication. La détention simple conserve son seul droit de contrôle. Aucun rattachement après coup. Aucune conversion depuis un titre passif ou une réponse utilisateur.

1. `conduire_oem` vérifie le titulaire et marque le dépôt occupé sous la garde de l'ordonnanceur. La garde est relâchée avant la résolution des alias puis la prise de UNITES. Les décisions reprennent brièvement la garde dans cet ordre. Aucune attente PORTAL sous UNITES. Après libération, le dépôt recontrôle la fermeture, le titre et la table de processus.
2. `programmer_oem` utilise la proposition issue de `soumettre_anneaux` de NovaDrivers. L'identité attendue, les pages et permissions, le domaine, la route, la destination et les bases proviennent du registre. `programmer_controle` partage le validateur et le programmateur historiques. Les bornes de prise, des accès et du retour vérifient aussi la continuité depuis l'origine. Un refus après exposition impose conservation.
3. `avec_port` range le port dans la régie propriétaire dès sa création. Les titres constants et les deux allocations RAM lui appartiennent dans le banc. Une seule prise est autorisée. `consulter_port` prête ce port par référence partagée bornée. Le contrôle `prise_initiale` ne lit que l'état logiciel. `pages_anneaux` calcule au plus deux pages selon le profil. Le fournisseur les vérifie après la fin du prêt. Aucun accès MAC supplémentaire, destructeur de restitution ou pointeur auto-référent.
4. Le noyau recalcule le plan depuis ses mappings à chaque reprise. Le fournisseur doit garantir l'identité continue du port et de ses dépendances, la garde, les agents, les titres et l'absence de BME, d'armement ou de trafic. Une adresse stable et des compteurs nuls ne suffisent pas. Seule la régie du banc implémente ce droit. Son témoin monotone mémorise les ruptures imposées.

## Résultats hôtes

Darwin ARM64 et x86_64 sous Rosetta. Par architecture, 42 tests de réservation et retrait dont un test paramétré sur **21 cas TGP et 23 ALX**, 51 tests VT-d, 55 tests Ethernet et deux cas privés vérifiés séparément. Le banc compile le texte de `natif.rs` et le dépôt, avec 17 conditions de cible remplacées pour ce dernier. La sonde négative `sans_persistant` refuse la composition de Persistance et ProgrammationAnneaux sans le contrat supplémentaire (E0599). Les autres sondes de sceau, déplacement et emprunt restent actives.

| Observation | TGP | ALX |
|---|---:|---:|
| Écritures de 32 bits | 10 | 10 |
| Relectures de programmation | 20 | 18 |
| Pages actives depuis le BAR | +0x2000, +0x3000 | +0x1000 |
| Pages de lot + tables | 258 + 5 | 259 + 5 |
| Cadres conservés / rendus | 263 / 0 | 264 / 0 |

Le banc compare les offsets, largeurs et valeurs à un attendu distinct. TGP maintient SWFLAG. ALX maintient INTx masqué, contrôle la disponibilité de la source avant l'impulsion et rapproche les neuf mots chargés. Sans source, zéro dépôt. Image discordante après dix dépôts, conservation. Les deux positions 48 et 80 de la file d'invalidation RAM restent celles de la publication initiale.

* Le nominal vérifie une prise et quatre consultations, à la fin de la programmation, à la reprise, au refus du doublon et à une dernière reprise. Même lot, autorité, témoin, listes de pages et port. Les dix cadres hors lot restent occupés. Le voisin garde données, traduction et route.
* Plan étranger ou dernier mot faux, aucun dépôt. Au quatrième contrôle d'accès, une perte de garde, une fermeture ou une perte de prise interrompt la séquence après un dépôt. Une feuille altérée arrête avant la première relecture. Une rupture réparée entre appels reste visible.
* Port absent, emprunt incompatible, état devenu incohérent ou fournisseur qui omet son rappel malgré un succès déclaré conduisent à la conservation. Une fermeture au retour apparaît dans le dépôt sous le libellé historique `Conserve(Route)` après dix écritures. La trace du banc situe l'injection au retour du reçu.
* Un thread Darwin distinct tente une reprise pendant la sortie exclusive du reçu. L'ordre est imposé. La disparition du processus et la table de l'ordonnanceur sont représentées. Les contrôles de titulaire périmé, double clôture, annulation privée et nouvelle admission refusent sans libération. Les anciennes branches de programmation et de retrait supervisé dans un appel unique sont conservées.

## Réception des produits

Les six ELF bruts et cinq dérivés sont rapprochés avec leurs témoins aux mêmes chemins de construction. [Empreintes complètes](produits.json). La table donne le nombre d'octets différents dans chaque segment chargé, dans l'ordre du fichier. Architecture, entrée, géométrie et permissions concordent. Seul `modele.elf` est identique octet pour octet parmi les six ELF.

| ELF | SHA-256 (12) | Δ PT_LOAD (octets / bytes) |
|---|---|---|
| arm | `65429ab8c40a` | 0 / 0 / 62 / 0 |
| x86 | `02cd5d81275f` | 0 / 2 / 73 / 0 |
| q35 | `6ebd6de1ec4f` | 0 / 2 / 141 / 0 |
| live-admission-a8 | `a959936105e2` | 0 / 2 / 73 / 0 |
| photo-decodeurs | `acb5a869e2e6` | 0 / 2 / 73 / 0 |
| modele.elf | `4ef78eff481a` | 0 / 0 / 0 |

* Sur Arm, les 62 octets changés de données en lecture seule correspondent à 57 localisations de `sched/process/ipc/mod.rs` décalées de 26 lignes. Instructions identiques.
* Pour les quatre produits x86 concernés et le noyau NET4 x86 distinct, le désassemblage localise les deux octets de code dans `Recu::annuler_pour`. La valeur immédiate passe de 0x17 à 0x19 et le déplacement de l'appel indirect de 0x20 à 0x30. Ces écarts concordent avec les deux variantes ajoutées avant `BorneDetention::Annulation` et les deux méthodes ajoutées avant `Continue::verifier`. Le code d'annulation est donc affecté. Son exécution avec une autorité de laboratoire est couverte par les essais hôtes.
* Les autres écarts chargés x86 sont des localisations de source. Pour x86 ordinaire, les deux diagnostics et NET4 x86, 62 relèvent d'IPC (+26) et trois de `natif.rs` (+247). Pour Q35, les comptes sont 63, 36 et deux de `port_oem.rs` (+6). Mêmes textes et colonnes vérifiés aux deux révisions. Voir `detail-x86.json`, `localisations.json` et `lignes-net4.json` en archive. Ces rapprochements ne prouvent aucune équivalence générale. Les deux diagnostics passifs restent en compilation et analyse seules.

Le contrôle hors ligne rejette aussi 24 mutations de lignes nominales hôtes, six par famille et architecture. La suppression, le doublon, vingt dépôts, deux prises, un rendu indu ou un voisin inconnu ne passent pas le contrôle.

## Exécutions invitées ciblées

* [NET4](net4.json) utilise des ELF distincts. Q35 Ring 3 charge `57fc8e68d943…` issu de `73acd2874b3d…` et ArmVirt/GICv2 EL0 charge `ab7a7ad07107…`. Les écarts chargés sont respectivement 0/2/73/0 et 0/0/62/0, avec les mêmes catégories que les noyaux ordinaires. Les acteurs sont identiques aux témoins et incorporés une fois. Par ISA, huit lots inhibés, dix actifs et 27 refus. Les processus, PORTAL et notifications de ce profil RAM sont exécutés. Sur 4 104 TX et 4 044 RX, 4 100 et 4 040 sont soldés. Les quatre dettes par sens restent comptées. Chaque lecteur d'avis dénombre 8 140 récoltes, 37 purges et 12 doublons.
* Le 82574L émulé Q35 réalise deux retraits de huit cadres sans prêt restant dans chacun des profils `multi-msi`, `multi-msix`, `multi-reprise` et `multi-neuf`. Dans `retard`, TX sans collecte, RX offert sans livraison, attente purgée et aucune réadmission. Le canari `sata.raw` relève de VirtIO-blk, avec `sata=off` et `virtio-blk-pci,addr=06.0,drive=interne,disable-modern=on,romfile=` dans `novaOS/tests/vtd_natif/banc.py`. Les lectures NVMe et AHCI restent celles du lot PCIe 2. Aucune nouvelle qualification de la suite longue.
* Les deux noyaux ordinaires exécutent `smp-test` à un vCPU et 1 000 tours chacun. Les [neuf démarrages](invites.json) à 384 Mio ciblent les produits reconstruits et le dépôt commun. Ils ne sollicitent pas le fournisseur OEM. Les contrôles avant et après démarrage portent sur les magasins inactifs, dont PK, KEK, db et dbx. Copies retirées et verrou libéré.
* Les tailles 4, 16, 32, 64 et 128 Gio sont omises. Aucune modification du placement des pages invitées, des conversions d'adresses ou du dimensionnement selon la RAM. Aucune conclusion de pression mémoire ou de concurrence SMP générale. Menu physique, UTM et autres profils non exécutés.

## Incidents et portée

La première sonde sans dépôt a refusé un import inutilisé avec avertissements interdits. La façade de sonde référence désormais `Proposition` comme les autres types du noyau. L'assertion de cible passe de 16 à 17 avec la nouvelle entrée privée. Un premier relevé de fichiers incomplet utilisait la racine Foundation au lieu du répertoire DMA. Le relevé suivant couvre les trois fichiers noyau et les sources de test. Les premiers journaux sont conservés. Les deux erreurs d'objet Git manquant sont des refus provoqués dans les clones jetables du test de filiation.

L'alerte SIGABRT de `rust-objcopy` au dépouillement des scripts hôte indique une bibliothèque `@rpath/libLLVM.dylib` introuvable. Les compilations et les passes explicites `llvm-objcopy` sont contrôlées séparément. Aucun lien causal établi entre cette alerte et les écarts ELF. Avant le premier démarrage, le dérivé NET4 x86 préparé avec conservation de `nova_start` a été écarté et archivé sous `variante-non-chargee`. Le profil `isolation_q35.py` utilise `--strip-all` seul. Seul le fichier issu de cette commande est comparé aux octets chargés.

Aucun nouveau droit public. Les 48 sélecteurs, 40 refus Dynabook, 30 refus MSI et veto GM107 restent en vigueur. Aucune preuve de garde physique, de titre actif ou de liaison authentifiée entre les identités de démarrage de 16 et 32 octets. L'autorité persistante et ses observations sont représentées sur hôte. Aucun appelant invité OEM. Reste à établir le retrait persistant après programmation, le transport MAC/PHY réel sous titre, un droit distinct d'armement, les prêts et notifications OEM puis la fin d'activité avec drainage DMA et IRQ. Les fenêtres de décès après consommation TX avant DD et de DMA/IRQ après scellement restent ouvertes, ainsi que l'écart historique MSI 3/4.

Les ELF, journaux et reçus privés sont conservés dans `OS-archives/v025-detention-prog-1211` jusqu'à vérification d'une copie restaurable ou décision de remplacement des preuves. Les images disque de campagne sont temporaires. Aucun essai physique, USB, installation, push ou fusion. A8 fermé, v0.25.0 ouverte. Mandat 3 physique non engagé.
