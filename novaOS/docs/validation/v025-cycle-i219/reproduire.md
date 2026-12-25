# D5 · Recette hors ligne / Offline procedure

13 décembre 2026 · [FR](README.md) · [EN](README.en.md) · [Sondes / probes](avant.py) · [Lecteur / reader](relire.py)

## Relecture des 48 pièces / Replay of the 48 records

FR — Depuis la racine Foundation de NovaOS à la remise. Les archives restent privées sur le poste de qualification. Cette étape vérifie le manifeste, la filiation, les éditions du code et les résultats des deux ISA sans recompiler.

EN — Start at the delivered NovaOS Foundation root. Evidence remains on the private qualification host. This step checks the manifest, ancestry, code versions and results on both ISAs without compiling.

```zsh
set -eu
set -o pipefail
export GIT_NO_LAZY_FETCH=1 GIT_NO_REPLACE_OBJECTS=1 GIT_ALLOW_PROTOCOL=file
a="$(cd ../../.. && pwd -P)/OS-archives/v025-cycle-i219-1312"
D=novaOS/docs/validation/v025-cycle-i219
(cd "$a"; echo 'f79df39f6319434b1aee037017d15b0e01e079eb16258eec9c77b226ae239b86  MANIFESTE'|shasum -c -;shasum -a 256 -c MANIFESTE >/dev/null)
shasum -a 256 -c "$a/verrous-final"
shasum -a 256 -c "$a/lecteurs.sha256"
for mode in arm64 x86_64;do
  /usr/bin/arch "-$mode" /usr/bin/python3 -B "$D/relire.py" "$a"|cmp - "$a/bilan-$mode"
done
git merge-base --is-ancestor ad8e4204c03cee933909fc2fdfd6e4ad7293ffc8 HEAD
git -C ../NovaKernel merge-base --is-ancestor 077c711a174af8ef24edaa1efee7f6e1a7e712fa HEAD
```

## Reproduction sur hôte / Host reproduction

FR — Exécuter les deux blocs suivants dans un même zsh depuis cette racine et avec NovaKernel à `077c711a`. Les neuf dépôts verrouillés, les rapports historiques, l’acteur de test épinglé et les outils locaux sont requis. Le script partagé vérifie aussi ses outils historiques. Aucun démarrage. Sur le poste utilisé, rustc 1.99.1, Darwin ARM64 et Rosetta, cible x86_64-unknown-none, Python système et 3.15.3, LLVM. Réserver au moins 30 Gio en plus du travail. Le garde local de la recette exige 50 Gio disponibles avant chaque série.

EN — Run the next two blocks in one zsh session from that root with NovaKernel at `077c711a`. Requires the nine pinned local components, historical reports, pinned test actor and local tools. The shared script also verifies its historical tools. No boot. The test host used rustc 1.99.1, Darwin ARM64 and Rosetta, x86_64-unknown-none, system Python and 3.15.3, LLVM. Keep 30 GiB free in addition to the work area. This recipe checks for 50 GiB before each series.

FR — Le premier échec attendu correspond aux quatre écarts du Port initial, vérifiés par le script. Le second distingue le refus anticipé dans l’ancien témoin du contrôle plus tardif. Le témoin rectifié exige les deux.

EN — The script checks four expected failures on the original Port. The second expected failure identifies the earlier refusal in the old test. The updated test requires rejection at both stages.

