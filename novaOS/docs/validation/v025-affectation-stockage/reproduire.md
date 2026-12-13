# Recette et preuves · Reproduction and evidence

13 décembre 2026 · [FR](README.md) · [EN](README.en.md) · [Relecture / Replay](relire.py)

## Révisions locales · Local revisions

| Composant / Component | Commit |
|---|---|
| NovaOS départ / baseline | `12c088d853aa921179c6a94ac486ffbbbec9a198` |
| NovaKernel départ / baseline | `e603fad22d7bec854332311ec36810d490051a0b` |
| NovaKernel passe / pass | `8dd270e8924e353356e6a667ce7a6f804575531f` |
| NovaKernel superviseur / supervisor | `3dbf804e30b35f2234d4ce536a8919ec2c876594` |
| NovaOS parcours / independent review | `b8fb30284e19b08d4c97119f3d73b11ff897efdb` |
| NovaKernel intégré / integrated | `ae396dff56ba9bb69fea199a77187011b7dcf70e` |
| NovaOS mesuré / measured | `a4c325e3abc64890da8dd44079df7d1de76af302` |
| NovaDrivers | `af5747080584ada2f88130b2bdcec0f74b793dea` |
| NovaNet | `bf3f5920e43b8e17a1a4924e844ef6739a362742` |

Correctif du sélecteur / Selector fix · `6f730baae70bf01778bfeb98513fffff93d9cbbf`

Lecteur de réception / Acceptance reader · `120bbb5355235272e1b5ebfe4fb7e0bdd305ecf9`

## Vérifier sans démarrer · Offline replay

Le lecteur conserve séparément la référence 12c088d8, les démarrages à a4c325e3 et la compilation corrigée à 6f730baa. Exécuter depuis NovaOS Foundation, sur la remise locale. Les archives privées sont nécessaires.

The reader distinguishes baseline 12c088d8, the two boots at a4c325e3 and the corrected build at 6f730baa. Run from this local delivery in the Foundation NovaOS repository with the private archives available.

```zsh
set -eu
set -o pipefail
export PYTHONDONTWRITEBYTECODE=1 GIT_ALLOW_PROTOCOL=file CARGO_NET_OFFLINE=true
archives="$(cd ../../.. && pwd -P)/OS-archives"
a="$archives/v025-affectation-stockage-1312"
d=novaOS/docs/validation/v025-affectation-stockage
verifier_archive() {
  (cd "$1"
   echo "$2  MANIFESTE" | shasum -a 256 -c -
   shasum -a 256 -c MANIFESTE >/dev/null)
}
verifier_archive "$archives/v025-attribution-stockage-1312" bf5fa268d3783d4a7578db1675adc3f39e3b4fb208cfedb98b2d816b68e017a4
verifier_archive "$a" ad00b0ed794bfcbef6ae72aba374722163ff10401150f0cf3eb9d19b02a362ae
for f in verrous-final raccords-final.sha256 lecteur.sha256;do shasum -a 256 -c "$a/$f";done
(cd ../NovaKernel;shasum -a 256 -c "$a/noyau.sha256")
for isa in arm64 x86_64;do
  /usr/bin/arch "-$isa" /usr/bin/python3 -B "$d/relire.py" "$a" | cmp - "$a/bilan-$isa"
done
git -C ../NovaKernel merge-base --is-ancestor e603fad22d7bec854332311ec36810d490051a0b ae396dff56ba9bb69fea199a77187011b7dcf70e
git merge-base --is-ancestor 12c088d853aa921179c6a94ac486ffbbbec9a198 6f730baae70bf01778bfeb98513fffff93d9cbbf
```

## Construction et essais hôtes · Build and host tests

Pour reproduire, employer un nouveau shell Zsh avec les outils privés déjà qualifiés. Exécuter le troisième bloc à la suite du deuxième dans le même shell. Les exécutables Darwin passent par `arch`. Les contrôles Cargo ciblent x86_64-unknown-none. Relire les 40 et 30 verdicts des dossiers existants sans collecte. Les commandes de construction et les essais n’écrivent que dans le répertoire du nouveau lot sous OS-build.

For reproduction, use a fresh Zsh with the existing qualified local tools. Run the third block after the second in the same shell. The Darwin executables run through `arch`. Cargo type checks target x86_64-unknown-none. Reuse the archived sets of 40 and 30 decisions. Build and test output goes into the new campaign directory under OS-build.

