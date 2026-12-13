# Recette · Reproduction · Q35 x86_64

[Rapport FR](README.md) · [Report EN](README.en.md) · [Lecteur / Reader](relire.py)

## Relecture hors ligne / Offline verification

FR — Depuis la racine Foundation de NovaOS à cette remise, avec les preuves privées des lots 6 et 7. Le premier bloc vérifie les empreintes, les assemblages, le disque par son reçu, la séquence, les écrans et le retour. Les octets du disque et du PE ont été contrôlés avant retrait. Ce bloc ne démarre aucune VM.

EN — Start at the delivered NovaOS Foundation root with private stage 6 and 7 evidence available. This block checks hashes, assembly receipts, disk evidence, sequence, screens and return. Raw disk and PE bytes were checked before cleanup. No VM starts here.

```zsh
set -eu
set -o pipefail
export GIT_NO_LAZY_FETCH=1 GIT_NO_REPLACE_OBJECTS=1 GIT_ALLOW_PROTOCOL=file
a="$(cd ../../.. && pwd -P)/OS-archives/v025-amovible-dynabook-1312"
D=novaOS/docs/validation/v025-amovible-dynabook
(cd "$a"; echo '7c7e2f097b68a0c36510b0b50ea36179ba3e46de5a4b66827f873ac64e9510aa  MANIFESTE'|shasum -c -;shasum -a 256 -c MANIFESTE >/dev/null)
shasum -a 256 -c "$a/verrous-final"
shasum -a 256 -c "$a/lecteurs.sha256"
shasum -a 256 -c "$a/sources.sha256"
for mode in arm64 x86_64;do
  /usr/bin/arch "-$mode" /usr/bin/python3 -B "$D/relire.py" "$a"|cmp - "$a/bilan-$mode"
done
git merge-base --is-ancestor 0a919569829032648b663b958249d9a57526f84d HEAD
git -C ../NovaKernel merge-base --is-ancestor 1125e002c50faa0c605ce2cf6ac429963b076989 HEAD
```

## Reconstruction en laboratoire / Lab rebuild

FR — Deux blocs suivants dans un même zsh neuf sur l’hôte Darwin de référence, uniquement pour une campagne autorisée. Les neuf fournisseurs et les outils locaux vérifiés sont nécessaires. La recette de laboratoire conserve sa marge de 50 Gio disponibles pour une réserve de 30 Gio et un pic mesuré de 2,431 Gio. Toutes les sorties doivent être neuves, sous OS-build. Le premier assemblage reconstruit le PE depuis le lot 6. Le deuxième reprend directement la correction d’import Python. Le générateur et les octets du disque sont identiques à ceux de la première construction du lot 7. Inutile de reproduire l’échec archivé de l’assemblage intermédiaire. Les anciens PE comparatifs restent hors du disque.

EN — The next two blocks share a fresh zsh session on the reference Darwin host, only for an authorized lab run. They require the nine verified local providers and toolchain. The lab recipe retains its 50 GiB free-space threshold for a 30 GiB reserve and a 2.431 GiB sampled peak. Use only new outputs under OS-build. The first assembly rebuilds the stage 6 PE. The second includes the Python import fix directly. The generator and disk bytes match the initial stage 7 build. There is no need to repeat the archived intermediate assembly failure. Historical comparison binaries stay off the disk.

