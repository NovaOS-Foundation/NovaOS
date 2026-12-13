# v0.25.0 · AGT001 · Recette et preuves / Reproduction and evidence

[FR](README.md) · [EN](README.en.md) · [JSON](resultats.json) · [Contrôles / Checks](verifier.py)

## Révisions locales / Local revisions

| Élément / Item | Git |
|---|---|
| NovaOS, base v5 | `a76161ee2e5766d3e3f77a96ee2ef59edc70447b` |
| projection_invitee · PE | `cbdab75f64ce01c8014470ebf688b2341fc5a23c` |
| depot_invite · BSP | `9df2242cabd73b1fcd1f90c5df11943ffa8b1961` |
| preuves_invitees · lecteurs / readers | `1941bf4774293b7ef1a0c84ba7491f0bcebf0a17` |
| NovaKernel, base | `5bfa0331eb14a83cca7db71db37523427254724f` |
| NovaKernel, partagé / shared | `c0b237afa22a8c311295fe951294ccedcb6e8677` |
| NovaDrivers | `7929b2b5ab7454f6ccdde8e34993b20811839247` |
| NovaNet | `bf3f5920e43b8e17a1a4924e844ef6739a362742` |
| NovaOS, premier candidat / first candidate | `a408c0698c615b50945208afb0aeac08d49fc5c3` |
| NovaOS, produit corrigé / corrected build | `a16fae5324738bc42b8ac06dc8c6abd03dd0f11e` |
| NovaOS, consolidation | `bf0fc86cf3ca1fe0de87b994b34ea0abb163d292` |

Les trois contributions ont le même parent NovaOS v5 et ont été reprises par contenu contrôlé sur `codex/ethernet-pcie-v025`. Seul le verrou NovaKernel change parmi les neuf. Les lecteurs et la documentation postérieurs au produit ne figurent pas dans l’invité.

All three contributions share the v5 NovaOS parent. Integration on `codex/ethernet-pcie-v025` checked their contents. Only the NovaKernel lock changed among nine. Later consolidation and documentation are outside the guest.

| Objet / Artifact | SHA-256 |
|---|---|
| components/novakernel.lock.json | `87692dc2dfbada723c987e94a890a42ba9d9e9d7ba2d921bac2dc43049402dad` |
| PE · relais-2.efi | `75d299600d991153fff2e7a414984755b30fb25c7e9667be33689f489ee77a06` |
| acteur.elf | `ac40facbdcd6a07defbdfec837ffbf6f64e6e0a2ebec8e98d0766c8c5da814c3` |
| Initial · novaos | `d7f870a4c81bd28387b830879f07f9bf5f8b19d9c072c071cc258c914c4ed88a` |
| Initial · NOVAOS.ELF | `cae89922445e6b6696613ced8bb42057d39126833444ad3183a9d8461463489b` |
| Initial · v5 #PF · serie.log | `f5034152c3768965025d95f5aacf8d2596ade453793a49bf47c857ac767baf13` |
| Corrigé / Corrected · novaos | `4007df26d628836dc690ea1914f37cd98e6844a2ec80ee8f74a72963f19d3d19` |
| Corrigé / Corrected · NOVAOS.ELF | `5f79d8f669125c8a6c6d8ba7b83721af738d98d76795751b59a9a1581e56d9d6` |
| resultats.json | `01c69b84fc3ec71675261400e0c21fb6f7064213d0ddf7c314f311b969ac0373` |
| MANIFESTE · 724 fichiers / files | `dc9b5f72c07c3b5564f20addc9778b8ad388296327e03ae12258b885510392d7` |

## Relecture hors ligne / Offline verification

Depuis la remise documentaire NovaOS, employer l’archive privée `OS-archives/v025-agents-1213` et les références antérieures résolues par le lecteur. Les journaux du premier candidat sont sous `initial/`. Dans chaque série, conserver `empreintes`, `retrait.json`, les paramètres, les traces et les contrôles du magasin. Les refus sur copies se trouvent dans `mutations-*.json`. Le lecteur n’exécute aucun fichier archivé.

From the documentation checkout, use the private archive and the earlier references resolved by the reader. First-candidate evidence lives under `initial/`. Preserve per-series hashes, `retrait.json`, inputs, logs and store checks. Mutated-copy results are in `mutations-*.json`. No archived program runs during verification.

~~~zsh
set -eu
set -o pipefail
D=novaOS/docs/validation/v025-agents-efi
git log -1 --format=%H -- "$D"
a=$(cd ../../../OS-archives/v025-agents-1213 && pwd -P)
(cd "$a"
 echo 'dc9b5f72c07c3b5564f20addc9778b8ad388296327e03ae12258b885510392d7  MANIFESTE' | shasum -a 256 -c -
 shasum -a 256 -c MANIFESTE >/dev/null)
for cpu in arm64 x86_64;do
 /usr/bin/arch "-$cpu" /usr/bin/python3 -B "$D/test_verifier.py" "$a" -v
 /usr/bin/arch "-$cpu" /usr/bin/python3 -B "$D/verifier.py" "$a" | cmp - "$D/resultats.json"
done
~~~

## Reproduction du candidat corrigé / Rebuilding the corrected candidate

Travailler depuis une copie propre du produit mesuré dans Foundation, avec les neuf fournisseurs contrôlés, les archives privées de référence et les outils Darwin déjà présents. Réserver un nom de sortie neuf. Le contrôle d’espace prévoit une marge de 20 Gio au-delà des 30 Gio réservés. La recette reconstruit les témoins communs sur cette révision. Dans la réception publiée ici, les contrôles communs inchangés proviennent du premier candidat. Comparer les produits avant toute VM. En cas d’écart, arrêter pour revoir la provenance.

