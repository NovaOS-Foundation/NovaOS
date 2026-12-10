# Reproduire et relire · Build and verify

[FR](README.md) · [EN](README.en.md) · [Entrées vérifiées / Pinned tools](../v025-pcie-autonome/outils.sha256)

Depuis la racine physique de NovaOS Foundation à la pointe documentaire, utiliser les neuf magasins locaux complets et les objets historiques de l’intégrateur. Les scripts épinglent la révision mesurée et le reçu. Garder les mêmes outils Darwin, cibles Rust déjà installées, Rosetta, Cargo hors ligne, Python du banc, Limine et originaux inactifs qualifiés. Définir cinq variables absolues hors dépôt. `DOSSIER` désigne un dossier privé neuf existant pour les résultats, `LAB` le Python du banc, `LIM` l’archive Limine, `OEM` les inventaires DMAR antérieurs et `RAPPORTS` les rapports passifs vérifiés. Les deux derniers sont des entrées hors ligne requises pour les tests privés. Ne recueillir aucune donnée nouvelle. Choisir un préfixe de travail inédit.

Run from the physical Foundation NovaOS root at the documentation tip. Keep all nine local stores and historical integrator objects. The scripts pin the measured commit and receipt. Use the same Darwin tools, installed Rust targets, Rosetta, offline Cargo, lab Python, Limine and qualified inactive originals. Set five absolute paths outside Git. `DOSSIER` is an existing fresh private evidence directory, `LAB` the lab Python, `LIM` the Limine archive, `OEM` the previous DMAR inventories and `RAPPORTS` the verified passive reports. The last two are offline inputs for private tests. No new collection. Pick a fresh work prefix.

```zsh
set -eu
set -o pipefail
umask 077
cd -P .
export LAB LIM OEM RAPPORTS PYTHONDONTWRITEBYTECODE=1
: ${DOSSIER:?} ${LAB:?} ${LIM:?} ${OEM:?} ${RAPPORTS:?}
I=novaOS/docs/validation/v025-anneaux-invites
(cd "$I" && shasum -a 256 -c SHA256SUMS)
TMPDIR="$(cd ../../.. && pwd -P)/OS-build/NovaOS" python3 -B "$I/lancer.py" test
prefix=invites-relecture
for groupe in hotes net4 grand net3 voisins; do
  export LOT=$prefix-$groupe ARCHIVE=$DOSSIER/$groupe
  python3 -B "$I/lancer.py" preparer
  case $groupe in
    hotes) python3 -B "$I/lancer.py" hotes ;;
    net4|net3) python3 -B "$I/lancer.py" invite "$groupe" campagne ;;
    grand) python3 -B "$I/lancer.py" invite net4 campagne4g ;;
    voisins)
      python3 -B "$I/lancer.py" temoins
      python3 -B "$I/lancer.py" rejouer stockage
      python3 -B "$I/lancer.py" rejouer carte ;;
  esac
done
```

Le lanceur vérifie le manifeste avant et après. Il utilise le texte chargé en mémoire pour éviter une seconde lecture décalée de la commande principale. Garder les dépendances immuables pendant l’exécution. VM séquentielles exclusivement, verrou partagé réel dans OS-worktrees, copie inactive par campagne, contrôles des originaux et de PK/KEK/db/dbx avant et après, retrait sous verrou. Arrêter en cas de concurrence, de différence non admise ou de défaut de retrait. Sur échec vérifier le journal et l’état du verrou avant toute reprise. Ne jamais retirer le verrou d’autrui. Prévoir le pic et maintenir 30 Gio libres. Après vérification des preuves, contrôler lecteurs, dépendances des images et travaux suspendus avant de retirer uniquement les temporaires de ce préfixe.

The runner checks the manifest before and after execution. It runs the main command from the verified bytes in memory. Keep dependencies immutable throughout. Sequential VMs only. The lab uses the actual shared OS-worktrees lock, one inactive copy per campaign, original and PK/KEK/db/dbx checks before and after, and locked removal. Stop on contention, unexpected changes or failed cleanup. On failure check the journal and lock before resuming. Never remove another owner’s lock. Budget peak usage and keep 30 GiB free. After verifying evidence check readers, image dependencies and suspended work before removing only this prefix’s temporary products.

## Relecture sans VM · Offline checks

Remettre à disposition l’assemblage mesuré via `preparer.zsh` sous un autre nom si nécessaire. Définir `SYSTEM` sur sa racine absolue. Pour relire les preuves conservées, `DOSSIER` désigne cette fois leur racine. Les relecteurs historiques sont spécialisés explicitement aux identités courantes dans le processus. Les originaux restent inchangés.

If needed use `preparer.zsh` with fresh paths to reconstruct the measured assembly. Set `SYSTEM` to its absolute root. For archived evidence set `DOSSIER` to that evidence root. Historical readers use explicit current identities in memory. Their originals stay unchanged.

```zsh
export PYTHONPATH=$SYSTEM/novaOS/tests/ethernet_v1
"$LAB" -B "$I/bilan.py" "$DOSSIER" hotes net4 grand net3
"$LAB" -B "$I/temoins.py" stockage "$DOSSIER/voisins"
NOVA_PROFIL_RETRAIT_Q35=bail5 "$LAB" -B "$I/projection.py" "$DOSSIER/voisins"
```

Pour chaque série invitée, `relire.py SERIE Ring3|EL0 net4|net3` contrôle également les altérations hors ligne. Les condensats de journaux, PID, placements, horloges et certaines images peuvent varier entre campagnes. Vérifier les décisions et les identités internes à chaque exécution. Le rapport donne les empreintes des observations de cette campagne. Il ne distribue ni originaux ni images.

For each guest serial log, `relire.py LOG Ring3|EL0 net4|net3` also tests offline mutations. Log hashes, PIDs, placements, clocks and some images may vary across campaigns. Check decisions and identities within each run. Recorded hashes describe this run. Originals and images remain private.

Comparaison facultative avant nettoyage, sans démarrage. La base utilise une copie Git locale indépendante pour lire ses propres verrous. Le chemin temporaire commun des six constructions limite les différences de localisation. Pour les témoins dédiés, les racines diffèrent. Comparer les produits et conserver les résultats d’exécution séparément.

Optional comparison before cleanup, without booting. A separate local Git copy reads baseline locks. Six builds reuse a common temporary path to limit location changes. Dedicated witness builds use different roots. Compare products and keep execution results separate.

```zsh
LOT=$prefix ARCHIVE=$DOSSIER python3 -B "$I/lancer.py" comparer
```
