# Recette et preuves · Reproduction and evidence

13 décembre 2026 · [FR](README.md) · [EN](README.en.md) · [Relecture / Replay](relire.py)

## Révisions locales · Local revisions

| Composant / Component | Commit |
|---|---|
| NovaOS départ / baseline | `934be85f4eaa738bd3150cd89536c34b0306562d` |
| NovaKernel départ / baseline | `31027e10b2a8374c79c7d0a7df2094c87c37b807` |
| NovaKernel gestionnaire PCI / PCI manager | `6d5c1ba50e2e883f7935e55fb01594d952891d9f` |
| NovaKernel superviseur / supervisor | `fc76e5d003fe91e1ffc039a5a5a3e9a21d887861` |
| NovaKernel correction / fix | `3adffbc63b95cb8add55b0ec5e3e4d65e5f7498f` |
| NovaOS lecteur / reader | `c1acb40fb73471c1382dcfe8857910bfcfb74968` |
| NovaKernel intégré / integrated | `e603fad22d7bec854332311ec36810d490051a0b` |
| NovaOS mesuré / measured | `dde856c720adddd1d6bc9f1f9b6bdc711902ea36` |
| NovaDrivers | `af5747080584ada2f88130b2bdcec0f74b793dea` |
| NovaNet | `bf3f5920e43b8e17a1a4924e844ef6739a362742` |

Lecteur de réception / Acceptance reader · `9e5be68829904bf9b151df1263ccb70b3e6853ce`

## Vérifier sans démarrer · Offline replay

Depuis cette remise, vérifier les deux références historiques lues et le nouveau lot privé. La comparaison des séquences porte sur les deux scénarios de [4994050f](../v025-alias-nvme/README.md) qui ont été rejoués. Les suites hôtes sont confrontées à [934be85f](../v025-domaine-vide-nvme/README.md).

From this delivery, verify the two references and the new private run. Compare only the two replayed cases from 4994050f. Compare host tests against 934be85f.

```zsh
set -eu
set -o pipefail
export PYTHONDONTWRITEBYTECODE=1 GIT_ALLOW_PROTOCOL=file CARGO_NET_OFFLINE=true
archives="$(cd ../../.. && pwd -P)/OS-archives"
a="$archives/v025-attribution-stockage-1312"
d=novaOS/docs/validation/v025-attribution-stockage
verifier_archive() {
  (cd "$1"
   echo "$2  MANIFESTE" | shasum -a 256 -c -
   shasum -a 256 -c MANIFESTE >/dev/null)
}
verifier_archive "$archives/v025-alias-nvme-1312" e7a87260614af0e816a76b71c844d79f788ed5da19c142860e4dc575003001c7
verifier_archive "$archives/v025-domaine-vide-nvme-1312" df7445bf760e02ad776aaf453a85f26b8f70097fe1912c6336e89385048c7a43
verifier_archive "$a" bf5fa268d3783d4a7578db1675adc3f39e3b4fb208cfedb98b2d816b68e017a4
for f in verrous-final raccords.sha256 lecteur.sha256;do shasum -a 256 -c "$a/$f";done
(cd ../NovaKernel;shasum -a 256 -c "$a/noyau.sha256")
for isa in arm64 x86_64;do
  /usr/bin/arch "-$isa" /usr/bin/python3 -B "$d/relire.py" "$a" | cmp - "$a/bilan-$isa"
done
git -C ../NovaKernel merge-base --is-ancestor 31027e10b2a8374c79c7d0a7df2094c87c37b807 e603fad22d7bec854332311ec36810d490051a0b
git merge-base --is-ancestor 934be85f4eaa738bd3150cd89536c34b0306562d dde856c720adddd1d6bc9f1f9b6bdc711902ea36
```

## Construction et essais hôtes · Build and host tests

Pour reproduire, employer un nouveau shell Zsh avec les outils privés déjà qualifiés. Exécuter le troisième bloc à la suite du deuxième dans le même shell. Les exécutables Darwin passent par `arch`. Les contrôles Cargo ciblent x86_64-unknown-none. Relire les 40 et 30 verdicts des dossiers existants sans collecte. Les commandes de construction et les essais n’écrivent que dans le répertoire du nouveau lot sous OS-build.

For reproduction, use a fresh Zsh with the existing qualified local tools. Run the third block after the second in the same shell. The Darwin executables run through `arch`. Cargo type checks target x86_64-unknown-none. Reuse the archived sets of 40 and 30 decisions. Build and test output goes into the new campaign directory under OS-build.

