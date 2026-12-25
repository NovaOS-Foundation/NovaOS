# Recette · Reproduction

## Références · Revisions

| Dépôt / Repository | Base | Agents | Mesuré / Measured |
|---|---|---|---|
| NovaOS | `78076c9aa35f43e13ba48e76d125de8aa93d8422` | `ed5d29aa194dcd375008e189d09806d9aad190b9` · `74384b95ecb7a3783eae5aba7525ff424a9bf2f2` | `67310f6c4afcb75981feb540aa8a76a78e99c386` |
| NovaKernel | `85489a8933ca5cfac275fbc17e5eaae7636bb584` | `85e459730b6a60b38ec069856dcf801708bf4062` | `8260ac4b55288cfa0de4c58c8ec0702fb7eb1cba` |
| NovaDrivers | `502eb355bd705beff6cd2f15ecfe7626af1fe7e9` | `bfc27af4bd2927f940995835d8aed029dcbfdd55` | `21f8e9b4b9308dd9784a4d3df9f22a5fac7ddcc2` |
| NovaNet | `49ce100194e023f55b8c1f25c69ec48801125ae6` | — | `49ce100194e023f55b8c1f25c69ec48801125ae6` |

Branche locale `codex/ethernet-pcie-v025`. Pilote, courtier (Kernel et NovaOS) et preuves ont travaillé en parallèle. Quatre diffs de parents directs, reprise sans fusion, identité par fichier vérifiée. Le coordinateur détient `acteur.rs`, `Cargo.toml`, `build.rs`, les deux sélections de profil et les verrous Drivers et Kernel. Les sept autres verrous restent identiques. La pointe de remise ajoute uniquement le présent dossier. La référence précédente des ELF est `20e9675d8c7a280d316ea837eddb4e9ab3c8d9c3`, avec lecteurs `ff95e5f2f2b1fa46836076da7ed8f8c9c50a0d72` et remise `78076c9aa35f43e13ba48e76d125de8aa93d8422`.

The four agent commits have direct parents at the stated bases. File equality was checked after local integration without branch merges. The coordinator owns the guest actor, build and profile switches, and the two changed provider pins. Seven other locks are unchanged. The delivery commit adds only this directory. The previous measured, reader and documentation revisions are listed above.

Décision documentaire indépendante, conservée à sa révision. Read the separate decision without checking out its branch.

```zsh
decision=cec5392de0f4d9f8e2fce2cf439a0edfd13dcb88
git show "${decision}:novaOS/docs/reconciliation-v0300/connectivite.md"
git show "${decision}:novaOS/docs/architecture-ethernet/vitesses.md"
```

## Relecture · Offline checks

Depuis la racine NovaOS remise, `PREUVES` désigne l'archive privée du projet `OS-archives/v025-auto-oem-1212`. `LAB` est le Python 3.12 du laboratoire qualifié. Les journaux, programmes, compilations brutes, dérivés chargés et reçus restent en privé. Le lecteur ne lance aucune VM. Le JSON publié omet les chemins absolus privés.

Run from the delivered NovaOS root with the private evidence directory and pinned lab interpreter. The archive retains measured inputs, readers, firmware checks and logs. No VM is required for verification.

```zsh
set -eu
set -o pipefail
D=novaOS/docs/validation/v025-auto-oem
: ${PREUVES:?} ${LAB:?}
(cd "$D"; shasum -a 256 -c SHA256SUMS)
(cd "$PREUVES"; shasum -a 256 -c MANIFESTE >/dev/null)
"$LAB" -B "$PREUVES/lire-82574.py" "$PREUVES" | cmp - "$PREUVES/temoin82574/resultats.json"
"$LAB" -B "$D/verifier.py" "$PREUVES" | cmp - "$D/resultats.json"
V=novaOS/tests/vtd_natif
"$LAB" -B "$V/test_auto_oem.py" "$PREUVES/q35-1" | cmp - "$PREUVES/q35-1/mutations"
```

## Reproduction contrôlée · Controlled replay

