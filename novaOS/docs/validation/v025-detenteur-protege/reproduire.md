# Détenteur NVMe protégé · Protected NVMe owner

13 décembre 2026 · [FR](README.md) · [EN](README.en.md) · [Lecteur](controle.py) · [Tests](test_controle.py)

## Relecture des 28 pièces · Replay of the 28 records

FR — Depuis la racine Foundation de NovaOS, avec les neuf sources verrouillées disponibles localement. Le manifeste couvre les extraits, leurs entrées et les résultats. Les mutations se font en mémoire. Ce premier bloc ne compile rien. Le chemin privé de l’archive est réservé au poste de qualification.

EN — Start at the Foundation NovaOS root with all nine locked sources available locally. The manifest covers the extracts, their inputs and the results. Mutations run in memory. This block does not compile anything. The private archive path is specific to the qualification host.

```zsh
set -eu
set -o pipefail
export GIT_NO_LAZY_FETCH=1 GIT_NO_REPLACE_OBJECTS=1 GIT_ALLOW_PROTOCOL=file
a="$(cd ../../.. && pwd -P)/OS-archives/v025-detenteur-protege-1312"
D=novaOS/docs/validation/v025-detenteur-protege
(cd "$a"; echo 'b16e7426870dd53374dc049c1b116e76e4205348952195cec598cbacdbe5b2d9  MANIFESTE'|shasum -c -;shasum -a 256 -c MANIFESTE >/dev/null)
shasum -a 256 -c "$a/verrous"
shasum -a 256 -c "$a/lecteurs.sha256"
for mode in arm64 x86_64;do
  /usr/bin/arch "-$mode" /usr/bin/python3 -B "$D/test_controle.py" "$a"|cmp - "$a/bilan-$mode"
done
git merge-base --is-ancestor bdfeb865fc8a99a65846bf6450360a090c8e26f6 HEAD
git -C ../NovaKernel merge-base --is-ancestor ae396dff56ba9bb69fea199a77187011b7dcf70e HEAD
```

## Reconstitution native · Native rebuild

FR — Les deux blocs suivants se suivent dans le même shell zsh, sur les versions locales précisées dans le bilan. Dépendances déjà installées, compilateur stable rustc 1.99.1, cibles Darwin et x86_64-unknown-none, outils LLVM, Rosetta, Python 3.15.3 et Python système. Le script partagé vérifie aussi ses outils historiques par empreinte. Il ne lance aucun chargeur. Réserver 30 Gio libres en plus du pic mesuré de 1,16 Gio. Le script conserve sa marge de vérification historique de 50 Gio. Le reçu cible la révision mesurée, antérieure aux lecteurs de ce dossier. Le MIR est un second appel au compilateur. Les ELF du premier appel sont conservés à part pour l’analyse.

EN — Run the next two blocks in the same zsh shell on the recorded local revisions. Use the existing stable rustc 1.99.1, Darwin and x86_64-unknown-none targets, LLVM tools, Rosetta, Python 3.15.3 and system Python. The shared script also verifies the hashes of its historical tools. No bootloader runs. Keep 30 GiB free in addition to the measured 1.16 GiB peak. The script retains its historical 50 GiB check. The receipt pins the measured revision before these readers. A second compiler invocation emits MIR. The first invocation’s ELFs are kept separate for analysis.

```zsh
set -eu
set -o pipefail
umask 077
t="$(cd ../../.. && pwd -P)"
export LOT="detenteur-reproduction-$$"
export ARCHIVE="$t/OS-build/NovaOS/$LOT/preuves"
export LAB="$t/OS-worktrees/tmp/ovmf-net-outils-20261125/venv12/bin/python"
export LIM="$t/OS-archives/historique-worktrees-20261207/preuves-lancement-generique-elf/selection-privee-v_5rasw6/limine-10.8.5.tar.xz"
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
D=novaOS/docs/validation/v025-detenteur-protege
D42=novaOS/docs/validation/v025-attribution-stockage
D43=novaOS/docs/validation/v025-affectation-stockage
ref44=$t/OS-archives/v025-affectation-stockage-1312
espace
[[ ! -e "$b" && ! -L "$b" && ! -e "$a" && ! -L "$a" ]]
[[ $(git rev-parse 00700964) = bdfeb865fc8a99a65846bf6450360a090c8e26f6 && $(git -C ../NovaKernel rev-parse HEAD) = ae396dff56ba9bb69fea199a77187011b7dcf70e ]]
for r in . ../NovaKernel ../NovaDrivers ../NovaNet;do [[ "$(git -C "$r" branch --show-current)" = codex/ethernet-pcie-v025 && -z "$(git -C "$r" status --porcelain)" ]];done
(cd "$ref44";echo 'ad00b0ed794bfcbef6ae72aba374722163ff10401150f0cf3eb9d19b02a362ae  MANIFESTE'|shasum -c -;shasum -a 256 -c MANIFESTE >/dev/null)
mkdir -m 700 "$b" "$a" "$b/tmp" "$b/OS-build"
shasum -a 256 components/*.lock.json >"$a/verrous"
cmp "$a/verrous" "$ref44/verrous-final"
{ date -u;df -k .; "$RUSTC" -vV; cargo -V; "$py" -V; for r in . ../NovaKernel ../NovaDrivers ../NovaNet;do git -C "$r" status --short --branch;git -C "$r" rev-parse HEAD;done; } >"$a/bases"
assemble bdfeb865fc8a99a65846bf6450360a090c8e26f6 "$S"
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
"$py" -B "$D43/parcours.py" "$S" --dep-live "$a/live.d" |tee "$a/parcours.log"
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
```

