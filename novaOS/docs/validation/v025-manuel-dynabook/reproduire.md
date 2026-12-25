# Dynabook · Lancement manuel EFI de laboratoire · Reproduction / Replay

[Français](README.md) · [English](README.en.md) · [Lecteur / Reader](relire.py) · [Construction / Build](../../../boot/dynabook-remise/construire_appel.py) · [Banc / Lab](../../../boot/dynabook-remise/laboratoire_appel.py)

## Relecture des preuves / Evidence replay

FR — Depuis la racine Foundation de NovaOS à la remise. Les archives privées des lots 4 et 5 restent à leurs emplacements respectifs. Le lecteur vérifie l’empreinte du lot 4, les décisions comparées, le rendu et l’ordre des touches et des retours. Ce premier bloc suffit pour vérifier le compte rendu. Aucune VM.

EN — Start at the delivered NovaOS Foundation root. Keep the two private evidence sets in place. The reader checks stage 4, both sets of diagnostic results, screen layout, keystrokes and returns. Only this first block is needed to verify the report. No VM.

```zsh
set -eu
set -o pipefail
export GIT_NO_LAZY_FETCH=1 GIT_NO_REPLACE_OBJECTS=1 GIT_ALLOW_PROTOCOL=file
a="$(cd ../../.. && pwd -P)/OS-archives/v025-manuel-dynabook-1312"
D=novaOS/docs/validation/v025-manuel-dynabook
(cd "$a"; echo '69eba4a008c3f15435ceccb85f74e946e9ee02ff2090ca840a62a9853ba70fec  MANIFESTE'|shasum -c -;shasum -a 256 -c MANIFESTE >/dev/null)
shasum -a 256 -c "$a/verrous-final"
shasum -a 256 -c "$a/lecteurs.sha256"
shasum -a 256 -c "$a/sources.sha256"
for mode in arm64 x86_64;do
  /usr/bin/arch "-$mode" /usr/bin/python3 -B "$D/relire.py" "$a"|cmp - "$a/bilan-$mode"
done
git merge-base --is-ancestor c1c2b6190b391459efe689f83aae67113b122a0b HEAD
git -C ../NovaKernel merge-base --is-ancestor 1125e002c50faa0c605ce2cf6ac429963b076989 HEAD
```

## Préparation isolée / Isolated build

FR — Pour une reproduction autorisée en laboratoire, exécuter les deux blocs suivants dans un même shell zsh sur le poste Darwin de référence, avec les neuf fournisseurs locaux et la chaîne enregistrée. Prévoir au minimum 30 Gio libres en plus du pic mesuré de 1,661 Gio. Le script ajoute une marge. Chaque sortie doit être neuve. Seuls les en-têtes picoEFI de Limine sont utilisés. L’ESP et le CD sont des fichiers éphémères sous OS-build. Ne rien écrire sur un périphérique. Les trois empreintes EFI sont strictes. Seuls le parent et son enfant compact sont placés sur le support. Les journaux du banc sont comparés aux preuves, y compris les refus.

EN — For an authorized lab reproduction run the next two blocks in the same zsh shell on the reference Darwin host with all nine local providers and the recorded toolchain. Allow 30 GiB free in addition to the measured 1.661 GiB peak. The script adds a margin. All outputs must be new. Only picoEFI headers from Limine are used. The ESP and CD are temporary files in OS-build. Never write them to a device. All three EFI hashes are pinned. Only the parent and its compact child reach the CD. Compare test logs including refusals.

