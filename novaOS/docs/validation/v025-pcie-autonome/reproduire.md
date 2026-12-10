# Reproduction · Replay

[FR](README.md) · [EN](README.en.md) · [Recette complète / full recipe](rejouer.zsh) · [Références / references](sources.md)

## Entrées / Inputs

Depuis la racine de l’intégrateur de revue, avec les neuf magasins locaux complets, les objets auxiliaires historiques, les inventaires privés antérieurs, Rust et dépendances déjà présents hors ligne. Le script assemble explicitement `c35e55964afb4134a7911ac7976cf64718d09d21`, conserve le reçu et utilise les commandes contrôlées depuis cette projection. Les tests de chaîne et d’assemblage utilisent les mêmes verrous dans la revue. Vérifier les [outils](outils.sha256). Hôte macOS arm64 27.2.1, Rust/Cargo 1.99.1, LLVM objcopy 23.1.7, Python de construction 3.15.3, Python du banc 3.12.16, Limine 10.8.5. Le Python de construction a changé depuis PCIe lot 1. L’avertissement historique de rust-objcopy sur libLLVM concerne le retrait des informations de débogage. La recette vérifie séparément le succès de llvm-objcopy pour le noyau du relais. Aucune installation.

Run at the review integrator root with all nine complete local stores, historical auxiliary objects, earlier private inventories, offline Rust inputs and the approved inactive lab firmware. Assembly pins the measured revision above. The review uses identical locks. Check tool hashes. Build Python changed since lot 1. The historical rust-objcopy debug stripping warning is recorded. The handover kernel uses a separately checked llvm-objcopy command.

## Exécution / Execution

Réserver le banc avant tout démarrage. TOP désigne StudioProjects, ID un nom simple inédit sous OS-build/NovaOS, PREUVES un dossier privé durable inédit hors des temporaires. LAB désigne le Python du banc, LIM l’archive source Limine, OEM et RAPPORTS les deux inventaires privés du contrôle des trajets. Fournir des chemins absolus. Ne pas lancer deux campagnes à la fois.

Reserve the lab first. TOP is StudioProjects. Use a fresh simple ID and a fresh durable private PREUVES directory outside temporary builds. LAB is the lab interpreter, LIM the Limine source archive, OEM and RAPPORTS the two private path inventories. Supply absolute paths. Run serially.

```sh
export TOP ID PREUVES LAB LIM OEM RAPPORTS
R=novaOS/docs/validation/v025-pcie-autonome
(cd "$R" && shasum -a 256 -c SHA256SUMS)
zsh "$R/rejouer.zsh"
```

La recette rassemble les commandes exercées par étapes. Son enveloppe a été vérifiée syntaxiquement. Les deux campagnes par transport utilisent chacune une seule copie inactive, créée, contrôlée et retirée sous le verrou commun `OS-worktrees/.qualification-utilitaires-exclusive.lock`. Même discipline pour les témoins historiques et Ethernet. PK, KEK, db, dbx contrôlés avant et après chaque démarrage, originaux inchangés. Sur Q35 seules les initialisations supplémentaires certdb=04000000 et VendorKeysNv=01 sont admises. ArmVirt utilise GICv2. Au moindre écart arrêter, conserver les preuves et vérifier la fermeture avant toute reprise. Ne jamais retirer un verrou étranger. Garder 30 Gio libres au minimum. La recette demande une marge initiale de 50 Gio disponibles.

The script combines commands exercised in stages. Its wrapper was syntax checked. Each campaign uses one inactive copy under the shared lock above, including creation, checks and removal. Apply the same discipline to historical and Ethernet controls. Check the four protected databases around each boot, unchanged originals and only the stated extra Q35 initializations. ArmVirt uses GICv2. Stop on discrepancies, retain evidence and confirm closure before resuming. Never remove another owner’s lock. Maintain at least 30 GiB free with 50 GiB initially available.

## Relecture indépendante / Independent replay

```sh
python3 -B "$R/relire.py" "$PREUVES" > "$PREUVES/relecture.json"
cmp "$R/mesures.json" "$PREUVES/relecture.json"
python3 -B "$R/regression.py" "$PREUVES"
"$LAB" -B "$R/temoins.py" "$PREUVES" > "$PREUVES/relecture-temoins.json"
cmp "$R/temoins.json" "$PREUVES/relecture-temoins.json"
```

Le lecteur suit les dix bornes historiques avec les oracles existants, puis trois bornes conditionnelles. Il reconstruit les pages, les séquences de traduction et les groupes de remappage dans leur intervalle, compare les commandes, les soldes et les données complètes. Le journal de fin distingue le statut à l’échéance et celui après la pause QMP. Les temps, handles et chemins peuvent varier. Tout autre écart de verdict ou de comptage demande examen. Les nombres de remappages et d’IRQ restent distincts. Le contrôle des anciens profils utilise la clé historique decision. Le lecteur Ethernet doit employer LAB pour les modules de vérification du firmware.

The reader checks ten historical boundaries using existing oracles, then three conditional boundaries. It reconstructs pages, translations and remap groups in order and compares commands, balances and complete data. Final logging separates expiry from the post-QMP sample. Times, handles and paths can vary. Investigate any changed verdict or count. Remaps and handled IRQs remain distinct. The historical reader uses the decision field. Ethernet replay requires LAB for firmware verification dependencies.

Après vérification des résultats, empreintes et restauration Git, contrôler processus, verrous, lecteurs, liens et dépendances des images avant de retirer uniquement le temporaire de cet ID. Conserver les preuves privées, sans archiver les images reproductibles. En cas d’échec avant collecte, garder les journaux et contrôles disponibles avant tout nettoyage. Les empreintes des exécutables mesurés sont des repères de provenance. Un changement de chemin peut changer les octets et doit être consigné.

After checking results, hashes and Git recovery, inspect processes, locks, consumers, links and image dependencies before removing only this ID’s temporary output. Retain private evidence and omit reproducible images. Preserve available logs and controls if collection fails. Measured binary hashes establish provenance. Record any path-dependent differences.