Use a clean checkout of the measured build in Foundation, with all nine providers verified, existing Darwin tools, offline dependencies and reference archives. Pick an unused output name. The space check allows 20 GiB above the 30 GiB reserve. This recipe reruns the common controls on the corrected checkout. The recorded evidence reuses unchanged common checks from the first candidate. Stop on any product mismatch before running a VM.

~~~zsh
set -eu
set -o pipefail
umask 077
t=$(cd ../../.. && pwd -P)
ref=$t/OS-archives/v025-agents-1213
mesure=a16fae5324738bc42b8ac06dc8c6abd03dd0f11e
[[ "$(git rev-parse HEAD)" = "$mesure" && -z "$(git status --porcelain)" ]]
[[ "$(git -C ../NovaKernel rev-parse HEAD)" = c0b237afa22a8c311295fe951294ccedcb6e8677 ]]
[[ "$(git -C ../NovaDrivers rev-parse HEAD)" = 7929b2b5ab7454f6ccdde8e34993b20811839247 ]]
[[ "$(git -C ../NovaNet rev-parse HEAD)" = bf3f5920e43b8e17a1a4924e844ef6739a362742 ]]
(cd "$ref"
 echo 'dc9b5f72c07c3b5564f20addc9778b8ad388296327e03ae12258b885510392d7  MANIFESTE' | shasum -a 256 -c -
 shasum -a 256 -c MANIFESTE >/dev/null)
shasum -a 256 -c "$ref/locks-2"
export LOT=agents-efi-reproduction-01
export ARCHIVE=$t/OS-archives/$LOT
export LAB=$t/OS-worktrees/tmp/ovmf-net-outils-20261125/venv12/bin/python
export LIM=$t/OS-archives/historique-worktrees-20261207/preuves-lancement-generique-elf/selection-privee-v_5rasw6/limine-10.8.5.tar.xz
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
espace
[[ ! -e "$b" && ! -L "$b" && ! -e "$a" && ! -L "$a" ]]
mkdir "$b" "$a"
mkdir "$b/tmp" "$b/OS-build"
controle
for f in construire.zsh hotes.zsh filiations.zsh cold.zsh relais.zsh exclusions.zsh \
         campagne.zsh verifier-serie.zsh verifier-serie.py mutations.zsh \
         separer.zsh usage.zsh gestion.zsh executer.zsh;do
 cp "$ref/$f" "$a/"
 cmp "$ref/$f" "$a/$f"
done
zsh "$a/construire.zsh" "$mesure" 2 oem-amont
for f in relais-2.efi elf-2/acteur.elf elf-2/novaos;do cmp "$a/$f" "$ref/$f";done
zsh "$a/relais.zsh" 2
zsh "$a/usage.zsh" >"$a/usage" 2>&1
espace
sh "$ref/import/recette_b.sh" "$S" "$S" "$b/sonde" >"$a/sonde" 2>&1
cmp "$ref/import/Cargo.lock" "$b/sonde/Cargo.lock"
espace
OUT="$b/import-integre" SRC="$S" zsh "$ref/volets/import/rejouer.zsh" >"$a/import-integre" 2>&1
espace
(cd "$S";OUT="$b/gestion-integree" zsh "$a/gestion.zsh") >"$a/gestion-integree" 2>&1
zsh "$a/exclusions.zsh" 2
for cpu in arm64 x86_64;do
 (cd "$S/$V"; /usr/bin/arch "-$cpu" /usr/bin/python3 -B -m unittest test_agents test_agents_q35)
done
zsh "$a/hotes.zsh" 2
zsh "$a/filiations.zsh" 2
zsh "$a/cold.zsh"
controle
espace
~~~

## Séries séquentielles / Sequential runs

Même session zsh. Un vCPU Q35 TCG. Seules les séries `agents` et `agents-4096` ajoutent la fonction isolée, sans pair ni ROM. [Sélection et refus de composition](../../../tests/vtd_natif/agents_q35.py). Garder le verrou partagé, une seule copie inactive par série et vérifier PK, KEK, db, dbx de chaque côté de chaque démarrage. Contrôler aussi les deux initialisations OVMF admises, les empreintes des originaux, le retrait de la copie et la libération du verrou, y compris sur erreur.

Continue in the same shell. One Q35 TCG vCPU. Only `agents` and `agents-4096` add the peerless device with no option ROM. Use the shared lock and one temporary inactive store per series. Check PK, KEK, db and dbx on both sides of each boot, the two allowed OVMF initialisations, original hashes, copy removal and lock release, including failures.

~~~zsh
for serie in ouverts agents agents-4096 dxe amont; do
 controle
 espace
 zsh "$a/executer.zsh" "$serie"
 cmp "$a/$serie/NOVAOS.ELF" "$ref/$serie/NOVAOS.ELF"
 (cd "$a/$serie"; shasum -a 256 -c empreintes >/dev/null)
 controle
done
~~~

Attendre quatre refus `pilote` v6. Vérifier les lignes `AGT` et `FERME` dans chaque `serie.log` et les comparer aux données du même démarrage. Les repères, générations et fichiers d’entrée sont propres à chaque essai. Ne pas imposer une égalité de traces entre deux VM. Après conservation des preuves minimales, contrôler toutes les dépendances des images avant retrait des seuls dérivés de la reproduction. Ne pas réexécuter les scripts de retrait propres à la campagne initiale.

Expect four v6 `pilote` refusals. Check `AGT` and `FERME` in each `serie.log` against its own launch evidence. Markers, generations and inputs differ across boots. After preserving minimal evidence check all image dependencies before removing only reproduction outputs. Cleanup scripts from the original run are specific to its inventory.