```zsh
set -eu
set -o pipefail
umask 077
t="$(cd ../../.. && pwd -P)"
export LOT="affectation-stockage-reproduction-$$"
export ARCHIVE="$t/OS-build/NovaOS/$LOT/preuves"
export LAB="$t/OS-worktrees/tmp/ovmf-net-outils-20261125/venv12/bin/python"
export LIM="$t/OS-archives/historique-worktrees-20261207/preuves-lancement-generique-elf/selection-privee-v_5rasw6/limine-10.8.5.tar.xz"
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
espace
[[ ! -e "$b" && ! -L "$b" ]]
mkdir -p -m 700 "$b" "$a" "$b/tmp" "$b/OS-build"
assemble a4c325e3abc64890da8dd44079df7d1de76af302 "$S"
(cd "$S";"$py" -B components/novacoreutils.py check;shasum -a 256 components/*.lock.json >"$a/verrous-final")
cmp "$a/verrous-final" "$t/OS-archives/v025-affectation-stockage-1312/verrous-final"
cp "$S/components/.novacoreutils.json" "$a/recu.json"
D=novaOS/docs/validation/v025-affectation-stockage
ref43="$t/OS-archives/v025-attribution-stockage-1312"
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

serie_hote emprunt "$py" -B "$V/remise_fermee.py" "$b/OS-build/emprunt" --emprunt-nvme
for cpu in aarch64 x86_64;do
 isa=$cpu;[[ $cpu != aarch64 ]]|| isa=arm64
 exe="$b/OS-build/emprunt/$cpu"
 run /usr/bin/arch "-$isa" "$exe" --test-threads=1 --exact amont::decodeurs_jusqu_aux_registres_sans_gcd amont::remise_mac_tests::transfert_uefi_cible_et_duree >"$a/points-$isa"
 grep '2 passed' "$a/points-$isa"
done
serie_hote invite "$py" -B "$V/remise_fermee.py" "$b/OS-build/invite" --vues-invite
serie_hote alias "$py" -B "$V/remise_fermee.py" "$b/OS-build/alias" --alias-nvme
serie_hote registre "$py" -B "$V/remise_fermee.py" "$b/OS-build/registre" --registre-nvme
for profil in registre emprunt invite;do
  for cpu in aarch64 x86_64;do
    isa=$cpu;[[ $cpu != aarch64 ]]||isa=arm64
    exe="$b/OS-build/$profil/$cpu"
    lipo -verify_arch "$isa" "$exe"
    serie_hote "pci-$profil-$isa" /usr/bin/arch "-$isa" "$exe" --test-threads=1 hardware::pci_inventory::tests:: --skip profil_nvme_q35
  done
  diff <(grep '^test hardware' "$a/pci-$profil-arm64.log") <(grep '^test hardware' "$a/pci-$profil-x86_64.log")
done
diff <(grep '^test hardware' "$a/pci-registre-arm64.log") <(grep '^test hardware' "$a/pci-emprunt-arm64.log")
diff <(grep '^test hardware' "$a/pci-registre-arm64.log") <(grep '^test hardware' "$a/pci-invite-arm64.log")

serie_hote froid "$py" -B "$V/remise_fermee.py" "$b/OS-build/froid" --prise-froide
serie_hote continuite "$py" -B "$V/remise_fermee.py" "$b/OS-build/continuite"
serie_hote reservation "$py" -B "$V/reservation.py" "$b/OS-build/reservation"
serie_hote cooperation "$py" -B "$F/hotes.py" "$b/OS-build/host"
rapports="$t/OS-archives/v025-courtier-passif/physique/rapports"
serie_hote trajets "$py" -B "$F/trajets.py" "$rapports" "$b/OS-build/host"
point_hote
(cd "$S"; PATH=/usr/bin:$PATH "$py" -B components/check_sdk_registry.py "$O") >"$a/abi" 2>&1 || { tail -5 "$a/abi"; exit 1; }
tail -3 "$a/abi";point_hote;espace
for cpu in aarch64 x86_64;do
 isa=$cpu;[[ $cpu != aarch64 ]]||isa=arm64
 exe="$b/OS-build/5u-$cpu"
 point_hote;espace
 run "$RUSTC" --edition=2024 --target "$cpu-apple-darwin" -Coverflow-checks=yes --test novaOS/boot/diagnostic-5u/lib.rs -o "$exe"
 lipo -verify_arch "$isa" "$exe"
 serie_hote "5u-$cpu" /usr/bin/arch "-$isa" "$exe" --test-threads=1 garde:: reprise_native:: perimetre_commun racine_partagee journal_efi_reprises unite_conservee_groupe remise_froide_isole rtps_sans_tes aucune_ecriture_sur_heritage remise_plateforme:: refus_si_sata_change politique_ne_peut_preter domaine_partage_alias deux_sens_alias_et_limites_decodeur
done
point_hote;espace


(
S=$b/corrige
assemble 6f730baae70bf01778bfeb98513fffff93d9cbbf "$S"
(cd "$S";"$py" -B components/novacoreutils.py check;shasum -c "$a/verrous-final")
cp "$S/components/.novacoreutils.json" "$a/recu-final.json"
S=$b/corrige
serie_hote emprunt-final "$py" -B "$V/remise_fermee.py" "$b/OS-build/emprunt-final" --emprunt-nvme
for cpu in aarch64 x86_64;do
 isa=$cpu;[[ $cpu != aarch64 ]]|| isa=arm64
 exe="$b/OS-build/emprunt-final/$cpu"
 lipo -verify_arch "$isa" "$exe"
 run /usr/bin/arch "-$isa" "$exe" --test-threads=1 --exact amont::decodeurs_jusqu_aux_registres_sans_gcd amont::remise_mac_tests::transfert_uefi_cible_et_duree >"$a/points-final-$isa"
 grep '2 passed' "$a/points-final-$isa"
done
point_hote;espace

rep=$t/OS-archives/v025-agents-1213
(cd "$rep"
 echo 'dc9b5f72c07c3b5564f20addc9778b8ad388296327e03ae12258b885510392d7  MANIFESTE' |shasum -a 256 -c -
 grep '  elf-2/acteur.elf$' MANIFESTE | shasum -a 256 -c -
 shasum -a 256 MANIFESTE elf-2/acteur.elf)
export NOVA_THREAD_PROBE_ELF="$rep/elf-2/acteur.elf"
sysroot="$("$RUSTC" --print sysroot)"
[[ "$sysroot" = "${RUSTC:h:h}" && -f "$sysroot/lib/libLLVM.dylib" ]]
export CARGO_TARGET_DIR="$b/OS-build/cargo-verif" DYLD_FALLBACK_LIBRARY_PATH="$sysroot/lib"
[[ ! -e "$b/OS-build/passif-final" ]]
"$sysroot/lib/rustlib/aarch64-apple-darwin/bin/rust-objcopy" --version >"$a/outil-llvm"
export RUSTFLAGS="-Dunexpected_cfgs"
serie_hote passif-final "$py" -B - "$b/OS-build/passif-final" <<'PY'
import os,sys,subprocess
from pathlib import Path
sys.path[:0]=["novaOS/tests/vtd_natif","novaOS/tests/ethernet_pci"]
import qualifier_froid as q, construire
out=Path(sys.argv[1])
env=dict(os.environ)
env["DYLD_FALLBACK_LIBRARY_PATH"]=subprocess.check_output([env["RUSTC"],"--print","sysroot"],text=True).strip()+"/lib"
q.passive(out,env,construire.compile)
PY
dep="$b/OS-build/passif-final/cargo/x86_64-unknown-none/release/novaos.d"
cp "$dep" "$a/live-final.d"
grep -o '.\{0,30\}admission_a8.rs' "$a/live-final.d"|head -1
point_hote;espace

point_hote;espace
"$py" -B "$D/parcours.py" "$S" --dep-live "$a/live-final.d" |tee "$a/parcours-final.log"
(cd "$b/OS-build/passif-final";shasum -a 256 photo-decodeurs* live-admission-a8* paquets/{alx,e1000e}.elf cargo/x86_64-unknown-none/release/inventaire) >"$a/passif-final.sha256"
du -sk "$b" "$a";point_hote

mkdir -p "$b/OS-build/cargo-verif"
rep=$t/OS-archives/v025-agents-1213
(cd "$rep"
 echo 'dc9b5f72c07c3b5564f20addc9778b8ad388296327e03ae12258b885510392d7  MANIFESTE' |shasum -a 256 -c -
 grep '  elf-2/acteur.elf$' MANIFESTE | shasum -a 256 -c -
 shasum -a 256 MANIFESTE elf-2/acteur.elf)
export NOVA_THREAD_PROBE_ELF="$rep/elf-2/acteur.elf"
sysroot="$("$RUSTC" --print sysroot)"
[[ "$sysroot" = "${RUSTC:h:h}" && -f "$sysroot/lib/libLLVM.dylib" ]]
export CARGO_TARGET_DIR="$b/OS-build/cargo-verif" DYLD_FALLBACK_LIBRARY_PATH="$sysroot/lib"
[[ -e "$CARGO_TARGET_DIR" ]]
"$sysroot/lib/rustlib/aarch64-apple-darwin/bin/rust-objcopy" --version |cmp - "$a/outil-llvm"
export RUSTFLAGS="-Dunexpected_cfgs"
serie_hote types-verif cargo check --release --locked --offline --target x86_64-unknown-none --manifest-path novaOS/Cargo.toml -p novaos --features ethernet-oem-froid-ram
if grep -E 'rust-objcopy|SIGABRT' "$a/types-verif.log";then exit 2;fi
point_hote;espace
unset RUSTFLAGS
serie_hote exclusions "$py" -B "$V/test_exclusions_remise.py" --froid
point_hote;espace
serie_hote exclusions-registre "$py" -B "$V/test_exclusions_remise.py" --registre
unset NOVA_THREAD_PROBE_ELF
serie_hote exclusions-vues "$py" -B "$V/test_exclusions_remise.py" --vues
serie_hote exclusions-titulaire "$py" -B "$V/test_exclusions_remise.py" --titulaire
serie_hote exclusions-domaine "$py" -B "$V/test_exclusions_remise.py" --domaine
for profil in nvme-domaine-lab nvme-titulaire-lab nvme-vues-lab nvme-registre-lab nvme-lab vtd-lab net-q35-lab;do
  serie_hote "types-$profil" cargo check --release --locked --offline --target x86_64-unknown-none --manifest-path novaOS/Cargo.toml -p novaos --features "$profil"
done
point_hote;espace

if grep -E 'unexpected .cfg|^error' "$a"/{types-verif,passif-final}.log;then exit 2;fi
)
```

