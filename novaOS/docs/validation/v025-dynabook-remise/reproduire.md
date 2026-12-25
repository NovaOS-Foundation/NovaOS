# Dynabook · Vérification hors ligne / Offline verification

[FR](README.md) · [EN](README.en.md) · [Lecteur / Reader](relire.py) · [Construction / Build](../../../boot/dynabook-remise/qualifier.py)

## Relecture / Replay

FR — Depuis la racine Foundation de NovaOS à la remise. Les 52 pièces restent dans l’archive privée. Ces commandes relisent les preuves et les références sans compiler.

EN — Start at the delivered NovaOS Foundation root. These commands check the 52 private records and their source references without building anything.

```zsh
set -eu
set -o pipefail
export GIT_NO_LAZY_FETCH=1 GIT_NO_REPLACE_OBJECTS=1 GIT_ALLOW_PROTOCOL=file
a="$(cd ../../.. && pwd -P)/OS-archives/v025-dynabook-remise-1312"
D=novaOS/docs/validation/v025-dynabook-remise
(cd "$a"; echo '463e6f9edd92ae71a6db4bd584f93afbcfb9c9f177b210986ab6edb209a95380  MANIFESTE'|shasum -c -;shasum -a 256 -c MANIFESTE >/dev/null)
shasum -a 256 -c "$a/verrous-final"
shasum -a 256 -c "$a/lecteurs.sha256"
for mode in arm64 x86_64;do
  /usr/bin/arch "-$mode" /usr/bin/python3 -B "$D/relire.py" "$a"|cmp - "$a/bilan-$mode"
done
git merge-base --is-ancestor 381175b21e2fb6ddf33d55dc9f13fa4da44aa196 HEAD
git -C ../NovaKernel merge-base --is-ancestor 1125e002c50faa0c605ce2cf6ac429963b076989 HEAD
```

## Construction du couple de diagnostic / Building both diagnostic components

FR — Les deux blocs suivants se suivent dans le même shell zsh sur le poste Darwin de référence, avec les neuf fournisseurs locaux, la chaîne stable enregistrée dans `bases`, les caches hors ligne et les pièces privées des témoins antérieurs. Réserver au moins 30 Gio en plus du pic mesuré de 2,72 Gio. L’environnement commun applique une marge additionnelle. Aucune commande ne démarre le PE, l’ELF, Limine ou une VM. Seuls les en-têtes picoEFI de l’archive vérifiée servent au nouveau PE. La sélection du PE exige la macro privée à 1 et l’option exacte décrite dans le rapport. L’ELF est une contre-épreuve indépendante. Aucune recette de support amorçable tant que la transition reste inconnue.

EN — Run the next two blocks in the same zsh shell on the reference Darwin host with all nine local providers, the recorded stable toolchain, offline caches and earlier private test data. Keep at least 30 GiB free in addition to the observed 2.72 GiB peak. The shared environment adds a safety margin. No command starts the PE, ELF, Limine or a VM. Only the pinned picoEFI headers are needed to build the PE. It requires the private macro set to 1 and the exact option in the report. The ELF is a separate negative control. No bootable media recipe is available while transition protection remains unknown.

