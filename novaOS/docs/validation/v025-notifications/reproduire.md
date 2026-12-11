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
G=novaOS/docs/validation/v025-notifications
prefix=notifications-reproduction
for groupe in hotes net4 net3 paire; do
  (cd "$G" && shasum -a 256 -c SHA256SUMS)
  export LOT=$prefix-$groupe ARCHIVE=$DOSSIER/$groupe
  python3 -B "$G/campagne.py" preparer
  case $groupe in
    hotes) python3 -B "$G/campagne.py" hotes ;;
    net3|net4) python3 -B "$G/campagne.py" invite "$groupe" campagne ;;
    paire) python3 -B "$G/paire.py" ;;
  esac
  (cd "$G" && shasum -a 256 -c SHA256SUMS)
done
```

VM séquentielles, verrou exclusif réel sous OS-worktrees. Garder les lanceurs et manifestes figés. Une copie inactive par campagne et profil, originaux en lecture seule, empreintes et contrôles PK/KEK/db/dbx avant et après chaque démarrage, retrait sous verrou. Sur concurrence, écart ou échec, vérifier processus, journal et retrait avant reprise sur une entrée distincte. Ne pas supprimer le verrou d’autrui. Prévoir 25 Gio de travail en plus de la réserve de 30 Gio. Conserver et relire les preuves, vérifier consommateurs, images et dépendances des travaux suspendus avant de retirer les seuls intermédiaires de cette exécution.

Run VMs sequentially under the actual OS-worktrees exclusive lock. Freeze launchers and manifests. One inactive copy per campaign and profile, read-only originals, hashes and PK/KEK/db/dbx checks before and after each boot, removal under lock. On contention, deviation or failure verify processes, journal and cleanup before resuming with distinct inputs. Never remove another owner’s lock. Allow 25 GiB of workspace above the 30 GiB reserve. Preserve and verify evidence, check readers, images and suspended dependencies before removing only this run’s intermediates.

Conserver le dossier NET4 à 384 Mio jusqu’à la fin de `paire`. Le lanceur vérifie les empreintes des acteurs et noyaux, crée des copies exclusives pour 4 Gio et contrôle leur identité sur les deux exécutions. La matrice porte sur la RAM annoncée, sans pression forcée ni garantie de placement en mémoire haute.

Keep the 384 MiB NET4 directory until `paire` completes. The runner checks driver and kernel hashes, creates exclusive copies for 4 GiB and verifies their identity across both runs. Guest RAM sizes imply neither pressure nor high page placement.

## Relecture des preuves · Evidence checks

Relire depuis la même pointe documentaire et les sources mesurées des tests. La recette vérifie les empreintes des neuf fournisseurs dans le reçu commun. Les traces série doivent être intactes. Les variations de compteurs temporels, de pages et d’images entre reconstructions ne permettent pas de transférer une empreinte de lancement. Les 20 mutations de notifications par trace restent hors ligne.

Use the same documentation revision and measured test sources. The recipe checks the common receipt covering all nine suppliers. Preserve the original serial traces. Timings, placement and images can vary between builds. Verify hashes within each run. The 20 notification mutations per trace are offline checks.

```zsh
(cd "$G" && shasum -a 256 -c SHA256SUMS)
"$LAB" -B "$G/relire.py" "$DOSSIER" hotes net4 net3 paire
```

Le contrôle conjoint appelle [le lecteur des pages](../../../tests/vtd_natif/lire_pages.py) puis [celui des notifications](../../../tests/vtd_natif/lire_notifications.py). Une trace isolée se relit également comme suit. / The joint check runs both readers. To inspect one trace, use the matching privilege level and profile.

```zsh
"$LAB" -B novaOS/tests/vtd_natif/lire_notifications.py "$DOSSIER/net4/q35/serie.log" Ring3 net4
"$LAB" -B novaOS/tests/vtd_natif/lire_notifications.py "$DOSSIER/net3/arm/serie.log" EL0 net3
```
