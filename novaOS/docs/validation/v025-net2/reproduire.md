# Reproduire le lot 2 / Replaying lot 2

[FR](README.md) · [EN](README.en.md) · [Mesures / Measurements](mesures.md)

## Entrées / Inputs

Depuis le checkout de revue NovaOS, utiliser les neuf magasins voisins, leurs objets verrouillés et les objets historiques auxiliaires locaux. Les tests de composition lisent aussi le checkout courant. Vérifier son SHA et l'identité des deux verrous avec 52ee1d16 pour ce rejeu. Utiliser uniquement le laboratoire macOS déjà autorisé, ses magasins inactifs et les [outils épinglés](../v025-pcie-voisins/outils.sha256). Cibles Rust Darwin ARM64 et x86_64, x86_64-unknown-none et aarch64-unknown-none-softfloat installées, caches Cargo complets. Aucune installation automatique. Les inventaires privés, le contexte de chemins du laboratoire et Rosetta sont nécessaires au rejeu complet. Les sommes locales ne sont pas signées.

From the review checkout use the nine sibling repositories, locked objects and local historical objects. Composition tests also read the current checkout. Check its revision and agreement of both locks with 52ee1d16. Use only the authorised macOS lab with inactive stores, pinned tools, both Darwin and both bare Rust targets, offline caches, existing directory layout and Rosetta. Full replay needs private inputs. Local checksums are unsigned.

Exporter ces variables avec des chemins absolus / Export these absolute paths.

| Variable | FR | EN |
|---|---|---|
| TOP | Parent physique de OS-build et OS-worktrees | Physical parent of those two directories |
| LAB | Python 3.12.16 avec virt-firmware | Existing lab interpreter |
| LIM | Archive locale Limine 10.8.5 | Pinned local tarball |
| OEM | Inventaires ACPI privés pour le lecteur DMAR | Private ACPI inventories |
| RAPPORTS | Rapports passifs pour les trajets | Private passive route reports |

```sh
D=novaOS/docs/validation/v025-net2
(cd "$D" && shasum -a 256 -c SHA256SUMS)
zsh -n "$D/rejouer.zsh"
ID=net2direct01 zsh "$D/rejouer.zsh" direct
ID=net2final01 zsh "$D/rejouer.zsh" net2
ID=net2legacy01 zsh "$D/rejouer.zsh" legacy
```

Un identifiant libre par campagne. Le lanceur exige 50 Gio disponibles au départ. Maintenir 30 Gio libres. Les deux invités de chaque campagne utilisent chacun une copie temporaire de leur magasin inactif sous verrou partagé. Chaque démarrage vérifie les bases protégées avant et après. Les quatre sont absentes sous ArmVirt. Q35 admet uniquement les initialisations supplémentaires certdb=04000000 et VendorKeysNv=01. Exiger retrait de la copie, libération du verrou et identité de l'original. En cas d'écart ou d'interruption, arrêter, préserver les journaux et vérifier processus, verrou et magasins avant toute suite. Aucune intervention sur un original. Archiver les pièces minimales sous contrôle privé, contrôler leur relecture puis vérifier les dépendances avant de retirer les intermédiaires propres à cette campagne.

Use a fresh ID per campaign, start with 50 GiB free and maintain a 30 GiB reserve. Each guest uses one temporary inactive-store copy under the shared lock. Check the four protected databases around each boot (absent on ArmVirt), only the two stated extra Q35 initialisations, removal, lock release and original identity. Stop on any discrepancy or interruption, preserve logs and check processes, lock and stores. Never modify originals. Preserve and verify minimal private evidence before checking dependencies and removing only disposable outputs.

Les appels ont été exécutés par étapes. Le lanceur regroupé a été contrôlé en syntaxe. Sa relecture finale a été exercée sur les six démarrages, sans nouveau passage du bloc complet. Dans OS-build/NovaOS/ID/evidence, conserver build, assemble, reçu, résultats, journaux série, entrées et contrôles des deux ISA et sorties des contre-épreuves. La relecture exige la révision mesurée et le lecteur de son assemblage. Les chemins, les images datées, les journaux et les temps peuvent varier. Comparer les invariants. Pour chaque mode, depuis la même racine et avec ID et MODE définis, utiliser aussi cette commande.

Calls ran in stages. The combined launcher was syntax checked. Its final reader was exercised against all six boots without repeating the entire block. Keep build and assembly logs, receipt, results, serial output, inputs, checks and negative tests per ISA. Use the measured revision and its own assembled reader. Paths, dated images, logs and timings may vary. Compare invariants. With ID and MODE set for that run, use this command from the same root.

```sh
B="$TOP/OS-build/NovaOS/$ID"
"$LAB" -B "$D/preuves.py" "$B/system" "$B/evidence" "$MODE" "$B/evidence/build"
```

