# Rejeu et qualification / Replay and qualification

[Français](README.md) · [English](README.en.md) · [Mesures](mesures.json) · [Invités](isolation.json) · [Outils](outils.sha256)

| Dépôt | Départ conservé / retained | Révision mesurée / tested |
|---|---|---|
| NovaKernel | `4e28428996139e07cd8da9f5fc9a58bcde0bdacb` | `84d2358114c27cb2eb837b38c79ab23c5e453fb8` |
| NovaOS | `a09dbf64b179ddeb760950d675f6a0b151918619` | `5d59edbb383734e0dbf0fb5b153016843ba784a6` |
| NovaDrivers | inchangé / unchanged | `a2e6093b33826036e8c3f98362233be273d988d0` |
| NovaNet | inchangé / unchanged | `2ec802c3eac30bafda509eaa32a383b2714567de` |

Le commit de revue ajoute ce seul dossier. Les exécutions restent rattachées à la mesure. Seul le verrou NovaKernel change, SHA-256 `befd8b9fee50262908e8ba55cd535212014899f0f7f56d9a75cdeb1c9adf605b`. Chemin de contrôle commun dans NovaKernel, adaptation à la machine virtuelle dans les profils privés et l’intégrateur. Review files are separate. No previous binary qualification is reassigned.

## Essais et contre-exemples / Runs and counterexamples

- **Préparation.** La tentative QMP d’ajout à chaud du disque SATA refuse le bus du contrôleur. Topologie fixe dès la création des deux VM. À `d612cd521c9e66c0d63d443620b03aab80fb3ade`, deux arrêts avant prêt. Le banc exigeait un mot haut nul pour le BAR NVMe (valeur observée 192) et un gestionnaire à détacher sur AHCI (seule ouverture par consultation). Correction à `33e0bc37198da5c03dfc725bec9f42b475c4b5da`, deux passages exploratoires. Deux essais de préparation supplémentaires sur la mesure. Ces six démarrages sont exclus des totaux. The original fixture wrongly required a low BAR and a bound driver. Full-width comparison, rejection of managed devices, high-word loss, overlapping BAR and ambiguous identity checks are permanent regressions. Hot-plug remains unqualified.
- **Stockage / storage.** 16 boots, 160 QMP observations. NVMe 1 015 refus hors ligne et AHCI 959, issus de mutations de copies. Suppressions de lignes, désactivation transitoire, fausse annonce de restitution, erreurs de contexte, droits, routes, descripteurs, secteur, compteur et BAR. Mutations count as offline reader checks only. The reader expects the measured Q35 topology, opening counts and queue layout. Different observations require review.
- **Régression EFI / EFI regression.** Sept démarrages VT-d sans le nouveau disque à 384 Mio, deux clôtures avec rétention et cinq quarantaines, 2 462 refus hors ligne. Quinze retraits RAM à 384 Mio, deux clôtures avec rétention et treize quarantaines. Rejoués car le montage et le lancement EFI sont partagés. Both use the previous independent readers at their original scope. The RAM fixture provides no VT-d result.
- **Isolation.** Q35 Ring 3 et ArmVirt GICv2 EL0 à 384 Mio, un démarrage chacun. Par ISA, neuf cycles, dix-huit processus, deux restitutions, sept rétentions et trente mutations refusées. Flux BAIL de 1 771 lignes identique au témoin `c757b9e95d428e989c7e7bedc89a1b60d43bad81`. Actual userspace execution with modelled devices. No NVMe or AHCI VT-d profile on Arm. No higher memory sweep for unchanged private IPC.
- **Hôte / host.** Par ISA Darwin ARM64 native et x86_64 sous Rosetta, un test composite des tables communes, 48 tests Ethernet ordinaires, deux entrées privées rejouées séparément (DMAR et décodeurs), huit relectures passives, cinq remises et 51 tests VT-d. Les [70 refus](../v025-trajets/trajets.json) sont identiques. No new physical observations.
- **Foundation.** Assemblage vérifié à neuf verrous, deux suites de succession et neuf contrôles communs. Les diagnostics d’objet absent attendus dans les contre-épreuves sont suivis du succès des suites. Neuf tests du registre et cinq des fiches, index privé, 257 fonctions, 17 domaines, 48 sélecteurs et douze paires FR/EN. No public ABI change.
- **Omissions.** Pas de seconde génération, reprise forcée de la carte EFI avec stockage, écritures disque, deux contrôleurs simultanés, panne du stockage en vol, service sous charge, UTM, menus physiques ou campagne réseau. Les nouveaux profils sont dédiés au laboratoire sans modification du menu. Les cinq tailles supérieures exercent le cas 3 par contrôleur. Les injections 11 et 15 portent sur l’état de retrait et restent à 384 Mio. No physical or release qualification. The memory matrix exercises address layout, not full RAM consumption.

## Bornes / Limits

