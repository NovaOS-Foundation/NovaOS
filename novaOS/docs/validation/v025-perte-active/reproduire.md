# Perte du lien après armement · Recette / Reproduction

## Relecture des pièces mesurées / Check the archived measurements

Depuis la racine du dépôt NovaOS, avec Python 3, le lecteur de chaque campagne vérifié par empreinte et le dossier privé. Aucun démarrage. La comparaison porte sur les entrées réellement archivées, y compris les identifiants QMP propres à ces VM.

```zsh
set -eu
set -o pipefail
R=novaOS/docs/validation/v025-perte-active
a=../../../OS-archives/v025-perte-active-1212
(cd "$R" && shasum -a 256 -c SHA256SUMS)
(cd "$a" && shasum -a 256 -c MANIFESTE >/dev/null)
python3 -B "$R/verifier.py" "$a" | cmp - "$R/resultats.json"
```

The offline checks bind each reader to its measured digest, each kernel to the embedded actor, the Limine configuration and the enrolled executable to the selected case, and each boot to the previous firmware store. Mutations use in-memory copies of serial logs. The hybrid checks reuse the [three-read verifier](../v025-voisin-autonome/verifier.py) on the two newly recorded nominal cases.

## Rejeu autonome / Standalone rerun

Utiliser un dépôt intégrateur à la révision mesurée et les neuf dépôts locaux nécessaires à son assemblage. Les paramètres `LAB` et `LIM` désignent le Python qualifié du laboratoire et l’archive locale Limine 10.8.5. Le [script d’environnement](../v025-anneaux-invites/env.zsh) contrôle leurs empreintes. Choisir deux emplacements neufs, sans toucher à l’archive mesurée. Le répertoire utilisé pour la compilation et les nouvelles instances de VM font partie des entrées du rejeu.

```zsh
export LOT=perte-active-reproduction
export ARCHIVE="$(cd ../../../OS-archives && pwd -P)/$LOT"
: ${LAB:?Python du laboratoire} ${LIM:?archive locale Limine 10.8.5}
export LAB LIM
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
[[ ! -e "$b" && ! -L "$b" && ! -e "$a" && ! -L "$a" ]]
espace
mkdir "$a" "$b"
mkdir "$b/tmp" "$b/OS-build"
controle
id=2
revision=060cb05d2be7d3dd13b3ac04f99fe5239a183d21
[[ $(git rev-parse HEAD) == "$revision" && -z $(git status --porcelain) ]]
print -r -- "$revision" >"$a/mesure-$id"
shasum -a 256 components/*.lock.json >"$a/locks-$id"
[[ $(wc -l <"$a/locks-$id") -eq 9 ]]
zsh novaOS/docs/validation/v025-titulaire-invite/construire.zsh "$id"
profils=(perte-active perte-due perte-breve suivi-incomplet trames mort-trames wait-avis perte-wait ferme-avis)
cas=()
for profil in "${profils[@]}"; do
    cas+=("$profil-tgp" "$profil-alx")
done
controle
espace
zsh novaOS/docs/validation/v025-avis-oem-invite/campagne.zsh "$id" "q35-$id" "${cas[@]}"
controle
[[ ! -e "$Q/inactif/admission.fd" ]]
cp "$Q/perte-active-tgp/stage/NOVAOS.ELF" "$a/elf-$id/NOVAOS.ELF"
for stage in "$Q"/*/stage; do
    cmp "$a/elf-$id/NOVAOS.ELF" "$stage/NOVAOS.ELF"
    cp "$stage/BOOTX64.EFI" "$a/q35-$id/${stage:h:t}/BOOTX64.EFI"
done
cmp "$a/q35-$id/avant" "$a/q35-$id/apres"
(cd "$a/elf-$id"; shasum -a 256 -c empreintes; shasum -a 256 NOVAOS.ELF)
```

Pour le candidat initial, repartir de sa révision `ecc7040c3ad8521973f8e0b95732f507236fb33c` dans un environnement propre distinct. Employer `id=1`, un autre `LOT` et uniquement les sept premiers profils, de `perte-active` à `wait-avis`. Le lecteur de la seconde révision exige un sondage commun absent de la première. Le lecteur hors ligne de la remise rapproche les deux réceptions archivées.

The recipes select TGP then ALX explicitly for each case. The first run covers seven pairs of cases. The final candidate adds the stale WAIT and the pre-delivery close. Each rerun needs its own build and measurement record. Keep the two readers separate.

## Non-régression du candidat 2 / Candidate 2 regression checks

Poursuivre depuis l’assemblage validé du candidat 2. Les deux transports de stockage réutilisent l’acteur épinglé par leur propre contrat. Conserver la sélection `n` uniquement. Les commandes de construction et de campagne ont été exécutées dans cet ordre.