Le refus initial de sélection figure dans `types-refus-a4c325e3.log`. Le vérifier hors ligne avec le premier bloc. La reproduction applique le contrôle strict uniquement au correctif. Le test `affectation_echappee` doit être rejeté par Rust avec E0521. Les profils de tests hôtes emploient des fixtures indépendantes. Les constructions passives s’arrêtent aux ELF.

The initial selector rejection is in `types-refus-a4c325e3.log`. Check it offline with the first block. Reproduction applies the strict check to the fix. Rust must reject `affectation_echappee` with E0521. Host profiles use independent fixtures. The passive builds stop at ELF files.

## Réception Q35 · Q35 acceptance

Conserver le même shell et les autorisations du banc. Uniquement les deux essais READ sans NIC de la sélection existante, 256 Mio et deux vCPU. Le lanceur prend le verrou partagé à la création, à chaque usage et au retrait de la copie unique du magasin inactif. Vérifier les originaux et PK, KEK, db, dbx avant et après chaque démarrage, échec compris. Les seules initialisations admises sont `certdb=04000000` et `VendorKeysNv=01`. S’arrêter à tout écart, contrôler le retrait et conserver les preuves.

Use the same shell and authorized bench. Run only the two original READ cases without a NIC, 256 MiB and two vCPUs. The launcher holds the shared lock for creation, each use and removal of the single inactive store copy. Check originals and PK, KEK, db, dbx on both sides of each boot, including failures. Only the two initializations above are allowed. Stop on discrepancies, verify removal and preserve evidence.