```zsh
set -eu
set -o pipefail
umask 077
t="$(cd ../../.. && pwd -P)"
export LOT="cycle-reproduction-$$"
export ARCHIVE="$t/OS-build/NovaOS/$LOT/preuves"
export LAB="$t/OS-worktrees/tmp/ovmf-net-outils-20261125/venv12/bin/python"
export LIM="$t/OS-archives/historique-worktrees-20261207/preuves-lancement-generique-elf/selection-privee-v_5rasw6/limine-10.8.5.tar.xz"
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
D=novaOS/docs/validation/v025-cycle-i219
ref45=$t/OS-archives/v025-detenteur-protege-1312
base=944e11814660c4e66b3e26f64cf1818fc02dc550
produit=feb8b8385ddd2d33565cb71120fefbc78a704638
temoin=ad8e4204c03cee933909fc2fdfd6e4ad7293ffc8
port=novaOS/kernel/src/hardware/physical_dma/port_oem.rs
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
(cd ../NovaKernel;shasum -a 256 "$port") >"$a/noyau.sha256"
[[ $(git -C ../NovaKernel rev-parse HEAD) = 077c711a174af8ef24edaa1efee7f6e1a7e712fa ]]
for phase in system candidat temoin;do
 case "$phase" in
  system) ref=$base;verrous=verrous;recu=recu ;;
  candidat) ref=$produit;verrous=verrous-final;recu=recu-final ;;
  temoin) ref=$temoin;verrous=verrous-final;recu=recu-temoin ;;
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
S="$b/system"
serie_hote original "$py" -B "$O/$D/avant.py" "$b/OS-build/original" "$b/candidat/$port"
S="$b/candidat"
serie_hote reservation "$py" -B "$V/reservation.py" "$b/OS-build/reservation"
point_hote;espace
if run "$py" -B "$F/hotes.py" "$b/OS-build/host" >"$a/cooperation.log" 2>&1;then exit 2;fi
grep -F 'fin_bail::tgp_fin_de_bail ... FAILED' "$a/cooperation.log"
grep -F 'Some("sources")' "$a/cooperation.log"
grep -F 'Some("profil")' "$a/cooperation.log"
S="$b/temoin"
serie_hote cooperation-fin "$py" -B "$F/hotes.py" "$b/OS-build/host-final"
serie_hote prise "$py" -B "$V/remise_fermee.py" "$b/OS-build/prise" --prise-froide
for cpu in aarch64 x86_64;do
 isa=$cpu;[[ $cpu != aarch64 ]]|| isa=arm64
 exe="$b/OS-build/prise/$cpu"
 run /usr/bin/arch "-$isa" "$exe" --test-threads=1 --exact amont::decodeurs_jusqu_aux_registres_sans_gcd amont::remise_mac_tests::transfert_uefi_cible_et_duree >"$a/points-$isa"
 grep '2 passed' "$a/points-$isa"
done
rapports="$t/OS-archives/v025-courtier-passif/physique/rapports"
serie_hote trajets "$py" -B "$F/trajets.py" "$rapports" "$b/OS-build/host-final"
cmp "$ref45/trajets.log" "$a/trajets.log"
point_hote;espace
(cd "$S"; PATH=/usr/bin:$PATH "$py" -B components/check_sdk_registry.py "$O") >"$a/abi" 2>&1 || { tail -5 "$a/abi"; exit 1; }
(cd "$b";shasum -a 256 OS-build/host-final/{x86_64,aarch64}/validation OS-build/{reservation,prise,original}/{x86_64,aarch64}) >"$a/hotes.sha256"
du -sk "$a" "$b";point_hote;espace
```

## Produit passif, typages et exclusions / Passive build, type checks and exclusions

FR — Le nom de configuration `ethernet_auto` manque au typage strict isolé de `vtd-natif-q35` sur les deux versions. La recette vérifie cette erreur puis déclare le nom au compilateur sans activer la configuration. Les autres profils conservent leurs propres réglages. Le lecteur réutilise uniquement les fonctions de décodage et de contrôle MIR et ELF du dossier précédent avec les reçus du présent lot. Comparer les résultats sémantiques. Les chemins locaux et durées peuvent changer les empreintes des produits reconstruits.

EN — The isolated strict check for `vtd-natif-q35` lacks the `ethernet_auto` configuration name in both versions. Verify this error and declare the name without enabling the option. Other profiles retain their settings. The reader reuses the previous MIR and ELF checks with this campaign’s own receipts. Compare semantic results. Local paths and timings can affect rebuilt hashes.