```zsh
controle
espace
run "$py" -B "$F/hotes.py" "$b/OS-build/hotes" >"$a/hotes" 2>&1
for arch in aarch64 x86_64; do
  mkdir "$a/hote-$arch"
  cp "$b/OS-build/hotes/$arch"/{validation,validation.txt} "$a/hote-$arch"
  (cd "$a/hote-$arch"; shasum -a 256 validation validation.txt >empreintes; shasum -a 256 -c empreintes)
done
grep 'test result' "$a/hotes"
(cd "$S"; PATH="/usr/bin:$PATH" "$py" -B components/check_sdk_registry.py "$O") >"$a/abi" 2>&1
tail -3 "$a/abi"
controle
"$py" -B novaOS/tests/vtd_natif/test_selection_avis_oem.py >"$a/selection" 2>&1
E=novaOS/tests/efi_cooperation
acteur="$t/OS-archives/v025-quatre-blocs-1212/elf-2/acteur.elf"
[[ $(shasum -a 256 "$acteur" | cut -d' ' -f1) = 61d9b51555fac122e7e10fb2aa28a8b1b19d7fad855b652d09da347f19929497 ]]
[[ ! -e "$a/hybride" ]]
mkdir "$a/hybride"
cp "$acteur" "$a/hybride/acteur.elf"
cmp "$S/components/.novacoreutils.json" "$a/provenance-2.json"
(cd "$S"; shasum -a 256 -c "$a/locks-2")
for mode in nvme ahci; do
    espace
    controle
    h="$a/hybride/$mode"
    mkdir "$h"
    run "$LAB" -B "$E/voisin_autonome.py" "$mode" construire "$acteur" >"$h/construction" 2>&1
    cp "$b/OS-build/hybride_$mode.json" "$h/entrees.json"
    cp "$b/OS-build/construction-hybride_$mode/kernel" "$h/kernel.elf"
    (cd "$S"; shasum -a 256 "$E"/*.py components/.novacoreutils.json \
      "$b/OS-build/hybride_$mode-3.efi" "$h/kernel.elf" "$acteur") >"$h/fige"
    controle
    (cd "$S"; shasum -a 256 -c "$h/fige") >"$h/avant"
    rc=0
    run "$LAB" -B "$E/voisin_autonome.py" "$mode" n >"$h/campagne" 2>&1 || rc=$?
    controle
    (cd "$S"; shasum -a 256 -c "$h/fige") >"$h/apres"
    cmp "$h/avant" "$h/apres"
    d="$b/OS-build/hybride_$mode-n"
    [[ ! -e "$d/inactif/admission.fd" ]]
    cp "$d/controle.json" "$h/"
    cp "$d/0"/{trace,serie.log,qemu.log,unite.log,mesure-*.json} "$h/"
    dd if="$d/0/temoin.raw" of="$h/lba14-source.bin" bs=512 skip=14 count=1
    [[ "$rc" == 0 ]]
    "$py" -B - "$h" "$mode" <<'PY'
from pathlib import Path
import runpy,sys
v=runpy.run_path("novaOS/docs/validation/v025-voisin-autonome/verifier.py")
h=Path(sys.argv[1])
c=v['lire'](h/"controle.json")
p,=c["passages"]
assert c["verrou"]["liberation"] and c["retrait_sous_verrou"] and c["original"]==c["original_final"]==p["avant"]["fichier"]
assert c["final"]["bases"]==p["avant"]["bases"]==p["apres"]["bases"] and p["suite"]=="n" and p["sortie"]==33
print(v['parcours'](h,sys.argv[2],"n"))
PY
    cp "$b/OS-build/hybride_$mode-3.efi" "$h/temoin.efi"
    du -sk "$b" "$a" >"$h/occupation"
done
controle
```

Le [lanceur OEM](../v025-avis-oem-invite/campagne.zsh) et la [recette hybride](../v025-voisin-autonome/reproduire.md) utilisent le verrou partagé et une copie de magasin Q35 inactif par campagne. En cas d’arrêt, conserver l’erreur et vérifier les contrôles de fermeture avant toute reprise. Vérifier la chaîne des empreintes des bases PK, KEK, db et dbx avant/après chaque passage et les seules initialisations admises. Vérifier l’original, l’absence de la copie et la libération du verrou. Contrôler les lecteurs, montages, tâches suspendues, liens et dépendances des images avant de retirer le seul lot de construction après relecture de ses preuves. Les scripts de nettoyage de la mesure initiale sont bornés à son chemin exact.

Preserve each new run's raw and stripped ELF files, measurements, logs and receipts. Check the original firmware store, temporary copy removal and lock release even on failure. Verify the archive and all build path dependencies before discarding temporary disk images. No guest disk image is needed to reread the archived results.