```zsh
set -eu
set -o pipefail
umask 077
t="$(cd ../../.. && pwd -P)"
export LOT="remise-dynabook-reproduction-$$"
export ARCHIVE="$t/OS-build/NovaOS/$LOT/preuves"
export LAB="$t/OS-worktrees/tmp/ovmf-net-outils-20261125/venv12/bin/python"
export LIM="$t/OS-archives/historique-worktrees-20261207/preuves-lancement-generique-elf/selection-privee-v_5rasw6/limine-10.8.5.tar.xz"
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
D=novaOS/docs/validation/v025-dynabook-remise
ref47=$t/OS-archives/v025-garde-premier-acces-1312
R=novaOS/boot/dynabook-remise
base=36a0a3e1608dc098989b0f83299a6cf7d17c6917
produit=381175b21e2fb6ddf33d55dc9f13fa4da44aa196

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

## Comparaisons et variantes refusées / Comparisons and rejected selections

FR — Les références de compilation sont celles du candidat mesuré. Les scripts exécutent les fonctions sur hôte et vérifient les exécutables natifs hors ligne. La comparaison à acteur d’inventaire constant isole les changements de sections. Les empreintes de constructions distinctes peuvent différer. Tout écart de code dans les sections passives ou hors zones reconnues par le lecteur est à instruire.

EN — Build the measured candidate. The scripts execute host functions and inspect native binaries offline. Holding the inventory actor constant helps locate differences between sections. Independent builds can have different hashes. Investigate any change to passive kernel code or to sections outside the reader’s checks.

```zsh
serie_hote reservation "$py" -B "$V/reservation.py" "$b/OS-build/reservation"
serie_hote cooperation "$py" -B "$F/hotes.py" "$b/OS-build/host"
serie_hote prise "$py" -B "$V/remise_fermee.py" "$b/OS-build/prise" --prise-froide
for cpu in aarch64 x86_64;do
 isa=$cpu;[[ $cpu != aarch64 ]]|| isa=arm64
 exe="$b/OS-build/prise/$cpu"
 run /usr/bin/arch "-$isa" "$exe" --test-threads=1 --exact amont::decodeurs_jusqu_aux_registres_sans_gcd amont::remise_mac_tests::transfert_uefi_cible_et_duree >"$a/points-$isa"
 grep '2 passed' "$a/points-$isa"
done
rapports="$t/OS-archives/v025-courtier-passif/physique/rapports"
serie_hote trajets "$py" -B "$F/trajets.py" "$rapports" "$b/OS-build/host"
cmp "$ref47/trajets.log" "$a/trajets.log"
point_hote;espace
(cd "$S"; PATH=/usr/bin:$PATH "$py" -B components/check_sdk_registry.py "$O") >"$a/abi" 2>&1 || { tail -5 "$a/abi"; exit 1; }
(cd "$b";shasum -a 256 OS-build/host/{x86_64,aarch64}/validation OS-build/{reservation,prise}/{x86_64,aarch64}) >"$a/hotes.sha256"
du -sk "$a" "$b";point_hote;espace

sysroot="$("$RUSTC" --print sysroot)"
[[ "$sysroot" = "${RUSTC:h:h}" && -f "$sysroot/lib/libLLVM.dylib" ]]
export CARGO_TARGET_DIR="$b/OS-build/cargo-verif" DYLD_FALLBACK_LIBRARY_PATH="$sysroot/lib"
[[ ! -e "$b/OS-build/passif" ]]
"$sysroot/lib/rustlib/aarch64-apple-darwin/bin/rust-objcopy" --version >"$a/outil-llvm"
serie_hote passif "$py" -B - "$b/OS-build/passif" <<'PY'
import os,sys,subprocess
from pathlib import Path
sys.path[:0]=["novaOS/tests/vtd_natif","novaOS/tests/ethernet_pci"]
import qualifier_froid as q, construire
out=Path(sys.argv[1])
env=dict(os.environ)
env["DYLD_FALLBACK_LIBRARY_PATH"]=subprocess.check_output([env["RUSTC"],"--print","sysroot"],text=True).strip()+"/lib"
q.passive(out,env,construire.compile)
PY
p="$b/OS-build/passif"
dep="$p/cargo/x86_64-unknown-none/release/novaos.d"
cp "$dep" "$a/live.d"
(cd "$p";shasum -a 256 photo-decodeurs* live-admission-a8* paquets/{alx,e1000e}.elf cargo/x86_64-unknown-none/release/inventaire) | tee "$a/passif.sha256"
du -sk "$b";point_hote;espace
p="$b/OS-build/passif"
[[ ! -e "$p/live.mir" && -f "$p/live-admission-a8" ]]
serie_hote analyse "$py" -B - "$p" <<'PY'
from pathlib import Path
import os, sys, subprocess
out=Path(sys.argv[1])
flags=["-C","no-redzone=yes","-C","relocation-model=static"]
for path,new in ((Path.cwd(),"/nova"),(out,"/build"),(Path.home()/".cargo","/cargo"),(Path.home()/".rustup","/rustup")):
    flags.extend(["--remap-path-prefix",f"{path}={new}"])