## Contrôles / Checks

| Contrôle / Check | Exécution observée / Observed run |
|---|---|
| Darwin ARM64 natif et x86_64 Rosetta, par ISA / per ISA | dialogue et trame invalide 2, socle 7, auto 16, config 9, TCP 15, UDP 10 |
| Autres suites hôtes par ISA / other host suites per ISA | pilotes 48, lecteurs privés DMAR et trajets séparés, relecture P25 8, remise 5, diagnostic VT-d 51 |
| Composition | 9 tests communs dont Make parallèle, 2 suites successeurs avec refus attendus d'objets absents / common including parallel Make and successor checks with expected missing-object refusals |
| ABI | index privé 897 chemins dont 55 SDK, 9 contrôles, 257 lignes, 17 domaines, 48 sélecteurs, 12 paires FR/EN et 5 tests des fiches / private index, registry and bilingual pages |
| PCIe | comparaison exacte des 70 refus historiques, veto GM107 conservé / identical historical refusals and retained veto |

Les comptes se recouvrent. Aucun cumul. Les commandes de référence sont dans [rejouer.zsh](rejouer.zsh). Les mesures ne couvrent ni UTM ni SMP. Seul 384 Mio est exercé. Aucun changement de l'allocateur, des traductions générales ou des menus. Les points 4, 16, 32, 64 et 128 Gio, le tour complet des menus, les campagnes physiques et la qualification générale ne sont pas exécutés ou réattribués ici. Revoir avant intégration selon l'impact. Aucun changement de version ou de contrat public.

Counts overlap. See the launcher for commands. Only 384 MiB was exercised. UTM, SMP, the five larger memory points, all-menu sweep, physical and general campaigns were neither run nor credited here. No allocator, general translation, menu, version or public contract change. Revisit integration checks according to impact.

Pendant la préparation, la première validation de trame confondait diffusion ARP et destination unicast. Le dialogue permanent exerce la résolution diffusée. Correction avant le premier commit du banc. Une invocation exploratoire auto sans les deux options cfg échouait à compiler (E0599). La commande est corrigée. Un répertoire auxiliaire déjà présent a interrompu une préparation Q35 avant VM. Les résultats portent sur le passage suivant en espace disponible. Le retrait des informations de débogage par rust-objcopy signale libLLVM.dylib introuvable. Avertissements de compilation et de conditionnement conservés. Les constructions se terminent et les images démarrent. Aucun réglage hôte modifié.

During preparation the initial frame check confused ARP broadcast with unicast. Corrected before the first fixture commit and covered by the permanent dialogue. An exploratory auto build lacked both cfg flags (E0599). The command was corrected. An existing auxiliary directory stopped one Q35 preparation before boot. Results belong to the subsequent unobstructed run. Debug stripping via rust-objcopy reports missing libLLVM.dylib. Build and packaging warnings were retained. Builds completed and images booted without host configuration changes.

## Références techniques / Technical references

[Contexte PCIe, Intel et UEFI / Applicability](../v025-pcie-voisins/sources.md) · [SHA-256 des fichiers consultés / Consulted files](lectures.sha256)

- Linux 97d73c8251226cf27cc6656b4c542869bb8c69fa, drivers/net/ethernet/intel/e1000e/netdev.c vers 1235 et atheros/alx/main.c vers 164. DD et index consommateur / DD and consumer index.
- FreeBSD 833d39bd2e38421a14ea489a956261a0fa993fbc, sys/dev/e1000/em_txrx.c vers 484 et sys/dev/alc/if_alc.c vers 3419. Complétion et synchronisation CMB ou MMIO / completion and CMB or MMIO synchronisation.
- EDK II edk2-stable202502, MdeModulePkg/Bus/Pci/PciBusDxe/PciIo.c vers 1051. Portée du retrait de traduction / scope of unmapping.

Ces mécanismes motivent la distinction entre consommation, livraison et restitution. Ils ne prouvent ni le comportement des révisions physiques ni une garde antérieure. Aucun code tiers importé. / These mechanisms motivate separating consumption, delivery and release. They establish neither physical revision behaviour nor earlier protection. No third-party code imported.

[Contre-épreuves documentaires](contre.py). Six copies altérées à tour de rôle ont été refusées par le lecteur du candidat. Les contrôles portent sur le retrait de copie, les bases des deux ISA, le binaire, la révision et le bilan. Les originaux restent intacts. Le contrôle tient compte des deux champs supplémentaires d'OVMF et de la conversion des tuples en tableaux JSON. / Six separate evidence mutations were rejected, covering copy removal, databases on both ISAs, binary, revision and verdict. Originals remain intact. The check accounts for two extra OVMF fields and JSON tuple conversion.