```zsh
controle;point_hote;espace
export CARGO_TARGET_DIR="$b/OS-build/cargo" DYLD_FALLBACK_LIBRARY_PATH="$("$RUSTC" --print sysroot)/lib"
[[ ! -e "$Q" && ! -e "$CARGO_TARGET_DIR" && ! -e "$a/noyau.log" ]]
run sh -ec 'cd novaOS
export DYLD_FALLBACK_LIBRARY_PATH="$("$RUSTC" --print sysroot)/lib"
cargo build --release --locked --offline --target x86_64-unknown-none -p novaos --features nvme-registre-lab' > "$a/noyau.log" 2>&1 || { tail -30 "$a/noyau.log";exit 1; }
if grep -E 'SIGABRT|rust-objcopy|^error' "$a/noyau.log";then exit 2;fi
tail -6 "$a/noyau.log"
controle;point_hote
mkdir -m 700 "$Q"
run sh "$V/chargeur.sh" "$LIM" "$Q/limine" > "$a/limine.log" 2>&1 || { tail -10 "$a/limine.log";exit 1; }
point_hote;espace
run "$LAB" -B "$V/titulaire_nvme_q35.py" preparer-attribution > "$a/cd.log" 2>&1 || { tail -30 "$a/cd.log";exit 1; }
cat "$Q/entrees.json";point_hote;controle
"$py" -B - "$Q" <<'PY'
from pathlib import Path
import json, hashlib, sys
q=Path(sys.argv[1])
r=json.loads((q/"entrees.json").read_bytes())
data=(q/"novaos.elf").read_bytes()
assert hashlib.sha256(data).hexdigest()==r["charge"]
for nom,sha in r["acteurs"].items():
 k,=(q.parent/'cargo/x86_64-unknown-none/release/build').glob('novaos-*/out/nvme_'+nom+'.bin')
 val=k.read_bytes()
 assert hashlib.sha256(val).hexdigest()==sha and data.count(val)==1
 print(nom,data.index(val),len(val))
PY

(cd "$ref43"; echo 'bf5fa268d3783d4a7578db1675adc3f39e3b4fb208cfedb98b2d816b68e017a4  MANIFESTE' | shasum -c -; shasum -a 256 -c MANIFESTE >/dev/null)
controle;espace
[[ ! -e "$Q/inactif" && ! -e "$a/q35.log" && -e "$Q/entrees.json" && -e "$a/recu.json" ]]
cmp "$a/recu.json" "$S/components/.novacoreutils.json"
(cd "$S"; shasum -c "$a/verrous-final")
git diff --exit-code 3a66b2c6942a3c2481f0750ab5495010df6219a0 HEAD -- novaOS/tests/nvme_{emprunt,qemu,emprunt_test}.py
git diff --exit-code 12c088d853aa921179c6a94ac486ffbbbec9a198 HEAD -- novaOS/user "$V/alias_nvme.py" "$V/registre_nvme.py" "$V/superviseur_nvme.py"
cmp "$V/titulaire_nvme_q35.py" "$S/$V/titulaire_nvme_q35.py"
"$LAB" -B "$S/$V/confinement_local.py"
"$py" -B - "$ref43/q35" "$Q" <<'PY' | tee "$a/chargeurs"
from pathlib import Path
import json, hashlib, sys
assert not sys.flags.optimize
p,q=map(Path,sys.argv[1:])
ref,cand=(json.loads((x/'entrees.json').read_bytes()) for x in (p,q))
assert ref['revision']=='a48ee8e18b6da4a8e8704543d673fb1dd5d2aaca' and cand['revision']=='a4c325e3abc64890da8dd44079df7d1de76af302'
assert len(ref['acteurs']) == 4 and cand['acteurs'] == ref['acteurs']
def h(b):return hashlib.sha256(b).hexdigest()
raw=(q/'limine/bin/BOOTX64.EFI').read_bytes()
for n in ('lecture','retrait'):
 reference=n
 old=(p/reference/'limine.conf').read_bytes()
 new=(q/n/'cd/limine.conf').read_bytes()
 assert h(old)==ref[reference]['conf'] and h(new)==cand[n]['conf']
 for c,nom in ((old,n),(new,n)):
  assert c.endswith(('\n    cmdline: nvme-'+nom+'\n').encode())
 assert new.split(b'#')[0]==old.split(b'#')[0]
 boot=(q/n/'BOOTX64.EFI').read_bytes()
 d=hashlib.blake2b(new).hexdigest().encode()
 i=boot.index(d)
 assert h(boot)==cand[n]['boot'] and boot.count(d)==1
 assert boot[:i]+b'0'*len(d)+boot[i+len(d):]==raw
 assert h(boot[:i]+hashlib.blake2b(old).hexdigest().encode()+boot[i+len(d):])==ref[reference]['boot']
 print(n,i,len(d),h(raw),ref[reference]['boot'],cand[n]['boot'])
PY

(
controle;espace
[[ ! -e "$Q/inactif" && ! -e "$a/q35.log" ]]
cmp "$a/recu.json" "$S/components/.novacoreutils.json"
(cd "$S"; shasum -c "$a/verrous-final")
point_hote
rc=0
run "$LAB" -B "$V/titulaire_nvme_q35.py" campagne-attribution > "$a/q35.log" 2>&1 || rc=$?
controle;point_hote
tail -27 "$a/q35.log"; test ! -e "$Q/inactif/admission.fd";test -e "$Q/retrait.json";exit $rc
)
controle;point_hote
[[ ! -e "$Q/inactif/admission.fd" && ! -e "$a/q35" ]]
mkdir -m 700 "$a/q35"
cp "$Q"/{entrees,retrait}.json "$a/q35/"
for nom in lecture retrait;do
  mkdir "$a/q35/$nom"
  cp "$Q/$nom/controle.json" "$Q/$nom"/*/{bilan,commande}.json "$a/q35/$nom/"
  cp "$Q/$nom/cd/limine.conf" "$a/q35/$nom/"
done
"$py" -B - "$Q" "$a/q35" <<'PY'
from pathlib import Path
import hashlib,sys,gzip,json,base64,struct
q,r=map(Path,sys.argv[1:])
def h(b):return hashlib.sha256(b).hexdigest()
entry=json.loads((q/'entrees.json').read_bytes())
data=(q/'novaos.elf').read_bytes()
assert h(data)==entry['charge']
with (r/'charge.elf.gz').open('xb') as f:f.write(gzip.compress(data,mtime=0))
assert gzip.decompress((r/'charge.elf.gz').read_bytes())==data
meta={}
for nom,sha in entry["acteurs"].items():
 k,=(q.parent/'cargo/x86_64-unknown-none/release/build').glob('novaos-*/out/nvme_'+nom+'.bin')
 val=k.read_bytes()
 assert h(val)==sha and data.count(val)==1
 meta[nom]=(data.index(val),len(val))
(r/'positions.json').write_text(json.dumps(meta,indent=2)+'\n')
for nom in ('lecture','retrait'):
 d,=(q/nom).glob(nom+'-2-512-*')
 c=json.loads((r/nom/'bilan.json').read_bytes())
 assert h((d/'image.raw').read_bytes())==c['sha256_raw_avant']==c['sha256_raw_apres']
 for k,v in c['preuves_gzip_base64'].items():assert (d/k).read_bytes()==gzip.decompress(base64.b64decode(v,validate=True))
 print(nom,len(c["preuves_gzip_base64"]),c["sha256_serie"])
PY

"$py" -B - "$D/relire.py" "$a/q35" "$ref43" <<'PY'
from pathlib import Path
import runpy,sys
runpy.run_path(sys.argv[1])["invite"](Path(sys.argv[2]),Path(sys.argv[3]))
PY
point_hote;espace
```

