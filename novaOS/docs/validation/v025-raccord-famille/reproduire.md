# Rejouer le raccord / Reproduce ring setup

[Français](README.md) · [English](README.en.md) · [Recette / Recipe](qualifier.zsh)

| Dépôt / Repository | Révision / Revision |
|---|---|
| NovaOS base | `fb8bad276c91077371eb95243d60472b31955efa` |
| NovaOS import PHY | `6134e31c675f7dfc8c393331bbb31b950d114885` |
| NovaOS mesure / measured | `0c80b211615222116a5166f19c37e13131211db0` |
| NovaKernel | `22104022e1666f8262b17a5d2ddda0817c0caaf4` → `c05bd53625aeaa4c105df13bcbb33488677d3a75` |
| NovaDrivers | `1f06b218a384a04feb01ea3ddfb92acab393b17d` → `e4f86417a1c883184ce6ae2ea537f3563861a077` |
| NovaNet | `2ec802c3eac30bafda509eaa32a383b2714567de` |

Le commit documentaire contient ces lecteurs après mesure. Depuis cette révision, utiliser les neuf magasins locaux avec leur historique et les objets auxiliaires de l’intégrateur. Les clones et assemblages sont privés. Aucun accès réseau, installation, firmware ni VM requis. Deux inventaires privés préexistants sont obligatoires pour les deux contrôles isolés. En leur absence, les consigner comme non exécutés. Ne faire aucune nouvelle collecte.

The documentation commit adds these readers after measurement. Run there with nine local stores, history and auxiliary integrator objects. Clones and assemblies stay private. No network, installation, firmware or VM required. Two existing private inventories are needed for the separate inventory tests. If unavailable, mark those tests as unexecuted. Do not collect new data.

Darwin ARM64 27.2.1, Rosetta x86_64, Rust stable 1.99.1, Python 3.15.3, LLVM, cibles Darwin et nues déjà présentes / preinstalled Darwin and bare targets. Utiliser les chemins physiques et deux destinations neuves. Démarrer avec 50 Gio disponibles, surveiller la réserve de 30 Gio. Conserver les preuves, contrôler leurs empreintes et les dépendances avant tout nettoyage. En cas d’échec de construction, le script replace l’assemblage de comparaison avant de propager l’erreur.

Use physical paths and fresh destinations. Start with 50 GiB free and monitor the 30 GiB reserve. Keep evidence, verify hashes and check dependencies before cleanup. On build failure the comparison helper moves its assembly back before propagating the error.

```zsh
# Racine de NovaOS / NovaOS root
cd -P .
t=$(cd ../../.. && pwd -P)
d=novaOS/docs/validation/v025-raccord-famille
(cd "$d" && shasum -a 256 -c SHA256SUMS)
export LOT=raccord-rejeu-01
export ARCHIVE="$t/OS-archives/$LOT"
export OEM="$t/OS-archives/inventaires-vtd-20261201"
export RAPPORTS="$t/OS-archives/v025-courtier-passif/physique/rapports"
zsh "$d/qualifier.zsh"
```

La recette rassemble les commandes exercées par étapes. Elle omet les essais préparatoires et l’arrêt initial de la construction générale sur E0432. Elle reproduit directement le défaut avec les mêmes options d’édition de liens. Un premier assemblage préparatoire a refusé le décalage entre les verrous de la copie de travail et la révision demandée. Utiliser un clone local dédié, comme ici. L’assembleur vérifie les neuf fournisseurs avant délégation. La compilation isolée couvre le parent de l’introduction, l’introduction, la base, la correction et le candidat. Les deux erreurs E0432 attendues sont exigées. Aucune tolérance ajoutée aux recettes historiques.

The recipe gathers commands exercised in stages, omitting preliminary runs and the first full build that stopped at E0432. It reproduces the failure directly with the same link options. An exploratory assembly refused mismatched checkout locks and revision. Use a dedicated local clone as shown. The assembler checks all nine providers before delegation. Standalone builds cover the introducing parent, introduction, baseline, fix and candidate. Both expected E0432 errors are required. Historical recipes are unchanged.

[Identité / Identity](identite.json) compare les périmètres, modes et contenus. [Produits / Products](produits.json) compare le point d’entrée, les segments ELF PT_LOAD et les produits sans symboles au même chemin de construction. [Résultats / Results](resultats.json) résume les observations de chaque ISA et donne les empreintes des journaux conservés en privé. Les lecteurs refusent les écarts de séquence et confrontent les soldes aux attentes. Les durées, chemins et défis variables peuvent changer les empreintes entre campagnes. Vérifier les identités **dans** chaque campagne.

Identity compares paths, modes and contents. Products compares entry points, ELF PT_LOAD segments and stripped outputs at the same build path. Results records per-ISA observations and hashes of private logs. Readers reject sequence mismatches and compare balances to expectations. Timing, paths and challenges can change hashes across runs. Verify identities **within** each run.

```zsh
export PYTHONPATH="$t/OS-build/NovaOS/$LOT/system/novaOS/tests/ethernet_v1"
/opt/homebrew/bin/python3 -B "$d/relire_lot.py" "$ARCHIVE" | cmp - "$ARCHIVE/resultats.json"
/opt/homebrew/bin/python3 -B "$d/produits.py" "$t/OS-build/NovaOS/$LOT" | cmp - "$ARCHIVE/produits.json"
```
