# Reproduire et contrôler · Reproduce and verify

[FR](README.md) · [EN](README.en.md) · [Outils / Tools](../v025-pcie-autonome/outils.sha256) · [Entrées du lanceur / Runner inputs](../v025-anneaux-invites/SHA256SUMS)

Depuis la racine physique de NovaOS à cette pointe documentaire, utiliser les neuf magasins Foundation complets et les objets historiques de l’intégrateur. Le lanceur assemble la révision mesurée, vérifie les outils et reprend les scripts historiques en mémoire, avec les substitutions explicites de `campagne.py`. Le lecteur exige le reçu épinglé. Utiliser Darwin avec Rosetta, les cibles Rust déjà installées, Cargo hors ligne et les deux profils inactifs qualifiés. Définir cinq chemins absolus privés. `DOSSIER` est une racine de preuves neuve existante, `LAB` le Python du banc incluant virt.firmware, `LIM` l’archive Limine, `OEM` les inventaires DMAR antérieurs et `RAPPORTS` les rapports passifs vérifiés. Ne faire aucune nouvelle collecte. Choisir un préfixe inédit.

Run from the physical NovaOS root at this documentation tip. Use all nine local Foundation stores and historical integrator objects. The runner assembles the measured revision, verifies tools and runs the pinned historical commands in memory with the explicit substitutions in `campagne.py`. Verification requires the pinned receipt. Use Darwin with Rosetta, existing Rust targets, offline Cargo and the two qualified inactive profiles. Set five absolute private paths. `DOSSIER` is an existing fresh evidence root, `LAB` the lab interpreter including virt.firmware, `LIM` the Limine archive, `OEM` prior DMAR inventories and `RAPPORTS` verified passive reports. No new collection. Pick a fresh prefix.

```zsh
set -eu
set -o pipefail
umask 077
cd -P .
: ${DOSSIER:?} ${LAB:?} ${LIM:?} ${OEM:?} ${RAPPORTS:?}
export LAB LIM OEM RAPPORTS PYTHONDONTWRITEBYTECODE=1
G=novaOS/docs/validation/v025-pages-anneaux
prefix=pages-reproduction
for groupe in hotes net4 net3 grand voisins paire; do
  (cd "$G" && shasum -a 256 -c SHA256SUMS)
  export LOT=$prefix-$groupe ARCHIVE=$DOSSIER/$groupe
  python3 -B "$G/campagne.py" preparer
  case $groupe in
    hotes) python3 -B "$G/campagne.py" hotes ;;
    net3|net4) python3 -B "$G/campagne.py" invite "$groupe" campagne ;;
    grand) python3 -B "$G/campagne.py" invite net4 campagne4g ;;
    paire) python3 -B "$G/paire.py" ;;
    voisins)
      python3 -B "$G/campagne.py" temoins
      python3 -B "$G/campagne.py" rejouer stockage
      python3 -B "$G/campagne.py" rejouer carte ;;
  esac
  (cd "$G" && shasum -a 256 -c SHA256SUMS)
done
SYSTEM="$(cd ../../.. && pwd -P)/OS-build/NovaOS/$prefix-voisins/system"
```

VM séquentielles, verrou exclusif réel sous OS-worktrees. Garder les lanceurs et manifestes figés. Une copie inactive par campagne et profil, originaux en lecture seule, empreintes et contrôles PK/KEK/db/dbx avant et après chaque démarrage, retrait sous verrou. Sur concurrence, écart ou échec, vérifier processus, journal et retrait avant reprise sur une entrée distincte. Ne pas supprimer le verrou d’autrui. Prévoir 25 Gio de travail en plus de la réserve de 30 Gio. Conserver et relire les preuves, vérifier consommateurs, images et dépendances des travaux suspendus avant de retirer les seuls intermédiaires de cette exécution.

Run VMs sequentially under the actual OS-worktrees exclusive lock. Freeze launchers and manifests. One inactive copy per campaign and profile, read-only originals, hashes and PK/KEK/db/dbx checks before and after each boot, removal under lock. On contention, deviation or failure verify processes, journal and cleanup before resuming with distinct inputs. Never remove another owner’s lock. Allow 25 GiB of workspace above the 30 GiB reserve. Preserve and verify evidence, check readers, images and suspended dependencies before removing only this run’s intermediates.

La campagne `grand` reconstruit hors du répertoire de 384 Mio. Pour isoler la taille mémoire, `paire` exige les sorties originales de `net4` et leurs empreintes mesurées. Elle les copie en création exclusive dans un assemblage neuf et les vérifie avant et après utilisation. Les deux nouveaux journaux doivent avoir les mêmes entrées binaires que `net4`. Conserver ces sorties jusqu’à la fin de `paire`.

The `grand` run rebuilds in a different directory. To isolate memory size, `paire` requires the original `net4` products and their measured hashes. It copies them into a fresh assembly with exclusive creation, checks them before and after use and requires the same binary inputs in the two new logs. Retain the `net4` products until `paire` finishes.

## Relecture hors ligne · Offline verification

Pour relire une archive existante, redéfinir `DOSSIER` et utiliser comme `SYSTEM` l’assemblage mesuré, recréé au besoin par `preparer` sous un autre nom. Lancer les deux commandes avec le Python du banc. Le test conjoint des hôtes et invités détecte aussi une collision de modules historiques. Les journaux, horloges, placements et images peuvent varier. Comparer les décisions, puis vérifier les empreintes **à l’intérieur de chaque campagne**.

For an existing archive, reset `DOSSIER` and use the measured assembly as `SYSTEM`, rebuilding it with `preparer` under a fresh name if needed. Run both commands with lab Python. The combined host and guest check also detects historical module name collisions. Logs, clock readings, placements and images may vary. Compare decisions and verify hashes **within each run**.

```zsh
"$LAB" -B "$G/relire.py" "$DOSSIER" hotes net4 net3 grand paire
PYTHONPATH="$SYSTEM/novaOS/tests/ethernet_v1" NOVA_PROFIL_RETRAIT_Q35=bail5 \
  "$LAB" -B "$G/projection.py" "$DOSSIER/voisins"
```