## Hôtes, extraction et relecture · Host tests, extraction and replay

FR — Vérifier les résultats par ISA, les refus de compilation et les 19 contre-épreuves, puis comparer la seconde extraction aux octets de la première. Les chemins locaux de dépendances peuvent varier avec le répertoire de travail. Ne pas remplacer le constat archivé. Le témoin des dossiers est comparé octet par octet au lot antérieur.

EN — Check results per ISA, expected compiler rejections and the 19 negative checks, then compare both extracts byte for byte. Local dependency paths may vary with the build directory. Keep the archived record unchanged. Compare the platform report with the preceding run byte for byte.

```zsh
serie_hote emprunt "$py" -B "$V/remise_fermee.py" "$b/OS-build/emprunt" --emprunt-nvme
serie_hote cooperation "$py" -B "$F/hotes.py" "$b/OS-build/host"
rapports="$t/OS-archives/v025-courtier-passif/physique/rapports"
serie_hote trajets "$py" -B "$F/trajets.py" "$rapports" "$b/OS-build/host"
cmp "$ref44/trajets.log" "$a/trajets.log"
point_hote;espace
(cd "$S"; PATH=/usr/bin:$PATH "$py" -B components/check_sdk_registry.py "$O") >"$a/abi" 2>&1 || { tail -5 "$a/abi"; exit 1; }
tail -3 "$a/abi";point_hote;espace
for cpu in aarch64 x86_64;do
 isa=$cpu;[[ $cpu != aarch64 ]]||isa=arm64
 exe="$b/OS-build/5u-$cpu"
 point_hote;espace
 run "$RUSTC" --edition=2024 --target "$cpu-apple-darwin" -Coverflow-checks=yes --test novaOS/boot/diagnostic-5u/lib.rs -o "$exe"
 lipo -verify_arch "$isa" "$exe"
 serie_hote "5u-$cpu" /usr/bin/arch "-$isa" "$exe" --test-threads=1 couverture_declaree_sans_autorite alias_inconnu chemin_multisaut domaine_partage_alias conservation_racine deux_unites hpet_borne_au_groupe preuve_acs_absente fenetre_subordonnee perimetre_commun racine_partagee unite_conservee_groupe journal_efi_reprises politique_ne_peut_preter
done
diff <(grep '^test tests::' "$a/5u-aarch64.log") <(grep '^test tests::' "$a/5u-x86_64.log")
(cd "$b";shasum -a 256 OS-build/5u-* OS-build/host/{x86_64,aarch64}/validation OS-build/emprunt/{x86_64,aarch64}) >"$a/hotes.sha256"
du -sk "$b";point_hote;espace
espace
"$py" -B "$D/controle.py" "$a" --extraire "$S"
wc -lc "$a/constat.json"
for mode in arm64 x86_64;do
  /usr/bin/arch "-$mode" /usr/bin/python3 -B "$D/test_controle.py" "$a" >"$b/tmp/bilan-$mode"
done
cmp "$b/tmp/bilan-arm64" "$b/tmp/bilan-x86_64"
cat "$b/tmp/bilan-arm64";grep -c '^Rejet attendu' "$b/tmp/bilan-arm64"
point_hote;espace
z44="$b/tmp/relecture"
mkdir -m 700 "$z44"
cp "$a"/{recu.json,live.d,mir.sha256,passif.sha256} "$z44/"
"$py" -B "$D/controle.py" "$z44" --extraire "$S" |tee "$a/controle-source.log"
cmp "$z44/constat.json" "$a/constat.json"
(cd "$b";shasum -c "$a/hotes.sha256")
p="$b/OS-build/passif"
(cd "$p";shasum -c "$a/passif.sha256";head -2 "$a/mir.sha256" |shasum -c -)
for mode in arm64 x86_64;do
  /usr/bin/arch "-$mode" /usr/bin/python3 -B "$D/test_controle.py" "$a" >"$a/bilan-$mode"
  cmp "$b/tmp/bilan-$mode" "$a/bilan-$mode"
done
cmp "$a/bilan-arm64" "$a/bilan-x86_64"
shasum -a 256 "$D/controle.py" "$D/test_controle.py" "$D43/parcours.py" "$D42/parcours.py" >"$a/lecteurs.sha256"
shasum -a 256 "$(command -v llvm-nm)" "$(command -v llvm-objdump)" >"$a/llvm.sha256"
du -sk "$a" "$b"
point_hote;espace
git status --short --branch
```

FR — La reproduction place ses résultats sous le nouveau répertoire privé de `OS-build/NovaOS`. En garder les pièces minimales et contrôler les empreintes, le reçu, les dépendances des arbres, les fichiers ouverts, les processus et le verrou avant de retirer uniquement ce répertoire. L’examen et le reçu de retrait archivés visent le chemin initial. Ne pas les appliquer tels quels à une autre reproduction.

EN — Reproduction writes to its own private directory under `OS-build/NovaOS`. Keep minimal evidence and verify hashes, the receipt, worktree dependencies, open files, processes and the lock before removing only that directory. The archived preflight and cleanup record refer to the original path and must not be applied unchanged to another run.
