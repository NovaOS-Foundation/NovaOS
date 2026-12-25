# Reproduire le lot 3 / Replaying lot 3

[FR](README.md) · [EN](README.en.md) · [Outils / Tools](outils.sha256)

## Relecture locale / Local review

Depuis la racine NovaOS de revue, vérifier les pièces versionnées et recalculer la dispersion sans VM. Le JSON contient les trois durées par taille et par cycle. Les empreintes de journaux identifient les originaux privés. Cette opération ne rejoue ni leurs lecteurs ni le matériel.

From the review root, verify tracked evidence and recompute dispersion without a VM. JSON includes three durations per size and cycle. Serial hashes identify private originals. This step does not run the original log readers or any hardware.

```sh
D=novaOS/docs/validation/v025-net3
(cd "$D" && shasum -a 256 -c SHA256SUMS)
python3 -B "$D/table.py" "$D/resultats.json" | cmp - "$D/mesures.md"
(cd novaOS/docs/audit-architecture-030 && shasum -a 256 -c remise.sha256)
```

## Laboratoire / Lab

Mac16,5, 128 Gio / GiB, macOS 27.2.1, Darwin 27.2 ARM64, Rosetta x86_64, Rust et Cargo 1.99.1, LLVM rustc 23.1.1, Python 3.15.3, virt-firmware sous Python 3.12.16, QEMU 11.1.4. Q35 max,-x2apic et ArmVirt cortex-a72 GICv2, TCG, 384 Mio / MiB, 1 vCPU, `-nic none`.

Utiliser les neuf dépôts voisins verrouillés, les objets historiques auxiliaires, le cache Cargo hors ligne, les cibles Darwin et bare metal des deux ISA et les magasins inactifs qualifiés du laboratoire. Conserver les emplacements du laboratoire. Les sommes locales ne sont pas signées. L'avertissement de chargement libLLVM.dylib de rust-objcopy pendant la préparation n'a pas empêché les constructions et démarrages vérifiés. Aucun outil installé. La version Python principale du lot 2 était 3.15.2.

Use the nine pinned sibling stores, historical local objects, offline Cargo cache, both Darwin and bare metal targets and authorised inactive stores in the existing lab layout. Local sums are unsigned. The rust-objcopy libLLVM.dylib loading warning during preparation did not prevent the verified builds and boots. No tool was installed. Lot 2 used primary Python 3.15.2.

Exporter les chemins absolus déjà admis du [lot 2](../v025-net2/reproduire.md). Export the previously admitted absolute paths.

| Variable | FR | EN |
|---|---|---|
| TOP | Parent physique de OS-build et OS-worktrees | Physical parent of OS-build and OS-worktrees |
| LAB | Python du banc virt-firmware | Lab Python with virt-firmware |
| LIM | Archive locale Limine 10.8.5 | Pinned local tarball |
| OEM | Archives ACPI privées des deux PC | Private ACPI inputs |
| RAPPORTS | Rapports passifs privés des trajets | Private passive path reports |

Choisir un ID libre, y compris les suffixes -direct, -net2 et -temoin. Le [script](rejouer.zsh) regroupe les phases exécutées séparément. Syntaxe et pièces vérifiées. Le script consolidé n'a pas fait l'objet d'une seconde campagne intégrale. Exiger les mêmes verrous que 285aa172. Les témoins direct f14662eb et net2 52ee1d16 emploient chacun leur propre contrôleur d'assemblage isolé. Le premier essai avec les verrous courants a été refusé comme attendu pour les anciennes sources. L'orchestrateur hôte lit les sorties avec chaque lecteur d'origine. Le dernier témoin exerce `--net2` sur 285aa172.

Choose a fresh ID including the three suffixes. The script combines separately executed phases. Syntax and artefacts checked. No second end-to-end campaign of the combined script. Require the same locks as 285aa172. Direct and net2 use isolated copies of their respective assembly controllers after the current locks correctly refused old sources. Host orchestration uses each original reader. The final witness exercises `--net2` on 285aa172.

```sh
ID=net3rejeu01 zsh "$D/rejouer.zsh"
```

Prévoir 50 Gio disponibles au départ et surveiller la réserve permanente de 30 Gio. Une copie par campagne et profil inactif, sous verrou partagé pour chaque accès. Contrôler PK, KEK, db et dbx avant et après chaque démarrage, absentes sur ArmVirt. Q35 accepte en plus les seules initialisations certdb=04000000 et VendorKeysNv=01. Exiger la chaîne de journaux, le retrait de chaque copie et l'identité des originaux. Sur erreur ou interruption, suspendre, vérifier processus, verrou et magasins avant reprise. Préserver les journaux. Ne jamais modifier les originaux.

Start with 50 GiB free and monitor the permanent 30 GiB reserve. One copy per campaign and inactive profile, shared lock for every access. Verify PK, KEK, db and dbx before and after each boot, all absent on ArmVirt. Only Q35 additionally accepts the two initialisations above. Require continuous records, copy removal and unchanged originals. On failure or interruption stop and check processes, lock and stores before resuming. Preserve logs. Never modify originals.

Les sorties privées se trouvent sous OS-build/NovaOS/ID/evidence. Comparer les contrats et soldes, identifier les nouveaux binaires et mesurer de nouveau les temps. Les empreintes de construction, journaux et mesures peuvent varier. Archiver les preuves minimales, vérifier leur relecture, contrôler les dépendances avant le nettoyage limité aux quatre répertoires créés. Ne conserver aucune image reproductible par défaut.

Private output is under OS-build/NovaOS/ID/evidence. Compare contracts and balances, identify new binaries and measure times again. Build hashes, logs and timings can vary. Archive and verify minimal evidence, check dependencies before cleaning only the four new directories. Do not retain reproducible images by default.

## Références / References

[Révisions, passages et limites / Revisions, locations and limits](../v025-net2/reproduire.md) · [Empreintes / Hashes](../v025-net2/lectures.sha256). Linux e1000e et FreeBSD em pour DD, Linux alx et FreeBSD alc pour le consommateur et les synchronisations, EDK II PciIo pour la portée de Unmap. Aucun code importé. Ces mécanismes éclairent les représentations. Ils ne certifient aucun des deux PC.

Linux e1000e and FreeBSD em inform DD. Linux alx and FreeBSD alc inform consumer indices and synchronisation. EDK II PciIo bounds the meaning of Unmap. No code imported. These references do not certify either PC.