env=dict(os.environ,CARGO_TARGET_DIR=str(out/"cargo"),TMPDIR=str(out),
         NOVA_PAQUETS_ETHERNET=str(out/"paquets"),
         NOVA_A8_GESTIONNAIRE=str(out/"cargo/x86_64-unknown-none/release/inventaire"),
         CARGO_ENCODED_RUSTFLAGS="\x1f".join(flags))
env["DYLD_FALLBACK_LIBRARY_PATH"]=subprocess.check_output([env["RUSTC"],"--print","sysroot"],text=True).strip()+"/lib"
subprocess.run(["cargo","rustc","--offline","--locked","--release","--target","x86_64-unknown-none",
                "-p","novaos","--bin","novaos","--features","live-admission-a8","--",
                "-Dunexpected_cfgs","--emit=mir="+str(out/"live.mir")],check=True,cwd="novaOS",env=env)
PY
[[ -s "$p/live.mir" ]]
(cd "$p";shasum -a 256 live.mir cargo/x86_64-unknown-none/release/novaos;wc -c live.mir) |tee "$a/mir.sha256"
du -sk "$b";point_hote;espace
S="$b/candidat"
point_hote
mkdir "$b/OS-build/standard"
serie_hote ordinaire "$py" -B - "$b/OS-build/standard" <<'PY'
from pathlib import Path
import os,subprocess,sys,hashlib,shutil
o=Path(sys.argv[1])
env=dict(os.environ,CARGO_TARGET_DIR=str(o/"cargo"),TMPDIR=str(o))
for nom, features in [("defaut", []),("video",["--features","live-video-6a"])]:
    subprocess.run(["cargo","build","--offline","--locked","--release","--target","x86_64-unknown-none","-p","novaos","--bin","novaos",*features],check=True,cwd="novaOS",env=env)
    p=o/"cargo/x86_64-unknown-none/release/novaos"
    shutil.copyfile(p,o/nom)
    print(hashlib.sha256(p.read_bytes()).hexdigest(),nom)
PY
point_hote;espace
S="$b/system"
sysroot="$("$RUSTC" --print sysroot)"
[[ "$sysroot" = "${RUSTC:h:h}" && -f "$sysroot/lib/libLLVM.dylib" ]]
export CARGO_TARGET_DIR="$b/OS-build/cargo-base" DYLD_FALLBACK_LIBRARY_PATH="$sysroot/lib"
[[ ! -e "$b/OS-build/reference" ]]
"$sysroot/lib/rustlib/aarch64-apple-darwin/bin/rust-objcopy" --version >"$a/outil-llvm-base"
serie_hote reference "$py" -B - "$b/OS-build/reference" <<'PY'
import os,sys,subprocess
from pathlib import Path
sys.path[:0]=["novaOS/tests/vtd_natif","novaOS/tests/ethernet_pci"]
import qualifier_froid as q, construire
out=Path(sys.argv[1])
env=dict(os.environ)
env["DYLD_FALLBACK_LIBRARY_PATH"]=subprocess.check_output([env["RUSTC"],"--print","sysroot"],text=True).strip()+"/lib"
q.passive(out,env,construire.compile)
PY
p="$b/OS-build/reference"