```zsh
set -eu
set -o pipefail
umask 077
t="$(cd ../../.. && pwd -P)"
export LOT="amovible-dynabook-reproduction-$$"
export ARCHIVE="$t/OS-build/NovaOS/$LOT/preuves"
export LAB="$t/OS-worktrees/tmp/ovmf-net-outils-20261125/venv12/bin/python"
export LIM="$t/OS-archives/historique-worktrees-20261207/preuves-lancement-generique-elf/selection-privee-v_5rasw6/limine-10.8.5.tar.xz"
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
D=novaOS/docs/validation/v025-amovible-dynabook
ref53=$t/OS-archives/v025-unique-dynabook-1312
R=novaOS/boot/dynabook-remise
espace
[[ ! -e "$b" && ! -L "$b" && ! -e "$a" && ! -L "$a" ]]
git merge-base --is-ancestor 0a919569829032648b663b958249d9a57526f84d HEAD
[[ $(git -C ../NovaKernel rev-parse HEAD) = 1125e002c50faa0c605ce2cf6ac429963b076989 ]]
for r in . ../NovaKernel ../NovaDrivers ../NovaNet;do [[ "$(git -C "$r" branch --show-current)" = codex/ethernet-pcie-v025 && -z "$(git -C "$r" status --porcelain)" ]];done
(cd "$ref53";echo 'f25fbf33076db15c7cfcd4ec1daad8629c1d420e61388a6e83bde4eaa1af0056  MANIFESTE'|shasum -c -;shasum -a 256 -c MANIFESTE >/dev/null)
[[ $(git -C ../NovaDrivers rev-parse HEAD) = af5747080584ada2f88130b2bdcec0f74b793dea && $(git -C ../NovaNet rev-parse HEAD) = bf3f5920e43b8e17a1a4924e844ef6739a362742 ]]
mkdir -m 700 "$b" "$a" "$b/tmp" "$b/OS-build"
shasum -a 256 components/*.lock.json >"$a/verrous"
cmp "$a/verrous" "$ref53/verrous-final"
{ date -u;df -k .; "$RUSTC" -vV; cargo -V; "$py" -V; for r in . ../NovaKernel ../NovaDrivers ../NovaNet;do git -C "$r" status --short --branch;git -C "$r" rev-parse HEAD;done; } >"$a/bases"
assemble 56bc4da0e767c72466aa12105a99e5734f3dfcdc "$S"
(cd "$S";"$py" -B components/novacoreutils.py check;shasum -c "$a/verrous")
cp "$S/components/.novacoreutils.json" "$a/recu.json"
du -sk "$S"; espace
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

set -eu
S="$b/system"
cmp "$a/recu.json" "$S/components/.novacoreutils.json"
(cd "$S"; shasum -c "$ref53/sources.sha256"; shasum -c "$ref53/lecteurs.sha256") >/dev/null
serie_hote unique "$py" -B "$R/construire_unique.py" "$LIM" "$b/OS-build/produit" --unique
d="$b/OS-build/produit"
(cd "$d"; shasum -a 256 BOOTX64.EFI unique.obj unique-{arm64,x86_64}) >"$a/natif.sha256"
for f in unique-arm64 unique-x86_64;do cmp "$d/$f" "$ref53/$f";done
[[ "$(stat -f %z "$d/BOOTX64.EFI")" == 37888 ]]
(cd "$d"; echo '6adc8ad9fd10c121cea8777977a5e41490bf75464f22e529836e33131dd97b8b  BOOTX64.EFI' | shasum -c -)
head -2 "$a/unique.log"
du -sk "$a" "$b";point_hote
espace
point_hote
[[ ! -e "$b/candidat" ]]
shasum -a 256 components/*.lock.json >"$a/verrous-final"
cmp "$a/verrous" "$a/verrous-final"
S="$b/candidat"
assemble 0a919569829032648b663b958249d9a57526f84d "$S"
(cd "$S";"$py" -B components/novacoreutils.py check;shasum -c "$a/verrous-final")
cp "$S/components/.novacoreutils.json" "$a/recu-final.json"
(cd ../NovaKernel;shasum -a 256 novaOS/kernel/Cargo.toml novaOS/kernel/build.rs novaOS/kernel/src/boot.rs novaOS/kernel/src/live_video.rs novaOS/kernel/src/main.rs) >"$a/noyau.sha256"
(cd "$S";shasum -c "$a/noyau.sha256")
S="$b/candidat"
d="$b/OS-build/produit"
(cd "$d";shasum -c "$a/natif.sha256")
for fichier in "$b/system/$R"/*;do
 [[ "${fichier:t}" = laboratoire_appel.py || "${fichier:t}" = qualifier.py ]] || cmp "$fichier" "$S/$R/${fichier:t}"
done
serie_hote support "$LAB" -B "$R/laboratoire_appel.py" support --unique --amovible
for cpu in arm64 x86_64;do
 point_hote;espace
 /usr/bin/arch "-$cpu" /usr/bin/python3 -B "$S/$R/essai_amovible.py" "$d" >"$a/essai-$cpu"
 tail -1 "$a/essai-$cpu"
done
cmp "$a/essai-arm64" "$a/essai-x86_64"
(cd "$d";echo '67150890450aeee2f323102f11b120b69d5ae8ff042437eb98d912bfccc7253f  amovible.raw'|shasum -c -)
cat "$d/support.json"
du -sk "$a" "$b";point_hote;espace
```

## Un démarrage / Single boot

FR — Q35 sans NIC ni CD. Le [banc](../../../boot/dynabook-remise/laboratoire_appel.py) détient le verrou de la création au retrait de la copie OVMF 5M inactive. Il contrôle avant et après le démarrage PK, KEK, db, dbx et les originaux. Seules les initialisations certdb et VendorKeysNv admises s’ajoutent aux variables ordinaires autorisées. Le clavier virtuel suit les deux premières invitations. Arrêt sur tout écart, conserver le premier résultat et examiner le retrait sous verrou. Aucune reprise automatique de campagne.

EN — Q35 with no NIC or CD. The [harness](../../../boot/dynabook-remise/laboratoire_appel.py) holds the shared lock from creation to removal of the single inactive OVMF 5M copy. It checks PK, KEK, db, dbx and originals before and after the boot. Only approved certdb and VendorKeysNv initializations supplement permitted ordinary variables. The virtual keyboard follows the first two prompts. Stop on any discrepancy, preserve the first result and examine cleanup under lock. No automatic campaign retry.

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
run "$LAB" -B "$R/laboratoire_appel.py" campagne --unique --amovible >"$a/q35.log" 2>&1 || rc=$?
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
print(m["modele"](m["politique"](j)))
m["serie"]((q/"serie.log").read_text())
d=q.parent/"produit"
a=q.parents[1]/"preuves"
m["donnees"](json.loads((d/"support.json").read_text()),j,(a/"essai-arm64").read_text())
print(m["V5"]["photos"](q,j["passage"]))
PY
du -sk "$b"; df -k .
```

## Clôture / Cleanup

FR — Exiger un disque USB amovible en lecture seule, compteurs de lecture positifs et d’écriture nuls, mêmes reçus avant et après, un seul diagnostic et expiration sans seconde saisie. Les temps et le nombre de lectures peuvent varier. Relire les captures et le journal. Préserver les seuls résultats nécessaires avec leur manifeste vérifié dans un emplacement privé distinct. Vérifier la libération du verrou, l’absence d’utilisateurs du chemin, des références de lecteurs, de dépendances QCOW dans les deux sens et de fichiers externes. Après vérification, retirer uniquement le répertoire neuf de cette reproduction, y compris les assemblages et le disque brut. Mesurer l’espace libre après retrait. Ne pas conserver d’image ni écrire de support.

EN — Require a read-only removable USB disk, positive reads and zero writes, identical receipts before and after, one diagnostic and timeout without further input. Timing and read counts may vary. Review screens and serial output. Preserve only necessary evidence with its verified manifest in a separate private location. Check lock release, open files, drive references, QCOW dependencies in both directions and external data files. Once verified, remove only this reproduction’s new directory including its assemblies and raw disk. Measure free space afterwards. Keep no image and write no physical medium.