```zsh
set -eu
set -o pipefail
umask 077
t="$(cd ../../.. && pwd -P)"
export LOT="attribution-stockage-reproduction-$$"
export ARCHIVE="$t/OS-build/NovaOS/$LOT/preuves"
export LAB="$t/OS-worktrees/tmp/ovmf-net-outils-20261125/venv12/bin/python"
export LIM="$t/OS-archives/historique-worktrees-20261207/preuves-lancement-generique-elf/selection-privee-v_5rasw6/limine-10.8.5.tar.xz"
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
espace
[[ ! -e "$b" && ! -L "$b" ]]
mkdir -m 700 "$b" "$a" "$b/tmp" "$b/OS-build"
assemble dde856c720adddd1d6bc9f1f9b6bdc711902ea36 "$S"
(cd "$S";"$py" -B components/novacoreutils.py check;shasum -a 256 components/*.lock.json >"$a/verrous-final")
cmp "$a/verrous-final" "$t/OS-archives/v025-attribution-stockage-1312/verrous-final"
cp "$S/components/.novacoreutils.json" "$a/recu.json"
D=novaOS/docs/validation/v025-attribution-stockage
ref42="$t/OS-archives/v025-alias-nvme-1312"
KR=../NovaKernel
garde="$t/OS-archives/v025-attribution-stockage-1312"
# Deux références en lecture seule pour le lecteur hors ligne.
# Only the earlier evidence files read by the offline checker.
refh=v025-domaine-vide-nvme-1312
refq=v025-alias-nvme-1312
mkdir -p "$b/$refh" "$b/$refq/q35"/{lecture,retrait}
cp "$t/OS-archives/$refh"/{MANIFESTE,emprunt.log,registre.log,alias.log,invite.log,continuite.log,froid.log,cooperation.log,reservation.log,5u-*.log,pci-*.log,exclusions*.log,trajets.log} "$b/$refh/"
for f in MANIFESTE q35/entrees.json q35/{lecture,retrait}/bilan.json;do cp "$ref42/$f" "$b/$refq/$f";done
for f in base-recu.json verrous;do cp "$garde/$f" "$a/";done
cmp "$a/recu.json" "$garde/recu.json"
shasum -c "$garde/raccords.sha256"
(cd "$KR";shasum -c "$garde/noyau.sha256")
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
rep=$t/OS-archives/v025-agents-1213
(cd "$rep"
 echo 'dc9b5f72c07c3b5564f20addc9778b8ad388296327e03ae12258b885510392d7  MANIFESTE' |shasum -a 256 -c -
 grep '  elf-2/acteur.elf$' MANIFESTE | shasum -a 256 -c -
 shasum -a 256 MANIFESTE elf-2/acteur.elf)
export NOVA_THREAD_PROBE_ELF="$rep/elf-2/acteur.elf"
sysroot="$("$RUSTC" --print sysroot)"
[[ "$sysroot" = "${RUSTC:h:h}" && -f "$sysroot/lib/libLLVM.dylib" ]]
export CARGO_TARGET_DIR="$b/OS-build/cargo-verif" DYLD_FALLBACK_LIBRARY_PATH="$sysroot/lib"
[[ ! -e "$b/OS-build/passif" ]]
"$sysroot/lib/rustlib/aarch64-apple-darwin/bin/rust-objcopy" --version >"$a/outil-llvm"
export RUSTFLAGS="-Dunexpected_cfgs"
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
dep="$b/OS-build/passif/cargo/x86_64-unknown-none/release/novaos.d"
cp "$dep" "$a/live.d"
grep -q admission_a8.rs "$a/live.d"
point_hote;espace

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

)
point_hote;espace
"$py" -B "$D/parcours.py" "$S" --dep-live "$a/live.d" --points "$a" |tee "$a/parcours.log"
(cd "$b/OS-build/passif";shasum -a 256 photo-decodeurs* live-admission-a8* paquets/{alx,e1000e}.elf cargo/x86_64-unknown-none/release/inventaire) >"$a/passif.sha256"
du -sk "$b" "$a";point_hote

```

Le contrôle Cargo isolé du Live omettait les variables des paquets et du gestionnaire. La commande ci-dessus passe par `qualifier_froid.passive` qui construit les trois acteurs avant les ELF passifs. Aucun support PC n’est produit. Les vérifications de types sont distinctes des constructions et des exécutions. L’assemblage de départ est représenté par son reçu vérifié dans cette reproduction. La qualification initiale a construit les deux assemblages.

The standalone Live Cargo check lacked the package and manager variables. The command above calls `qualifier_froid.passive`, building all three actors before both passive ELFs. It creates no PC media. Type checking is separate from build and execution. This replay reuses the verified baseline receipt. The original qualification built both assemblies.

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