(cd "$b/OS-build/reference";shasum -a 256 photo-decodeurs* live-admission-a8* paquets/{alx,e1000e}.elf cargo/x86_64-unknown-none/release/inventaire) >"$a/base.sha256"
diff -u "$ref47/passif.sha256" "$a/base.sha256" || [[ $? == 1 ]]
du -sk "$a" "$b";point_hote;espace
S="$b/system"
serie_hote constant "$py" -B - "$b/OS-build/constant" "$b/candidat" <<'PY'
from pathlib import Path
import os,sys,hashlib
sys.path.insert(0,"novaOS/tests/vtd_natif")
import qualifier_froid as q
out=Path(sys.argv[1])
out.mkdir(mode=0o700)
target="x86_64-unknown-none"
release=out/"cargo"/target/"release"
base=q.NOVA/"user/gestionnaire-4d/acteur.ld"
script=Path(sys.argv[2])/"novaOS/user/gestionnaire-4d/acteur.ld"
assert base.read_bytes()==script.read_bytes()
flags=["-C","no-redzone=yes","-C","relocation-model=static"]
for path,new in ((q.ROOT,"/nova"),(out,"/build"),(Path.home()/".cargo","/cargo"),(Path.home()/".rustup","/rustup")):
    flags.extend(["--remap-path-prefix",f"{path}={new}"])
env=dict(os.environ,CARGO_TARGET_DIR=str(out/"cargo"),TMPDIR=str(out),NOVA_PAQUETS_ETHERNET=str(out.parent/"reference/paquets"))
cargo=["cargo","build","--offline","--locked","--release","--target",target]
env["CARGO_ENCODED_RUSTFLAGS"]="\x1f".join(flags+["-C","link-arg=-zmax-page-size=4096","-C",f"link-arg=-T{script}"])
q.run(*cargo,"--manifest-path","user/gestionnaire-4d/Cargo.toml","--bin","inventaire","--features","inventaire-passif",env=env)
acteur=out.parent/"passif/cargo"/target/"release/inventaire"
for p in (script,release/"inventaire",acteur):
    print(hashlib.sha256(p.read_bytes()).hexdigest(),p.name,flush=True)
env.update(NOVA_A8_GESTIONNAIRE=str(acteur),CARGO_ENCODED_RUSTFLAGS="\x1f".join(flags))
for feature in ("photo-decodeurs","live-admission-a8"):
    q.run(*cargo,"-p","novaos","--features",feature,env=env)
    q.save(release/"novaos",out/feature,env,("nova_start","nova_a8_terminal","nova_a8_identifier_pilote"))
PY
(cd "$b/OS-build/constant";shasum -a 256 photo-decodeurs* live-admission-a8* cargo/x86_64-unknown-none/release/inventaire) | tee "$a/constant.sha256"
du -sk "$a" "$b";point_hote;espace
d="$b/OS-build/natif"
for n in c-arm64 c-x86_64 rust-arm64 rust-x86_64 exclusions; do
 [[ ! -e "$a/$n" ]];cp "$d/$n" "$a/$n"
done
cmp "$a/c-arm64" "$a/c-x86_64";cmp "$a/rust-arm64" "$a/rust-x86_64"
(cd "$d";shasum -a 256 diagnostic.efi diag.obj cargo/x86_64-unknown-none/release/novaos bsp.mir hote-arm64 hote-x86_64 bsp-arm64 bsp-x86_64) > "$a/natif.sha256"
(cd "$b/OS-build/standard";shasum -a 256 defaut video) > "$a/standard.sha256"

"$py" -B "$D/relire.py" "$a" --extraire "$b/candidat"
for isa in arm64 x86_64;do
 /usr/bin/arch "-$isa" /usr/bin/python3 -B "$D/relire.py" "$a" >"$a/bilan-$isa"
done
cmp "$a/bilan-arm64" "$a/bilan-x86_64"
cat "$a/bilan-arm64"

du -sk "$a" "$b";point_hote;espace
```

FR — Garder les preuves minimales de cette reproduction dans l’archive privée prévue. Contrôler leur relecture, les dépendances, les fichiers ouverts, le verrou et les empreintes des deux assemblages avant de retirer le seul répertoire temporaire de la reproduction. Le script de retrait archivé vise exclusivement le lot initial.

EN — Preserve minimal evidence from this reproduction in the project’s private archive. Check the evidence, dependencies, open files, lock and both assembly receipts before removing only the reproduction directory. The archived cleanup checks are specific to the original run.
