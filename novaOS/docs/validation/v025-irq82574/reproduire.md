# Recette Q35 · Q35 procedure

[FR](README.md) · [EN](README.en.md) · [Outils / Tools](../v025-pcie-autonome/outils.sha256) · [Retrait / Withdrawal](../v025-net5/README.md) · [Cas tardifs / Late events](../v025-net6/README.md)

Sur Darwin avec Rosetta, partir de la racine physique de NovaOS à la pointe documentaire. Utiliser les neuf dépôts Foundation locaux avec les objets historiques, Cargo hors ligne, les cibles installées et le Q35 inactif qualifié. La recette prend la révision mesurée dans `campagne.py`. Le lanceur spécialise en mémoire les recettes précédentes. Les adaptations portent sur les révisions, le profil de lecture, la régénération ABI et l'enchaînement des trois groupes. Il compare les ELF copiés avec les originaux du premier groupe. Le pilote et les sites TCG sont liés au binaire indiqué dans `observer_retrait.py`. Une différence impose de s'arrêter pour vérifier le désassemblage et le lecteur.

On Darwin with Rosetta, start at the physical NovaOS root at the documentation tip. Use all nine local Foundation stores with historical objects, offline Cargo, installed targets and the qualified inactive Q35 store. The runner pins the measured revision in `campagne.py` and specializes the historical recipes in memory for these revisions, observation profile, ABI regeneration and three groups. It compares both copied ELF files with the first build. The driver and TCG sites are bound to the binary in `observer_retrait.py`. Stop on mismatch and review disassembly and observer.

Chemins absolus privés préexistants / Existing private absolute paths

* `TOP` — parent commun de OS-build et OS-worktrees / common parent of OS-build and OS-worktrees
* `DOSSIER` — répertoire neuf réservé aux preuves / new directory reserved for evidence
* `LAB` — Python du laboratoire avec virt.firmware / lab Python with virt.firmware
* `LIM` — archive Limine 10.8.5 / Limine 10.8.5 archive
* `OEM`, `RAPPORTS` — inventaires DMAR et rapports passifs déjà vérifiés / verified prior DMAR inventories and passive reports

Réserver le banc, vérifier les processus et l'absence de verrou existant, maintenir 30 Gio libres et choisir un préfixe neuf. Figer les scripts jusqu'à la fin. Une seule VM à la fois, sous le verrou réel et avec une seule copie inactive par groupe. Contrôler PK, KEK, db et dbx avant et après chaque démarrage, y compris sur échec. Vérifier la chaîne des empreintes, le retrait sous verrou, la libération et les originaux. En cas d'écart, arrêter, préserver les preuves et examiner le banc sans toucher au verrou d'autrui.

Reserve the bench, check processes and lock availability, keep 30 GiB free and choose a fresh prefix. Freeze scripts throughout. One VM at a time under the shared lock, one inactive copy per group. Check PK, KEK, db and dbx before and after each boot including failures. Verify digest continuity, removal under lock, release and originals. Stop on discrepancies, retain evidence and investigate without disturbing anyone else's lock.

```zsh
set -eu
set -o pipefail
umask 077
cd -P .
: ${TOP:?} ${DOSSIER:?} ${LAB:?} ${LIM:?} ${OEM:?} ${RAPPORTS:?}
export TOP LAB LIM OEM RAPPORTS PYTHONDONTWRITEBYTECODE=1
export GIT_NO_REPLACE_OBJECTS=1 GIT_NO_LAZY_FETCH=1 GIT_ALLOW_PROTOCOL=file
Q=novaOS/docs/validation/v025-irq82574
V=novaOS/tests/vtd_natif
export ID=irq82574-reproduction PREUVES=$DOSSIER/q35
export LOT=$ID-hotes ARCHIVE=$DOSSIER/hotes
(cd "$Q"; shasum -a 256 -c SHA256SUMS; shasum -a 256 -c LANCEMENT)
python3 -B "$Q/campagne.py" preparer
python3 -B "$Q/campagne.py" hotes
"$LAB" -B "$Q/hotes.py" "$ARCHIVE" >"$DOSSIER/lecture-hotes.json"
python3 -B "$Q/campagne.py" campagne
(cd "$Q"; shasum -a 256 -c SHA256SUMS; shasum -a 256 -c LANCEMENT)
```

Relecture hors VM avant nettoyage / Offline review before cleanup

```zsh
export NOVA_PROFIL_RETRAIT_Q35=irq82574
export PYTHONPATH=$TOP/OS-build/NovaOS/$ID-complet/system/novaOS/tests/ethernet_v1
"$LAB" -B "$Q/campagne.py" relire "$PREUVES" | cmp - "$PREUVES/resultats.json"
"$LAB" -B "$V/lire_avis_82574.py" "$PREUVES" | cmp - "$PREUVES/avis.json"
"$LAB" -B "$Q/projection.py" "$PREUVES" "$ARCHIVE" >"$DOSSIER/projection.json"
```

Comparer à `resultats.json` pour la même archive. Sur un nouveau passage, défis, temps, adresses, hachages de traces, comptes IRQ et entrelacements peuvent varier. Exiger les contrôles des lecteurs et l'identité des binaires entre points mémoire. Conserver les preuves minimales vérifiées et retirer les intermédiaires uniquement après contrôle des dépendances.

Compare with `resultats.json` for the same archive. New runs may vary in challenges, timings, addresses, trace digests, IRQ counts and interleaving. Require the reader checks and identical binaries across RAM sizes. Retain verified minimal evidence and remove intermediates only after checking dependencies.
