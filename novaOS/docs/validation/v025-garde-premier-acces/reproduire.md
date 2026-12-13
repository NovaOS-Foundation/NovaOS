# D5 · Recette du premier accès / First access verification

13 décembre 2026 · [FR](README.md) · [EN](README.en.md) · [Lecteur / Reader](relire.py) · [Tests](../../../tests/vtd_natif/garde_premier_acces.rs)

## Relecture des 39 pièces / Replay of the 39 records

FR — Depuis la racine Foundation de NovaOS à la remise. Les archives privées restent sur le poste de qualification. Cette étape vérifie les empreintes, la filiation et le résultat des deux ISA sans compilation.

EN — Start at the delivered NovaOS Foundation root. Private evidence stays on the qualification host. This step checks hashes, ancestry and results on both architectures without building.

```zsh
set -eu
set -o pipefail
export GIT_NO_LAZY_FETCH=1 GIT_NO_REPLACE_OBJECTS=1 GIT_ALLOW_PROTOCOL=file
a="$(cd ../../.. && pwd -P)/OS-archives/v025-garde-premier-acces-1312"
D=novaOS/docs/validation/v025-garde-premier-acces
(cd "$a"; echo 'fb166191b5a5cc1093a521d4a4df5fb9aee36bf6f81a80c61a44b0b5e784133c  MANIFESTE'|shasum -c -;shasum -a 256 -c MANIFESTE >/dev/null)
shasum -a 256 -c "$a/verrous-final"
shasum -a 256 -c "$a/lecteurs.sha256"
for mode in arm64 x86_64;do
  /usr/bin/arch "-$mode" /usr/bin/python3 -B "$D/relire.py" "$a"|cmp - "$a/bilan-$mode"
done
git merge-base --is-ancestor 67ac2ecc39b002f083aeded5746f92db9db05ede HEAD
git -C ../NovaKernel merge-base --is-ancestor f9591d7c5e3cbd6f89192380a088a116da606844 HEAD
```

## Assemblage et essais sur hôte / Assembly and host tests

FR — Les deux blocs suivants se suivent dans le même shell zsh sur le poste Darwin de référence, avec les neuf fournisseurs locaux, la chaîne stable enregistrée dans `bases`, les caches hors ligne et les pièces privées des témoins antérieurs. Réserver 30 Gio libres en plus du pic observé de 2,19 Gio. Le script d’environnement historique définit aussi les noms de ressources du banc. Ces commandes ne démarrent aucune VM. Les sondes préparatoires ne comptent pas dans la qualification.

EN — Run the next two blocks in the same zsh shell on the reference Darwin host with all nine local providers, the stable toolchain recorded in `bases`, offline caches and earlier private test data. Keep 30 GiB free in addition to the observed 2.19 GiB peak. The existing environment script also defines lab resource names. No VM is started. Preliminary development runs do not count as qualification.

```zsh
set -eu
set -o pipefail
umask 077
t="$(cd ../../.. && pwd -P)"
export LOT="garde-reproduction-$$"
export ARCHIVE="$t/OS-build/NovaOS/$LOT/preuves"
export LAB="$t/OS-worktrees/tmp/ovmf-net-outils-20261125/venv12/bin/python"
export LIM="$t/OS-archives/historique-worktrees-20261207/preuves-lancement-generique-elf/selection-privee-v_5rasw6/limine-10.8.5.tar.xz"
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
D=novaOS/docs/validation/v025-garde-premier-acces
ref46=$t/OS-archives/v025-cycle-i219-1312
base=db322cba556cd9bfe0e114b08cda67ab9a73fcc2
produit=67ac2ecc39b002f083aeded5746f92db9db05ede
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
(cd ../NovaKernel;shasum -a 256 "$port" novaOS/kernel/src/hardware/physical_dma/natif.rs) >"$a/noyau.sha256"
[[ $(git -C ../NovaKernel rev-parse HEAD) = f9591d7c5e3cbd6f89192380a088a116da606844 ]]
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
cmp "$ref46/trajets.log" "$a/trajets.log"
point_hote;espace
(cd "$S"; PATH=/usr/bin:$PATH "$py" -B components/check_sdk_registry.py "$O") >"$a/abi" 2>&1 || { tail -5 "$a/abi"; exit 1; }
(cd "$b";shasum -a 256 OS-build/host/{x86_64,aarch64}/validation OS-build/{reservation,prise}/{x86_64,aarch64}) >"$a/hotes.sha256"
du -sk "$a" "$b";point_hote;espace
```

## Cible native, exclusions et relecture / Native target, exclusions and verification

FR — Vérifier les ELF et le MIR du profil passif, sans exécuter le noyau. Pour le seul typage `vtd-natif-q35`, déclarer le nom `ethernet_auto` au compilateur sans activer cette option. Le [constat antérieur](../v025-cycle-i219/README.md) explique cette particularité. Les chemins et la chaîne locale peuvent modifier les empreintes après reconstruction. Comparer les constats du lecteur et conserver les nouvelles empreintes à part.

EN — Check the ELF files and MIR of the passive build without running the kernel. For the `vtd-natif-q35` type check only, declare the `ethernet_auto` name to the compiler without enabling the option. See the [earlier report](../v025-cycle-i219/README.en.md). Paths and toolchains may change rebuilt hashes. Compare the reader’s findings and keep new hashes separate.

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
export RUSTFLAGS='-Dunexpected_cfgs --check-cfg=cfg(ethernet_auto)'
serie_hote types-vtd-nom cargo check --release --locked --offline --target x86_64-unknown-none --manifest-path novaOS/Cargo.toml -p novaos --features vtd-natif-q35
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

FR — La reproduction place ses résultats dans un répertoire privé de `OS-build/NovaOS`. En garder les pièces minimales et contrôler les empreintes, le reçu, les dépendances des arbres, les fichiers ouverts, les processus et le verrou avant de retirer uniquement ce répertoire. L’examen et le reçu de retrait archivés visent le chemin initial.

EN — Reproduction writes to its own private directory under `OS-build/NovaOS`. Keep minimal evidence and verify hashes, receipts, dependencies, open files, processes and the lock before removing only that directory. The archived preflight and cleanup record refer to the original path.