Utiliser des dépôts Foundation propres aux quatre révisions mesurées, un nom de lot neuf sous OS-build/NovaOS et une archive neuve. Conserver séparément les preuves d'origine. Le chemin de construction change avec le nom du lot. Mesurer les nouveaux ELF et comparer les PT_LOAD sans transposer leurs résultats. `LIM` désigne Limine 10.8.5, `PRECEDENT` l'archive vérifiée `v025-renego-1212` et `VITESSES` l'archive `v025-vitesses-1212` pour l'implantation 82574L. Pour les deux témoins hybrides uniquement, l'acteur épinglé par `retrait.py` provient de `v025-quatre-blocs-1212/elf-2/acteur.elf` (mesuré à `f81e2080ec302504aa7c81ccf00f80c838494735`). Seul `hybride-fixe.zsh` est retenu. Le brouillon `hybride.zsh` n'a pas été exécuté. Ne pas exécuter les scripts de retrait propres à la cible d'origine sur un autre chemin.

Use clean Foundation checkouts at the measured revisions, fresh output and archive directories, the pinned Limine input and the two verified prior archives. The new build path can affect product identity. Compare the newly measured executables before transferring any result. The hybrid recipe requires the historical actor pinned by `retrait.py` from the directory above. Only `hybride-fixe.zsh` ran. Never reuse the original cleanup script on a different target.

```zsh
set -eu
set -o pipefail
umask 077
: ${LOT:?} ${PREUVES:?} ${ARCHIVE:?} ${LAB:?} ${LIM:?} ${PRECEDENT:?} ${VITESSES:?}
export LOT PREUVES ARCHIVE LAB LIM PRECEDENT VITESSES
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
mesure=67310f6c4afcb75981feb540aa8a76a78e99c386
[[ $(git rev-parse HEAD) = "$mesure" && -z $(git status --porcelain) ]]
[[ ! -e "$a" && ! -L "$a" && ! -e "$b" && ! -L "$b" ]]
espace
for d in "$PREUVES" "$PRECEDENT" "$VITESSES";do
  (cd "$d"; shasum -a 256 -c MANIFESTE >/dev/null)
done
mkdir "$a" "$b"
mkdir "$b/tmp" "$b/OS-build"
cp "$PREUVES"/{campagne,communs,construire,filiations,hotes,hybride-fixe,invites,isolement,prive,rejeu-82574,relire,temoins-oem}.zsh \
   "$PREUVES"/{comparer,comparer-incorpores,lire-82574,verifier-vm}.py "$PREUVES/lanceurs-82574.sha256" "$a/"
(cd "$a"; shasum -a 256 -c lanceurs-82574.sha256)
zsh "$a/construire.zsh" "$mesure" 1 oem-auto
zsh "$a/hotes.zsh" 1
mkdir "$a/hotes-1/dialogue"
cp "$b/OS-build/dialogue-auto-1"/{aarch64,x86_64}-{auto,fixe} "$a/hotes-1/dialogue/"
zsh "$a/isolement.zsh" 1 >"$a/exclusions-1" 2>&1
zsh "$a/temoins-oem.zsh" 1 auto
controle
```

Avant chaque changement de profil, vérifier fermeture, retrait des copies, dépendances, lecteurs et absence de consommateurs. Isoler les sous-répertoires propres à cette exécution pour garder les chemins de compilation constants sans écraser un produit. Conserver l'assemblage `$S`, `$b/cargo` et `$b/products`. N'exécuter la suite qu'après vérification de l'étape précédente.

Between profiles, check firmware cleanup, readers, dependencies and processes before isolating the completed profile outputs. Retain the checked assembly and common products. Stop on any unverified closure.

