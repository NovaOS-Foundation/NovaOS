# Rejouer le lot Ethernet 5 · Reproducing Ethernet lot 5

[Français](README.md) · [English](README.en.md)

## Entrées / Inputs

Darwin ARM64, Rosetta, outils du [manifeste PCIe 2](../v025-pcie-autonome/outils.sha256), magasins inactifs et neuf dépôts voisins aux révisions des verrous. Le chemin du laboratoire et ses originaux sont ceux du banc Foundation. Conserver les objets historiques auxiliaires du registre. Travailler depuis la racine de l’intégrateur à la pointe de revue. Les scripts assemblent hors ligne la révision mesurée `34275a0c8acf09265246a26d157ada38e5a36a81`. Le reçu attendu est `0403f39bbf4b20ac770e1aeddafef01fc23c1c777d2e120e015e8500dcc7d8f9`.

Use the existing authorized Darwin lab with Rosetta, the pinned tools, inactive firmware stores, nine locked neighbours and local historical objects. Start at the integrator review checkout. Both recipes assemble the measured commit offline. LAB names the existing lab Python, LIM the pinned Limine source archive. OEM and RAPPORTS name the existing private offline inventories. TOP contains OS-build and OS-worktrees. Choose fresh IDs and absolute output directories on the private archive. The parent of each output must exist.

## Exécution séquentielle / Sequential runs

Définir TOP, LAB, LIM, OEM, RAPPORTS et ARCHIVE (répertoire privé neuf). Choisir un identifiant inédit pour chaque reprise. Vérifier la disponibilité réelle du banc avant chaque commande. Garder au moins 30 Gio libres, prévoir 20 Gio de marge supplémentaire. Une seule campagne à la fois.

```zsh
set -eu
umask 077
export TOP LAB LIM OEM RAPPORTS PYTHONDONTWRITEBYTECODE=1
R=novaOS/docs/validation/v025-net5
(cd "$R" && shasum -a 256 -c SHA256SUMS)
ID=net5-a PREUVES="$ARCHIVE/ethernet" zsh "$R/rejouer.zsh"
ID=net5-b PREUVES="$ARCHIVE/temoins" "$LAB" -B "$R/regressions.py" executer
```

Le lanceur vérifie les empreintes des outils. Avant tout démarrage, le contrôle du pilote recherche son ELF séparé, compare son empreinte et vérifie son implantation unique dans le noyau. L’absence de cet ELF doit arrêter la préparation. La première commande de campagne consolide les opérations exécutées séparément le 10 décembre. Construction Cargo release hors ligne, profil vtd-natif-q35, puis charge du même ELF pour les deux campagnes. Dans chaque assemblage, le lanceur contrôlé exécute respectivement `bail_q35.py campagne` et `memoire_bail.py campagne`. Le second change la mémoire et relève la capacité via QMP. Les témoins reprennent des blocs entiers de la recette PCIe 2 épinglée et ses lecteurs avec les deux révisions attendues actualisées. Les lectures DMAR et trajets portent sur les pièces privées déjà conservées.

Tool hashes, the separate driver ELF and its unique embedding are checked before boot. Missing ELF must stop preparation. The first wrapper consolidates separately executed steps. It builds once and reuses the ELF with an identical receipt. QMP measures the larger memory points. The second wrapper selects whole blocks of the pinned PCIe 2 recipe. Historical readers check the measured integrator and kernel identities. The two offline machine inventories are required for host gates. Run sequentially, with exclusive access and at least 50 GiB free before starting.

Le banc contrôle chaque accès aux copies inactives sous le verrou commun et les bases avant/après chaque démarrage. Sur interruption, suspendre, vérifier propriétaire et processus, préserver les observations partielles, contrôler le magasin et les originaux sous exclusion avant toute clôture. Un journal absent invalide le passage. Ne jamais retirer un verrou étranger. Après validation, conserver les reçus, preuves filtrées, traces privées, sommes et commandes. Retirer uniquement les intermédiaires du lot dont les dépendances ont été vérifiées.

The shared lock protects inactive copies and the checks around every boot. On interruption, stop, verify ownership and readers, preserve partial evidence, check the store and originals under exclusion. A missing journal excludes the boot. Respect foreign locks. Verify the archive and dependencies before removing only expendable outputs from this run.

## Relecture hors VM / Offline review

S désigne l’assemblage contrôlé à la révision mesurée, TEMP un répertoire privé de travail sous OS-build. F et H désignent les dossiers de preuves des deux campagnes, G celui des témoins. Pour la recette ci-dessus, utiliser respectivement `ethernet/complet/preuves`, `ethernet/matrice/preuves` et `temoins` sous ARCHIVE. Pour la livraison du 10 décembre, utiliser `f/preuves`, `h/preuves` et `g` dans le relevé privé.

Set S to the measured assembly, TEMP to a private OS-build scratch directory, F/H to the two evidence directories and G to the witness directory. Use the reviewed offline readers at the integrator root.

```zsh
export TMPDIR="$TEMP" NOVA_PROFIL_RETRAIT_Q35=bail5
export PYTHONPATH="$S/novaOS/tests/ethernet_v1"
"$LAB" -B "$R/rapprocher.py" "$F" "$H" > "$TEMP/resultats.json"
"$LAB" -B novaOS/tests/vtd_natif/test_relire_bail.py "$F"
unset NOVA_PROFIL_RETRAIT_Q35
"$LAB" -B "$R/regressions.py" relire "$G" > "$TEMP/temoins.json"
cmp "$R/resultats.json" "$TEMP/resultats.json"
cmp "$R/temoins.json" "$TEMP/temoins.json"
```

Pour reproduire les deux acceptations indues de 34275a0c, lancer depuis la racine de revue la version initiale des 26 mutations avec le lecteur de l’assemblage mesuré. Le contrôle doit sortir en erreur en nommant les deux altérations acceptées. Pour le lecteur corrigé, les 30 mutations doivent être refusées.

To reproduce the two incorrect acceptances, run the initial 26 mutations with the measured reader. Expect failure naming both mutations. The reviewed reader must reject all 30.

```zsh
set -o pipefail
git show b5fe113c1342717c2f83f89ea5ab4647e9d82d43:novaOS/tests/vtd_natif/test_relire_bail.py |
  NOVA_PROFIL_RETRAIT_Q35=bail5 PYTHONPATH="$S/novaOS/tests/vtd_natif" "$LAB" -B - "$F"
```

Les deux comparaisons exactes concernent la relecture des traces archivées. Un nouveau démarrage produit ses propres temps, empreintes et compteurs. Exiger les invariants des lecteurs et l’identité des entrées au sein de la comparaison. Conserver toute différence.

Exact comparisons apply to archived observations. Fresh boots have their own timing, hashes and counts. Require the reader invariants and paired input identity, and record differences.
