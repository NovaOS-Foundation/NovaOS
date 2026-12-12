# Rejeu du lien OEM · OEM link reproduction

La lecture hors ligne vérifie les trente séries finales, les trois ELF, l’acteur incorporé, les paramètres Q35, les sommes d’image, les reçus firmware, la libération du verrou et le rendu unique. Huit altérations des journaux sont refusées. The offline reader checks the exact products and per-boot evidence, and rejects eight trace mutations.

```zsh
set -eu
set -o pipefail
: ${ARCHIVE:?}
(cd "$ARCHIVE" && shasum -a 256 -c MANIFESTE)
python3 -B novaOS/docs/validation/v025-lien-oem/verifier.py "$ARCHIVE" |
  cmp - novaOS/docs/validation/v025-lien-oem/resultats.json
```

## Reconstruction et mesure

Partir du dépôt Foundation NovaOS propre à la remise documentaire. Utiliser une nouvelle sortie privée dans OS-archives, une nouvelle cible dans OS-build/NovaOS et les neuf dépôts locaux épinglés. Le Python EFI et l’archive Limine préexistants sont ceux de la [recette précédente](../v025-trames-oem/reproduire.md). Les outils sont vérifiés avant compilation. Use a fresh build directory and evidence archive. The baseline uses the pinned Python EFI toolchain and Limine archive. A rebuild has its own identity and receipts.

```zsh
set -eu
set -o pipefail
umask 077
: ${LOT:?} ${ARCHIVE:?} ${LAB:?} ${LIM:?}
export LOT ARCHIVE LAB LIM
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
[[ ! -e "$b" && ! -L "$b" && ! -e "$a" && ! -L "$a" ]]
espace
mkdir "$a" "$b"
mkdir "$b/tmp" "$b/OS-build"
controle
revision=60dd4fd75d25cb9ab34c303e5957cf7c2f45b767
print -r -- "$revision" >"$a/mesure-3"
for lock in components/*.lock.json; do
  h=$(git show "$revision:$lock" | shasum -a 256 | cut -d' ' -f1)
  print -r -- "$h  $lock"
done >"$a/locks-3"
zsh novaOS/docs/validation/v025-titulaire-invite/construire.zsh 3
S="$b/composition-3"
run "$py" -B "$F/hotes.py" "$b/OS-build/hotes-lien-3"
cas=()
for profil in trames incomplet cent proposition relecture copie retour resolution coupure fermeture bmsr-final capacite longueur mort-trames avis; do
  cas+=("$profil-tgp" "$profil-alx")
done
(( ${#cas} == 30 ))
zsh novaOS/docs/validation/v025-avis-oem-invite/campagne.zsh 3 q35-final "${cas[@]}"
S="$b/system"
cp "$Q/trames-tgp/stage/NOVAOS.ELF" "$a/elf-3/NOVAOS.ELF"
"$py" -B novaOS/docs/validation/v025-lien-oem/verifier.py "$a" >"$a/reception-3.json"
```

La commande de campagne fige les entrées, utilise une copie inactive et relève PK/KEK/db/dbx à chaque démarrage. Contrôler le reçu de retrait et l’empreinte des originaux avant le témoin suivant. The OEM source, controller and invalidation queue remain represented. The Q35 boot disk uses VirtIO-blk.

## Témoin du chemin cuivre commun · Shared copper regression

Sur le même assemblage final, conserver au préalable les ELF OEM et leurs entrées. Après clôture du banc, écarter les sorties nommées ci-dessous pour que la recette commune crée ses propres produits. Le lecteur historique vérifie 30 mutations pour chaque ISA. Preserve OEM outputs first. The legacy Q35 and ArmVirt/GICv2 runs use separate binaries at 384 MiB.

```zsh
controle
test ! -e "$Q/inactif/admission.fd"
mkdir "$b/campagne-oem-terminee"
mv "$Q" "$b/auxiliaires" "$b/iso-x86_64-unknown-none" "$b/campagne-oem-terminee/"
run "$py" -B "$F/construire_isolation.py"
export CARGO_TARGET_DIR="$Q/cargo" NOVA_PROFIL_RETRAIT_Q35=isolation
mkdir "$Q"
run sh "$V/chargeur.sh" "$LIM" "$Q/limine"
run "$LAB" -B "$V/isolation_q35.py" campagne
"$LAB" -B "$S/$V/tester_isolation.py" "$Q/isolation/serie.log"
controle
mkdir "$b/campagne-cuivre-q35-terminee"
mv "$Q" "$b/auxiliaires" "$b/campagne-cuivre-q35-terminee/"
run "$LAB" -B "$V/isolation_arm.py" campagne "$LIM"
"$LAB" -B "$S/$V/tester_isolation.py" "$b/OS-build/iso-arm/serie.log" EL0
controle
(cd "$S"; PATH="/usr/bin:$PATH" "$py" -B components/check_sdk_registry.py "$O")
```

La réception originale conserve les entrées figées, les ELF, les journaux minimaux, le manifeste et les mesures de stockage dans `OS-archives/v025-lien-oem-1212`. Les images sont reproductibles. Avant retrait de sorties, contrôler les dépendances, les processus, les originaux firmware et le verrou selon les consignes du projet. Original receipts include host executables, both legacy guest pairs and the three OEM products. Retain the checked evidence and remove only verified disposable build products.
