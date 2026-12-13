# Dynabook · Plan de transition · Vérification hors ligne / Offline verification

[FR](README.md) · [EN](README.en.md) · [Lecteur / Reader](relire.py) · [Construction / Build](../../../boot/dynabook-remise/qualifier.py) · [5U](../../../boot/dynabook-remise/confronter.py)

## Relecture / Replay

FR — Depuis la racine Foundation de NovaOS à la remise. Les deux archives privées restent à leurs emplacements respectifs. Le lecteur vérifie les 32 pièces du lot 2 par le bloc suivant et les 52 du lot 1 par référence interne. Aucun appel de firmware.

EN — Start at the delivered NovaOS Foundation root. Keep both private archives in place. The block below checks all 32 lot 2 records. The reader separately checks all 52 lot 1 records. No firmware call.

```zsh
set -eu
set -o pipefail
export GIT_NO_LAZY_FETCH=1 GIT_NO_REPLACE_OBJECTS=1 GIT_ALLOW_PROTOCOL=file
a="$(cd ../../.. && pwd -P)/OS-archives/v025-plan-dynabook-1312"
D=novaOS/docs/validation/v025-plan-dynabook
(cd "$a"; echo '30f21d7b021c8cf22328b95ce2095f2f681d613755445019a1dcaa1291975942  MANIFESTE'|shasum -c -;shasum -a 256 -c MANIFESTE >/dev/null)
shasum -a 256 -c "$a/verrous-final"
shasum -a 256 -c "$a/lecteurs.sha256"
for mode in arm64 x86_64;do
  /usr/bin/arch "-$mode" /usr/bin/python3 -B "$D/relire.py" "$a"|cmp - "$a/bilan-$mode"
done
git merge-base --is-ancestor 1fd2f7ff8947978a6f874a96f40ee31d580f7e18 HEAD
git -C ../NovaKernel merge-base --is-ancestor 1125e002c50faa0c605ce2cf6ac429963b076989 HEAD
```

## Construction / Build

FR — Les deux blocs suivants se suivent dans le même shell zsh sur le poste Darwin de référence, avec les neuf fournisseurs locaux, la chaîne stable enregistrée dans `bases`, les caches hors ligne et le ZIP Dynabook du 1er décembre. Prévoir au moins 30 Gio libres en plus du pic observé de 1,76 Gio. Le script ajoute une marge. Les en-têtes picoEFI proviennent de l’archive locale Limine épinglée. Les exécutables EFI et noyau ne sont jamais lancés. Aucun support amorçable.

EN — Run the next two blocks in the same zsh shell on the reference Darwin host with all nine local providers, the recorded stable toolchain, offline caches and the private 1 December Dynabook ZIP. Keep 30 GiB free in addition to the observed 1.76 GiB peak. The script adds a margin. The pinned local Limine archive supplies only picoEFI headers. Never start the EFI application or kernel. No boot media.

