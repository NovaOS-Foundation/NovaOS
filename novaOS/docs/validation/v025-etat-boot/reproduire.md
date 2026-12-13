# Dynabook · État Boot · Vérification hors ligne / Offline verification

[FR](README.md) · [EN](README.en.md) · [Lecteur / Reader](relire.py) · [Construction / Build](../../../boot/dynabook-remise/qualifier.py) · [Isolation](../../../boot/dynabook-remise/observer.py)

## Relecture / Replay

FR — Depuis la racine Foundation de NovaOS à la remise, garder les archives privées en place. Ce bloc contrôle les 29 pièces du lot 3, puis les 32 du lot 2 et les 52 du lot 1 par les lecteurs historiques. Aucun appel de firmware.

EN — Start at the delivered NovaOS Foundation root. Keep the private archives in place. Check 29 current records and replay the 32 and 52 earlier records through their original readers. No firmware call.

```zsh
set -eu
set -o pipefail
export GIT_NO_LAZY_FETCH=1 GIT_NO_REPLACE_OBJECTS=1 GIT_ALLOW_PROTOCOL=file
a="$(cd ../../.. && pwd -P)/OS-archives/v025-etat-boot-1312"
D=novaOS/docs/validation/v025-etat-boot
(cd "$a"; echo '7430ff806424f7aae7677e3689a1cd4a83d5e218f46fd4022b3e24f280702300  MANIFESTE'|shasum -c -;shasum -a 256 -c MANIFESTE >/dev/null)
shasum -a 256 -c "$a/verrous-final"
shasum -a 256 -c "$a/lecteurs.sha256"
for mode in arm64 x86_64;do
  /usr/bin/arch "-$mode" /usr/bin/python3 -B "$D/relire.py" "$a"|cmp - "$a/bilan-$mode"
done
git merge-base --is-ancestor 83af3a0ae5d59b2e98c3a43ff72f5b78662d5c70 HEAD
git -C ../NovaKernel merge-base --is-ancestor 1125e002c50faa0c605ce2cf6ac429963b076989 HEAD
```

## Construction / Build

FR — Enchaîner les deux blocs suivants dans un même shell zsh sur le poste Darwin de référence, avec les neuf fournisseurs locaux, la chaîne stable enregistrée dans `bases`, les caches hors ligne et les seuls en-têtes picoEFI de l’archive Limine épinglée. Les sorties sont propres au processus. Garder au moins 30 Gio disponibles en plus du pic observé de 1,74 Gio. La recette prend une marge. Ne lancer ni le PE ni le noyau. Aucun support amorçable.

EN — Run the next two blocks in one zsh shell on the reference Darwin host. Use all nine local providers, the recorded stable toolchain, offline caches and only the picoEFI headers from the pinned archive. Outputs are process-specific. Keep at least 30 GiB free beyond the observed 1.74 GiB peak. The script adds a margin. Never run the EFI application or kernel. No boot media.

```zsh
set -eu
set -o pipefail
umask 077
t="$(cd ../../.. && pwd -P)"
export LOT="etat-boot-reproduction-$$"
export ARCHIVE="$t/OS-build/NovaOS/$LOT/preuves"
export LAB="$t/OS-worktrees/tmp/ovmf-net-outils-20261125/venv12/bin/python"
export LIM="$t/OS-archives/historique-worktrees-20261207/preuves-lancement-generique-elf/selection-privee-v_5rasw6/limine-10.8.5.tar.xz"
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
D=novaOS/docs/validation/v025-etat-boot
ref49=$t/OS-archives/v025-etat-boot-1312
R=novaOS/boot/dynabook-remise
base=a6119d4d60dee08d2e328526bb4feb5a1b609b68
produit=83af3a0ae5d59b2e98c3a43ff72f5b78662d5c70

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

FR — Compiler l’objet COFF à part. Exécuter uniquement les binaires Darwin. Le script contrôle les refus de compilation et compare les modes optimisé et UBSan. Le lecteur compare les traces, les points d’appel et les empreintes des produits. Les chemins racines des archives restent distincts des temporaires. En cas d’écart, conserver le premier résultat. Vérifier les dépendances, les fichiers ouverts, les empreintes et le contenu avant de ne retirer que le répertoire temporaire de reproduction.

EN — Compile the separate COFF object. Execute only Darwin binaries. Check compilation refusals and compare optimized and UBSan output. Compare traces, linked call sites and product digests with archived results. Keep evidence paths separate from temporary build paths. Preserve the first discrepancy. Check dependencies, open files, digests and contents before removing only the reproduction directory.

```zsh
serie_hote observation "$py" -B "$R/observer.py" "$b/OS-build/natif"
d="$b/OS-build/natif"
for n in c-arm64 c-x86_64 rust-arm64 rust-x86_64 etat-arm64 etat-x86_64 exclusions;do
  cmp "$d/$n" "$ref49/$n"
  cp "$d/$n" "$a/$n"
done
point_hote
"$py" -B - "$D/relire.py" "$a" "$ref49" "$d" <<'PY'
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