(cd "$ref42"; echo 'e7a87260614af0e816a76b71c844d79f788ed5da19c142860e4dc575003001c7  MANIFESTE' | shasum -c -; shasum -a 256 -c MANIFESTE >/dev/null)
controle;espace
[[ ! -e "$Q/inactif" && ! -e "$a/q35.log" && -e "$Q/entrees.json" && -e "$a/recu.json" ]]
cmp "$a/recu.json" "$S/components/.novacoreutils.json"
(cd "$S"; shasum -c "$a/verrous-final")
git diff --exit-code 6b938cf6a6ec2e390bcf92b182fd14b79304c66f HEAD -- novaOS/tests/nvme_{emprunt,qemu,emprunt_test}.py
git diff --exit-code 934be85f4eaa738bd3150cd89536c34b0306562d HEAD -- novaOS/user "$V/alias_nvme.py" "$V/registre_nvme.py" "$V/superviseur_nvme.py"
cmp "$V/titulaire_nvme_q35.py" "$S/$V/titulaire_nvme_q35.py"
"$LAB" -B "$S/$V/confinement_local.py"
"$py" -B - "$ref42/q35" "$Q" <<'PY' | tee "$a/chargeurs"
from pathlib import Path
import json, hashlib, sys
assert not sys.flags.optimize
p,q=map(Path,sys.argv[1:])
ref,cand=(json.loads((x/'entrees.json').read_bytes()) for x in (p,q))
assert ref['revision']=='5b8d29125c1bd51ced90098466c41e4d9ec31c86' and cand['revision']=='dde856c720adddd1d6bc9f1f9b6bdc711902ea36'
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

point_hote;espace
for isa in arm64 x86_64;do
 /usr/bin/arch "-$isa" /usr/bin/python3 -B "$D/relire.py" "$a" > "$a/bilan-$isa"
done
cmp "$a/bilan-arm64" "$a/bilan-x86_64";cat "$a/bilan-arm64"
shasum -a 256 "$D"/{parcours.py,parcours.md,parcours.en.md,relire.py} >"$a/lecteur.sha256"
point_hote;du -sk "$a" "$b"

```

## Sortie et rangement · Completion and storage

Le premier bloc relit les preuves originales de cet essai. Les deux suivants reproduisent la sélection sous un autre chemin. Conserver les preuves minimales du nouveau lot séparément et vérifier leurs empreintes avant retrait. Ne réutiliser ni le magasin ni les disques. Pour chaque lot, vérifier les lecteurs, les chaînes et données externes, les liens, les configurations et les ouvertures avant de retirer uniquement ses intermédiaires. Le contrôle `examen-local.py` de la preuve privée est lié aux chemins de la campagne initiale.

The first block replays the original evidence. The next two reproduce this selection under another path. Preserve the minimum new evidence separately and check its hashes before removal. Do not reuse the store or drives. Check consumers, backing chains, external data, links, configurations and open files before removing only the temporary outputs of that campaign. The private evidence includes an `examen-local.py` check tied to the original paths.

- ELF Q35 chargé / Loaded Q35 ELF · `2dc1e91a3e491f889d893e7a5ccd35ed100e875b20ac44c677ed37965f972773`
- Noyau Live passif, construit seul / Standalone passive Live kernel · `2ced7c1335607c014ae913e26ab91dac4fa23938830f46db62b50b1cad86ca23`
- Reçu de l’assemblage / Assembly receipt · `3a6a6da2cd8f306ce25d5a56390b38c7c77942a091ee538433de98b78592695d`
- Relecture identique sur les deux ISA / Same replay on both ISAs · `305364c7c2ba31c8af5a4282fe2094e557fda60b03aec834b97569bb01401873`
- Manifeste privé / Private manifest · `v025-attribution-stockage-1312/MANIFESTE` · 75 · `bf5fa268d3783d4a7578db1675adc3f39e3b4fb208cfedb98b2d816b68e017a4`

Le lot a occupé au maximum observé 3 597 768 Kio de temporaires. Après contrôle des 9 405 fichiers de chaque assemblage, des six supports ou partitions temporaires, des références entrantes de 34 espaces hors travaux exclus et des ouvertures, les temporaires ont été retirés. Selon `df -k`, 392,04 Gio libres en entrée, minimum observé 389,01 Gio, 391,87 Gio au scellement. Le retrait a coïncidé avec une hausse de 2 757 188 Kio. Les variations globales du volume ne sont pas attribuées au projet. Ajout privé de 4 416 Kio, total des archives 88,98 Gio.

Peak temporary usage observed was 3,597,768 KiB. Both assemblies had 9,405 files each. Checks covered six temporary media or partitions, incoming references from 34 workspaces outside excluded tasks and open files before cleanup. Free space went from 392.04 GiB to 391.87 GiB at sealing, with a recorded low of 389.01 GiB. Free space rose by 2,757,188 KiB during cleanup. Other volume changes remain unattributed. The addition was 4,416 KiB, bringing archives to 88.98 GiB.

Branches locales et espaces / Local branches and worktrees · NovaOS 67/17, NovaKernel 52/6, NovaDrivers 9/7, NovaNet 5/4. Références distantes en cache / Cached remote branches · 1/1/1/0. Un mandat, trois espaces parallèles réutilisés, aucune création. Les lignées non publiées, chantiers suspendus et antécédents conservés expliquent le dépassement. Revue à la prochaine intégration autorisée. One assignment reused three parallel checkouts. Unpublished branches, suspended work and retained history account for the excess. Review at the next authorized integration. Aucun accès GitHub / No GitHub access.