```zsh
set -eu
set -o pipefail
umask 077
t="$(cd ../../.. && pwd -P)"
export LOT="plan-dynabook-reproduction-$$"
export ARCHIVE="$t/OS-build/NovaOS/$LOT/preuves"
export LAB="$t/OS-worktrees/tmp/ovmf-net-outils-20261125/venv12/bin/python"
export LIM="$t/OS-archives/historique-worktrees-20261207/preuves-lancement-generique-elf/selection-privee-v_5rasw6/limine-10.8.5.tar.xz"
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
D=novaOS/docs/validation/v025-plan-dynabook
ref48=$t/OS-archives/v025-plan-dynabook-1312
R=novaOS/boot/dynabook-remise
base=ad90c1dcdb8c81fc368a80109e41404c6e735b17
produit=1fd2f7ff8947978a6f874a96f40ee31d580f7e18

espace
[[ ! -e "$b" && ! -L "$b" ]]
mkdir -m 700 "$b" "$a" "$b/tmp" "$b/OS-build"
point_hote(){
 local lock=$t/OS-worktrees/.qualification-utilitaires-exclusive.lock
 { date -u;df -k .; if [[ -e "$lock" || -L "$lock" ]];then print "verrou tiers, aucun usage";else print "verrou absent";fi
 ps -axo comm |awk '/qemu-system-|qemu-img/{n++}END{print "processus QEMU globaux",n+0}'
 } >>"$a/espace"
 [[ $(df -k "$t"|awk 'END{print $4}') -ge 52428800 ]]
}
serie_hote() {
 local nom=$1
 shift
 point_hote;espace
 [[ ! -e "$a/$nom.log" ]] || return 22
 if run "$@" >"$a/$nom.log" 2>&1;then
 print "OK $nom"; grep -E '^test result|^Ran |^Dépendances|^OK|Finished' "$a/$nom.log" |tail -12 || tail -3 "$a/$nom.log"
 else print "ECHEC $nom";tail -25 "$a/$nom.log";point_hote;return 1;fi
 point_hote
}

export DYLD_FALLBACK_LIBRARY_PATH="$("$RUSTC" --print sysroot)/lib"

for f in components/*.lock.json;do
  print "$(git show "${base}:$f"|shasum -a 256|awk '{print $1}')  $f"
done >"$a/verrous"
shasum -a 256 components/*.lock.json >"$a/verrous-final"
(cd ../NovaKernel;shasum -a 256 novaOS/kernel/Cargo.toml novaOS/kernel/build.rs novaOS/kernel/src/boot.rs novaOS/kernel/src/live_video.rs novaOS/kernel/src/main.rs) >"$a/noyau.sha256"
[[ $(git -C ../NovaKernel rev-parse HEAD) = 1125e002c50faa0c605ce2cf6ac429963b076989 ]]
for phase in system candidat;do
 case "$phase" in
  system) ref=$base;verrous=verrous;recu=recu ;;
  candidat) ref=$produit;verrous=verrous-final;recu=recu-final ;;
 esac
 S="$b/$phase"
 point_hote;espace
 assemble "$ref" "$S"
 (cd "$S";"$py" -B components/novacoreutils.py check;shasum -a 256 -c "$a/$verrous")
 cp "$S/components/.novacoreutils.json" "$a/$recu.json"
 if [[ "$phase" != system ]];then
    (cd "$S";shasum -a 256 -c "$a/noyau.sha256")
 fi
done

S="$b/candidat"
serie_hote dynabook "$py" -B "$R/qualifier.py" "$LIM" "$b/OS-build/natif"
du -sk "$a" "$b";point_hote;espace
```

## Comparaisons / Comparisons

FR — Les identités de la machine et la carte mémoire des essais C sont fictives. Les octets de la DMAR du PC restent dans le processus de relecture dédié, avec zéro localisation. Une ancienne valeur de registre n’est jamais fournie à cette lecture. Le lecteur compare l’entrée du PE et la destination de l’appel lié, puis les empreintes des produits à la chaîne enregistrée. Conserver un écart avant explication. Après relecture, vérifier les consommateurs, fichiers ouverts et dépendances avant le retrait du seul répertoire temporaire de reproduction.

EN — The C host tests use synthetic machine identities and memory maps. The archived PC DMAR is read in its own process with zero PCI locations and no historical register values. Check the PE entry, linked call target and product digests against the recorded toolchain. Preserve any discrepancy for investigation. After replay, check consumers, open files and dependencies before removing only this reproduction directory.

```zsh
serie_hote commun "$py" -B "$R/confronter.py" "$t/OS-archives" "$b/OS-build/natif"
d="$b/OS-build/natif"
for n in c-arm64 c-x86_64 rust-arm64 rust-x86_64 accord-arm64 accord-x86_64 exclusions;do
  cmp "$d/$n" "$ref48/$n"
  cp "$d/$n" "$a/$n"
done
point_hote
ulimit -c 0
for cpu in arm64 x86_64;do
  /usr/bin/clang -arch "$cpu" -std=c17 -Wall -Wextra -Werror -O1 -fsanitize=undefined \
    -fno-sanitize-recover=all -DNOVA_DYNABOOK_REMISE_V1=1 -isystem "$d/inc" \
    "$S/$R/essai.c" -lz -o "$d/controle-$cpu"
  /usr/bin/arch "-$cpu" "$d/controle-$cpu" |cmp - "$d/c-$cpu"
done
"$py" -B - "$D/relire.py" "$a" "$ref48" "$d" <<'PY'
from pathlib import Path
import runpy,sys,json
lecteur = runpy.run_path(sys.argv[1])
a, precedent, d = map(Path,sys.argv[2:])
lecteur["verifier_lot"](a)
lecteur["hotes"](a)
actuel = lecteur["natif"](d)
attendu = json.loads((precedent/"constat.json").read_text())
if actuel != attendu:
    raise ValueError("Écart de produit à expliquer / Product difference to investigate")
print(actuel)
PY
point_hote
du -sk "$b";df -k .
```