Les dimensions de table, la largeur physique et les droits sont vérifiés dans le profil pris en charge. La réservation par cadre reste fournie par le courtier. Le profil de banc fixe un CPU, trois fonctions d’essai, une unité, un disque synthétique, huit pages NVS supplémentaires et une requête à la fois. Cinq lectures sans bouclage des files NVMe de huit entrées couvrent les cinq points de retrait. Le parcours de capacités PCI conventionnelles est limité par l’espace de configuration. L’inventaire EFI du témoin accepte au plus seize handles PCI_IO. Une autre géométrie ou une ouverture imprévue sort du profil. Refus avant qualification. Ces bornes de banc ne constituent aucune limite de capacité serveur. Avant élargissement, dimensionner sur inventaire, gérer saturation et concurrence et mesurer le coût des recherches. Peak child RSS reported for the storage matrix was 505020416 bytes. This is neither aggregate host memory nor a capacity guarantee.

## Recette / Recipe

Depuis ce dossier, avec les preuves privées mesurées Z et le témoin précédent OLD, vérifier les pièces versionnées puis relire les journaux sans VM. From this directory use the original private measurements for byte comparisons.

```sh
set -eu
shasum -a 256 -c SHA256SUMS
python3 -B valider.py "$Z" | cmp - mesures.json
python3 -B invites.py "$OLD" "$Z" | cmp - isolation.json
```

Pour une nouvelle exécution depuis la racine NovaOS, fournir les neuf magasins Git locaux et les objets historiques auxiliaires. Exporter TOP (parent physique de OS-build et OS-worktrees), ID neuf, LAB (Python virt-firmware), LIM (archive vérifiée Limine 10.8.5), OEM (inventaires ACPI privés), RAPPORTS (relevés passifs) et OLD. Vérifier les outils et les magasins inactifs du laboratoire autorisé. Le lanceur exige au départ 50 Gio disponibles. Maintenir 30 Gio libres. Les phases ont été exécutées séparément. La recette consolidée a été vérifiée en syntaxe, sans refaire toute la campagne en un seul appel.

```sh
zsh novaOS/docs/validation/v025-pcie-voisins/rejouer.zsh
```

Rust et Cargo 1.99.1 hors ligne, LLVM 23.1.7, Python 3.15.2 et 3.12.16, QEMU 11.1.4. Avertissement de réduction des informations de débogage de certains outils de construction, rust-objcopy ne charge pas libLLVM.dylib. Les constructions se terminent et les images identifiées démarrent. Aucune correction de l’installation hôte. Comparer les entrées, les décisions et les invariants. Les adresses de handles, chemins et empreintes de journaux peuvent varier. Les pièces ne sont pas signées.

Each run needs the same pinned local repositories and auxiliary objects. Export the physical project parent TOP, fresh ID, firmware Python LAB, verified Limine archive LIM, private ACPI inventory OEM, passive reports RAPPORTS and prior evidence OLD. The syntax-checked recipe consolidates commands run in stages. Leave at least 50 GiB free initially and 30 GiB throughout. Check protected variables around each boot, permitted changes only, removal under the shared lock and original identity. Stop on discrepancies. A host debug stripping warning did not prevent builds or measured boots. Compare inputs and decisions separately when addresses or hashes vary.

Chaque campagne utilise une seule copie du magasin inactif de son profil sous verrou partagé. Contrôler PK, KEK, db, dbx et les seules variations admises avant et après chaque démarrage, retrait sous verrou et identité finale de l’original. Arrêter en cas d’écart. Conserver hors du temporaire les preuves minimales vérifiées, contrôler les dépendances avant nettoyage. Keep minimal verified evidence outside the temporary directory and check dependencies before cleanup.


## Independent review notes

The only changed provider lock follows two NovaKernel commits. The first adds the common table check and lab profiles. The second reads PCI state after EFI. Both use the historical projection plus declared replacements. The other eight locks retain their exact bytes. Private evidence includes the two rejected starts, four preliminary passes and the final runs. The firmware store is never part of the evidence package.

On the measured revision the 16 storage boots yielded 1,015 NVMe and 959 AHCI offline rejections. Seven separate VT-d regression boots yielded 2 retained closures, 5 quarantines and 2,462 offline rejections. Fifteen RAM withdrawal boots yielded 2 retained closures and 13 quarantines. Each isolated guest ran 9 cycles with 18 processes, 2 returns and 7 holds. Each rejected 30 altered traces offline. The two 1,771-line lease streams match the corresponding previous runs. Guest application state still models both Ethernet devices.

Each Darwin ISA passed the table test, 48 ordinary Ethernet tests, both separately supplied private inputs, 8 passive reader tests, 5 handover tests and 51 VT-d tests. x86_64 used Rosetta. The 70 route refusals stand. The Foundation check covered nine locks, two successor tests, nine shared tests, nine registry checks and five card checks. The registry still contains 257 functions, 17 domains, 48 selectors and 12 bilingual pairs.

This single-CPU fixture uses one unit, three test functions, one disk, eight extra NVS pages and one outstanding request. Five reads avoid wrapping the eight-entry NVMe queues. PCI capability traversal is bounded by configuration space. The EFI fixture rejects more than sixteen PCI_IO handles. Larger deployments require inventory-based sizing, saturation handling and concurrency checks. Fixed sizing gives no server capacity guarantee. Only case 3 varied RAM. Cases 11 and 15 exercise withdrawal state at 384 MiB. No storage across a forced EFI retry or generation change, concurrent storage controllers, in-flight storage failure, sustained service, UTM, physical boot menu, disk writes or network campaign were exercised. Keep previously established physical boot validation requirements before integration.