## Sortie et rangement · Completion and storage

Le premier bloc relit les preuves originales de cet essai. Les deux suivants reproduisent la sélection sous un autre chemin. Conserver les preuves minimales du nouveau lot séparément et vérifier leurs empreintes avant retrait. Ne réutiliser ni le magasin ni les disques. Pour chaque lot, vérifier les lecteurs, les chaînes et données externes, les liens, les configurations et les ouvertures avant de retirer uniquement ses intermédiaires. Le contrôle `examen-local.py` de la preuve privée est lié aux chemins de la campagne initiale.

The first block replays the original evidence. The next two reproduce this selection under another path. Preserve the minimum new evidence separately and check its hashes before removal. Do not reuse the store or drives. Check consumers, backing chains, external data, links, configurations and open files before removing only the temporary outputs of that campaign. The private evidence includes an `examen-local.py` check tied to the original paths.

## Comparaison des produits · Comparing products

Pour le contrôle de reproductibilité, reconstruire la cible `nvme-registre-lab` à 6f730baa dans les mêmes chemins absolus que le premier produit, après préservation de ses empreintes et de ses deux ELF et retrait contrôlé de ses intermédiaires. Repartir d’une cible Cargo vide. Utiliser `llvm-objcopy --strip-all` comme dans `titulaire_nvme_q35.py`. Comparer les originaux et les ELF dépouillés avec `cmp`. La comparaison décisive figure dans `chemins-constants`. Le calcul exploratoire `ecarts-nvme` avait lu des octets à l’offset de .bss. Seul `sections` traite correctement cette section sans contenu dans le fichier.

For the reproducibility check, rebuild the 6f730baa `nvme-registre-lab` target at the original absolute paths after preserving the hashes and both ELF files and safely retiring intermediate outputs. Start with an empty Cargo target. Run `llvm-objcopy --strip-all` as in `titulaire_nvme_q35.py`. Compare each pair with `cmp`. See `chemins-constants`. The exploratory `ecarts-nvme` read bytes at the .bss offset. Only `sections` handles this section correctly as NOBITS.