```zsh
controle;espace
retirer_essai(){
 local essai=$1
 shift
 [[ ! -e "$Q/inactif/admission.fd" && ! -e "$b/OS-build/iso-arm/admission.fd" ]]
 cible="$b/termine-$essai"
 [[ ! -e "$cible" ]]
 for chemin in "$@"; do
   [[ "$chemin" = "$b/"* && "$chemin" != "$b/" && ! -L "$chemin" ]]
   if [[ -d "$chemin" ]];then
     rc=0
     lsof -nP +D "$chemin" >"$a/consommateurs-$essai-${chemin:t}" 2>"$a/controle-$essai-${chemin:t}" || rc=$?
     [[ $rc = 1 && ! -s "$a/consommateurs-$essai-${chemin:t}" ]]
   fi
 done
 mkdir "$cible"
 for chemin in "$@"; do
  if [[ -d "$chemin" ]];then mv "$chemin" "$cible/";fi
 done
 controle
}

isoler_profil() { retirer_essai "$1" "$b"/iso-{cargo,x86_64-unknown-none,aarch64-unknown-none-softfloat} "$Q" "$b/OS-build/iso-arm" "$b/auxiliaires"; }
isoler_profil 1
zsh "$a/construire.zsh" "$mesure" 2 oem
zsh "$a/temoins-oem.zsh" 2 fixe
isoler_profil 2
zsh "$a/communs.zsh" 1
zsh "$a/filiations.zsh" 1
zsh "$a/prive.zsh"
cmp "$PRECEDENT/82574-candidat.elf" "$a/82574-candidat.elf"
run "$LAB" -B "$V/test_implantation_retrait.py" --renegociation \
  "$VITESSES/produits/q35" "$VITESSES/82574-candidat.elf" \
  "$a/produits/q35" "$a/82574-candidat.elf" >"$a/implantations-irq-final" 2>&1
run "$LAB" -B "$V/test_retrait_q35.py" >"$a/suivi-irq" 2>&1
for couple in "3 renegociation" "4 net4";do
  id=${couple%% *}
  profil=${couple#* }
  zsh "$a/construire.zsh" "$mesure" "$id" "$profil"
  zsh "$a/invites.zsh" "$id" "$profil"
  zsh "$a/relire.zsh" "$id" "$profil" lecture
  "$py" -B "$a/verifier-vm.py" "$a" "$id" "$profil"
  isoler_profil "$id"
done
"$py" -B "$a/comparer.py" "$PRECEDENT" "$a" >"$a/comparaisons.json" 2>"$a/segments"
"$py" -B "$a/comparer-incorpores.py" "$PRECEDENT" "$a" >"$a/incorpores.json"
zsh "$a/hybride-fixe.zsh" 2
isoler_profil hybride
zsh "$a/rejeu-82574.zsh"
controle
```

## Portée de la comparaison · Comparison scope

Le vérificateur de la remise s'applique aux pièces originales. Les huit versions de noyaux et de pilotes NET4 sont comparées à leurs profils respectifs, les quatre produits OEM au profil fixe précédent. Comparer également les cinq noyaux ordinaires ou passifs avant et après suppression des symboles, le modèle et le pilote 82574L. Ne pas modifier les ELF. Les mesures des régions incorporées utilisent [le lecteur précédent](../v025-retrait-programme/incorpores.py) uniquement quand leurs bornes sont identiques. Une absence de localisation interne ne conclut rien sur l'effet de la différence.

The receipt verifier covers the original evidence. Compare all eight NET4 products with the matching profiles, all four OEM products with the previous fixed pair, five ordinary or passive kernels before and after stripping, the model and the 82574L actor. The [ELF reader](../v025-reception-elf/analyser.py) does not normalize inputs. Count embedded changes only where ranges coincide. An unclassified difference is still open.

Le Q35 de chaque campagne démarre avec la copie inactive autorisée sous verrou partagé. Le lecteur exige les mêmes bases PK, KEK, db, dbx avant et après chaque démarrage, la continuité d'un passage au suivant et les seules initialisations Q35 `certdb=04000000` et `VendorKeysNv=01`. ArmVirt/GICv2 conserve ses quatre bases absentes. Contrôler originaux, copies, verrou et absence de processus restants. Vérifier les dépendances des images, les chaînes QCOW et les fichiers externes avant retrait. Garder les artefacts vérifiés jusqu'au remplacement par une preuve restaurable. Aucune image de campagne conservée.

Each campaign uses only its temporary inactive store under the shared lock. Verify PK, KEK, db and dbx on every boot, store continuity and the two permitted Q35 initializations above. All four variables remain absent on ArmVirt/GICv2. Verify originals, copy removal, lock and processes. Check disk dependencies including QCOW chains and external data before cleanup. Retain the verified evidence until a restorable replacement is available. No campaign disk images are archived.