```zsh
S="$b/candidat"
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
mkdir -p "$b/OS-build/cargo-verif"
rep=$t/OS-archives/v025-agents-1213
(cd "$rep"
 echo 'dc9b5f72c07c3b5564f20addc9778b8ad388296327e03ae12258b885510392d7  MANIFESTE' |shasum -a 256 -c -
 grep '  elf-2/acteur.elf$' MANIFESTE | shasum -a 256 -c -
 shasum -a 256 MANIFESTE elf-2/acteur.elf) >"$a/acteur"
export NOVA_THREAD_PROBE_ELF="$rep/elf-2/acteur.elf"
sysroot="$("$RUSTC" --print sysroot)"
[[ "$sysroot" = "${RUSTC:h:h}" && -f "$sysroot/lib/libLLVM.dylib" ]]
export CARGO_TARGET_DIR="$b/OS-build/cargo-verif" DYLD_FALLBACK_LIBRARY_PATH="$sysroot/lib"
export RUSTFLAGS="-Dunexpected_cfgs"
for profil in ethernet-oem-froid-ram ethernet-oem-ram;do
  serie_hote "types-$profil" cargo check --release --locked --offline --target x86_64-unknown-none --manifest-path novaOS/Cargo.toml -p novaos --features "$profil"
done

point_hote;espace
args=(cargo check --release --locked --offline --target x86_64-unknown-none --manifest-path novaOS/Cargo.toml -p novaos --features vtd-natif-q35)
if run "${args[@]}" >"$a/types-vtd-natif-q35.log" 2>&1;then exit 2;fi
S="$b/system"
export CARGO_TARGET_DIR="$b/OS-build/cargo-verif-avant"
args=(cargo check --release --locked --offline --target x86_64-unknown-none --manifest-path novaOS/Cargo.toml -p novaos --features vtd-natif-q35)
point_hote;espace
if run "${args[@]}" >"$a/types-vtd-base.log" 2>&1;then exit 2;fi
for f in "$a/types-vtd-base.log" "$a/types-vtd-natif-q35.log";do grep -F 'error: unexpected `cfg` condition name: `ethernet_auto`' "$f";done
S="$b/candidat"
export CARGO_TARGET_DIR="$b/OS-build/cargo-verif"
export RUSTFLAGS='-Dunexpected_cfgs --check-cfg=cfg(ethernet_auto)'
serie_hote types-vtd-nom "${args[@]}"
unset RUSTFLAGS
serie_hote exclusions "$py" -B "$V/test_exclusions_remise.py" --froid
unset NOVA_THREAD_PROBE_ELF
du -sk "$a" "$b"
point_hote;espace

"$py" -B "$D/relire.py" "$a" --extraire "$b/candidat"
for isa in arm64 x86_64;do
 /usr/bin/arch "-$isa" /usr/bin/python3 -B "$D/relire.py" "$a" >"$a/bilan-$isa"
done
cmp "$a/bilan-arm64" "$a/bilan-x86_64"
cat "$a/bilan-arm64"

(cd "$b";shasum -a 256 -c "$a/hotes.sha256")
(cd "$b/OS-build/passif";shasum -a 256 -c "$a/passif.sha256")
du -sk "$b";point_hote;espace
```

FR — La reproduction place ses résultats sous le nouveau répertoire privé de `OS-build/NovaOS`. En garder les pièces minimales et contrôler les empreintes, le reçu, les dépendances des arbres, les fichiers ouverts, les processus et le verrou avant de retirer uniquement ce répertoire. L’examen et le reçu de retrait archivés visent le chemin initial. Ne pas les appliquer tels quels à une autre reproduction.

EN — Reproduction writes to its own private directory under `OS-build/NovaOS`. Keep minimal evidence and verify hashes, the receipt, worktree dependencies, open files, processes and the lock before removing only that directory. The archived preflight and cleanup record refer to the original path and must not be applied unchanged to another run.