```zsh
set -eu
set -o pipefail
umask 077
t="$(cd ../../.. && pwd -P)"
export LOT="manuel-dynabook-reproduction-$$"
export ARCHIVE="$t/OS-build/NovaOS/$LOT/preuves"
export LAB="$t/OS-worktrees/tmp/ovmf-net-outils-20261125/venv12/bin/python"
export LIM="$t/OS-archives/historique-worktrees-20261207/preuves-lancement-generique-elf/selection-privee-v_5rasw6/limine-10.8.5.tar.xz"
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
D=novaOS/docs/validation/v025-manuel-dynabook
ref51=$t/OS-archives/v025-manuel-dynabook-1312
R=novaOS/boot/dynabook-remise
base=51fab581e40c6cdffcf9416198c7b333f895ad03
produit=c1c2b6190b391459efe689f83aae67113b122a0b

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
serie_hote appel "$py" -B "$R/construire_appel.py" "$LIM" "$b/OS-build/produit" --manuel
d="$b/OS-build/produit"
(cd "$d"; shasum -a 256 BOOTX64.EFI diagnostic.efi lot3.efi diag.obj appel.obj cas-* {ancien,photo}-*.log {hote,ubsan}-{arm64,x86_64}) >"$a/natif.sha256"
serie_hote support "$LAB" -B "$R/laboratoire_appel.py" support
du -sk "$a" "$b";point_hote;espace
for n in cas-{arm64,x86_64} {ancien,photo}-{arm64,x86_64}.log;do cmp "$d/$n" "$ref51/$n";done
"$py" -B - "$D/relire.py" "$d" <<'PY'
from pathlib import Path
import runpy,sys
m=runpy.run_path(sys.argv[1])
print(m["binaire"](Path(sys.argv[2])))
PY
```

## Un démarrage Q35 / One Q35 boot

FR — Banc réservé à Q35 sans réseau avec la copie 5M inactive uniquement. Le script réserve le verrou avant la copie, contrôle les quatre bases et le journal avant et après le démarrage, vérifie les originaux et retire la copie sous verrou. Sur désaccord de politique, arrêter et signaler. Le lecteur de la campagne archivée vérifie la séquence observée, repli inclus. Une variante de politique OVMF, de console ou de chronologie peut produire un écart. Conserver la première trace et examiner les captures avant de conclure. Ne fournir aucune entrée extérieure. QMP envoie D puis V, chacun après son invitation et sur la seule première entrée. Vérifier la lisibilité, le premier retour puis le délai expiré sans seconde invocation de l’enfant. L’arrêt par QMP est distinct du retour EFI.

EN — Use Q35 without networking and only a copy of the inactive 5M store. The runner acquires the shared lock before copying, checks the four databases and journal before and after boot, verifies the originals and removes the copy under lock. Stop and report any policy mismatch. The archived reader checks the observed sequence including fallback. A different OVMF policy, console or timing can produce a discrepancy. Keep the first trace and inspect the screenshots. Provide no external input. QMP sends D then V after each prompt on the first entry only. Check readability, return and timeout without another child. QMP termination is separate from EFI return.

```zsh
set -euo pipefail
S="$b/candidat"
d="$b/OS-build/produit"
controle;espace
[[ ! -e "$b/OS-build/q35" && ! -e "$a/q35.log" ]]
cmp "$a/recu-final.json" "$S/components/.novacoreutils.json"
(cd "$S"; shasum -c "$a/verrous-final")
(cd "$d";shasum -a 256 -c "$a/natif.sha256")
for fichier in "$R"/*;do cmp "$fichier" "$S/$fichier";done
"$LAB" -B "$S/$V/confinement_local.py"
point_hote
rc=0
run "$LAB" -B "$R/laboratoire_appel.py" campagne >"$a/q35.log" 2>&1 || rc=$?
controle;point_hote
tail -16 "$a/q35.log"
du -sk "$a" "$b"
test ! -e "$b/OS-build/q35/inactif/admission.fd";test -e "$b/OS-build/q35/controle.json"
test "$rc" = 0
q="$b/OS-build/q35"
"$py" -B - "$D/relire.py" "$q" <<'PY'
import json,sys,runpy
from pathlib import Path
m=runpy.run_path(sys.argv[1])
q=Path(sys.argv[2])
j=json.loads((q/"controle.json").read_text())
print(m["V4"]["firmware"](j))
m["serie"]((q/"serie.log").read_text())
print(m["photos"](q,j["passage"]))
PY
du -sk "$b"; df -k .
```

FR — Après la campagne, conserver le reçu, les empreintes, contrôles et captures nécessaires en privé. Vérifier leurs empreintes et les deux assemblages contre les objets Git, les processus, lecteurs UTM, liens entrants, dépendances QCOW dans les deux sens et fichiers externes. Retirer uniquement les temporaires vérifiés de cette reproduction, y compris les deux images et les assemblages. Mesurer l’espace libre après retrait.

EN — Keep only the necessary receipts, digests, checks and screenshots in private storage. Verify them and both assemblies against Git objects. Check processes, UTM drives, incoming references, QCOW dependencies in both directions and external data files. Remove only verified reproduction outputs, including both images and assemblies. Measure free space after cleanup.
