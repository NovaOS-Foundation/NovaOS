# Recette et preuves · Reproduction and evidence

13 décembre 2026 · [FR](README.md) · [EN](README.en.md) · [Lecteur de réception / Acceptance reader](relire.py)

## Révisions locales · Local revisions

| Composant / Component | Commit |
|---|---|
| NovaOS départ / baseline | `2bd158ce2e9e90e67b31302b739cfbbd9d01a63f` |
| NovaKernel départ / baseline | `947f7d3f115a80a62cf22c10df5022996da654b7` |
| NovaKernel contrôles IPC / IPC checks | `b6f4ae937fcfc3169ff0742bcc5a2a4aece1f0cd` → `a11df0945b6e53b015a197f184bc9bc12f8cf3b4` |
| NovaKernel bornes du bail / lease boundaries | `6399e2a2b188814b67cec6d42208f03371e1c1aa` |
| NovaOS lecteur indépendant / independent reader | `e2d94764ae25d22717094788be4f64c9108322c4` |
| NovaKernel intégré / integrated | `c2f783ab49d9b005359a4f67db3a471085a73900` |
| NovaOS mesuré / measured | `e6fbb86f536442b915d842fc7c46e3fa4cede97b` |
| NovaDrivers | `af5747080584ada2f88130b2bdcec0f74b793dea` |
| NovaNet | `bf3f5920e43b8e17a1a4924e844ef6739a362742` |

## Vérifier sans démarrer · Offline replay

Depuis cette remise de NovaOS Foundation sur Darwin, le premier bloc vérifie les empreintes, les deux bilans hôtes et les traces invitées. La référence de comparaison est [2bd158ce](../v025-voisin-invite/README.md). Sa campagne et son lecteur historique restent intacts.

From the Foundation NovaOS delivery on Darwin, the first block checks the recorded hashes, both host reports and guest traces. The separate 2bd158ce campaign supplies the command and actor baseline.

```zsh
set -eu
set -o pipefail
export PYTHONDONTWRITEBYTECODE=1 GIT_ALLOW_PROTOCOL=file CARGO_NET_OFFLINE=true
archives="$(cd ../../.. && pwd -P)/OS-archives"
a="$archives/v025-coexistence-nvme-1312"
d=novaOS/docs/validation/v025-coexistence-nvme
verifier_archive() {
  (cd "$1"
   echo "$2  MANIFESTE" | shasum -a 256 -c -
   shasum -a 256 -c MANIFESTE >/dev/null)
}
verifier_archive "$archives/v025-voisin-invite-1312" 8d468f913d41f3fca6d31f28144ca8e403f9188dd567b6b550f4b7006afd352e
verifier_archive "$a" ff40ea359d855e5a0780797b91d2b0c878405568e90b24a739638673e2addad1
for f in verrous-final raccords.sha256 lecteur.sha256;do shasum -a 256 -c "$a/$f";done
(cd ../NovaKernel;shasum -a 256 -c "$a/noyau.sha256")
for isa in arm64 x86_64;do
  /usr/bin/arch "-$isa" /usr/bin/python3 -B "$d/relire.py" "$a" | cmp - "$a/bilan-$isa"
done
git -C ../NovaKernel merge-base --is-ancestor 947f7d3f115a80a62cf22c10df5022996da654b7 c2f783ab49d9b005359a4f67db3a471085a73900
git merge-base --is-ancestor 2bd158ce2e9e90e67b31302b739cfbbd9d01a63f e6fbb86f536442b915d842fc7c46e3fa4cede97b
```

## Construction et essais hôtes · Build and host tests

Pour reproduire, employer un nouveau shell Zsh avec les outils privés déjà qualifiés. Exécuter le troisième bloc à la suite du deuxième dans le même shell. Les deux exécutables Darwin passent par `arch`. Les contrôles Cargo ciblent x86_64-unknown-none. Relire les 40 et 30 verdicts des dossiers existants sans collecte. Les commandes de construction et les essais n’écrivent que dans le répertoire du nouveau lot sous OS-build.

For reproduction, use a fresh Zsh with the existing qualified local tools. Run the third block after the second in the same shell. The Darwin executables run through `arch`. Cargo type checks target x86_64-unknown-none. Reuse the archived sets of 40 and 30 decisions. Build and test output goes into the new campaign directory under OS-build.

```zsh
set -eu
set -o pipefail
umask 077
t="$(cd ../../.. && pwd -P)"
export LOT="coexistence-nvme-reproduction-$$"
export ARCHIVE="$t/OS-build/NovaOS/$LOT/preuves"
export LAB="$t/OS-worktrees/tmp/ovmf-net-outils-20261125/venv12/bin/python"
export LIM="$t/OS-archives/historique-worktrees-20261207/preuves-lancement-generique-elf/selection-privee-v_5rasw6/limine-10.8.5.tar.xz"
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
espace
[[ ! -e "$b" && ! -L "$b" ]]
mkdir -m 700 "$b" "$a" "$b/tmp" "$b/OS-build"
assemble e6fbb86f536442b915d842fc7c46e3fa4cede97b "$S"
(cd "$S";"$py" -B components/novacoreutils.py check;shasum -a 256 components/*.lock.json >"$a/verrous-final")
cmp "$a/verrous-final" "$t/OS-archives/v025-coexistence-nvme-1312/verrous-final"
cp "$S/components/.novacoreutils.json" "$a/recu.json"
D=novaOS/docs/validation/v025-coexistence-nvme
prev="$t/OS-archives/v025-voisin-invite-1312"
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
serie_hote invite "$py" -B "$V/remise_fermee.py" "$b/OS-build/invite" --vues-invite
serie_hote vues "$py" -B "$V/remise_fermee.py" "$b/OS-build/vues" --vues-voisines
serie_hote alias "$py" -B "$V/remise_fermee.py" "$b/OS-build/alias" --alias-nvme
serie_hote registre "$py" -B "$V/remise_fermee.py" "$b/OS-build/registre" --registre-nvme
serie_hote emprunt "$py" -B "$V/remise_fermee.py" "$b/OS-build/emprunt" --emprunt-nvme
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
rep=$t/OS-archives/v025-agents-1213
(cd "$rep"
 echo 'dc9b5f72c07c3b5564f20addc9778b8ad388296327e03ae12258b885510392d7  MANIFESTE' |shasum -a 256 -c -
 grep '  elf-2/acteur.elf$' MANIFESTE | shasum -a 256 -c -
 shasum -a 256 MANIFESTE elf-2/acteur.elf)
export NOVA_THREAD_PROBE_ELF="$rep/elf-2/acteur.elf"
sysroot="$("$RUSTC" --print sysroot)"
[[ "$sysroot" = "${RUSTC:h:h}" && -f "$sysroot/lib/libLLVM.dylib" ]]
export CARGO_TARGET_DIR="$b/OS-build/cargo-verif" DYLD_FALLBACK_LIBRARY_PATH="$sysroot/lib"
[[ ! -e "$CARGO_TARGET_DIR" ]]
"$sysroot/lib/rustlib/aarch64-apple-darwin/bin/rust-objcopy" --version >"$a/outil-llvm"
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
for profil in nvme-titulaire-lab nvme-vues-lab nvme-registre-lab nvme-lab vtd-lab net-q35-lab;do
  serie_hote "types-$profil" cargo check --release --locked --offline --target x86_64-unknown-none --manifest-path novaOS/Cargo.toml -p novaos --features "$profil"
done
point_hote;espace
```

## Réception Q35 · Q35 acceptance

Réserver le banc selon les consignes du projet. Une seule copie inactive du magasin OVMF, verrou commun à la création, à chaque utilisation et au retrait. Pour chaque démarrage, même interrompu, contrôler les originaux et PK, KEK, db, dbx aux deux bornes. Garder les seules exceptions d’initialisation autorisées. Le profil de lecture utilise deux vCPU, 256 Mio et des secteurs de 512 octets. Aucun réseau. Ne sélectionner aucun mode d’écriture.

Reserve the bench under the project rules. One temporary copy of the inactive OVMF store, shared lock for creation, each use and removal. Check the original files and PK, KEK, db and dbx before and after each boot, including an interrupted attempt. Allow only the approved initialization exceptions. The read profile uses two vCPUs, 256 MiB and 512-byte sectors. No networking. Do not select write modes.

```zsh
controle;point_hote;espace
export CARGO_TARGET_DIR="$b/OS-build/cargo" DYLD_FALLBACK_LIBRARY_PATH="$("$RUSTC" --print sysroot)/lib"
[[ ! -e "$Q" && ! -e "$CARGO_TARGET_DIR" && ! -e "$a/noyau.log" ]]
run sh -ec 'cd novaOS
export DYLD_FALLBACK_LIBRARY_PATH="$("$RUSTC" --print sysroot)/lib"
cargo build --release --locked --offline --target x86_64-unknown-none -p novaos --features nvme-titulaire-lab' > "$a/noyau.log" 2>&1 || { tail -30 "$a/noyau.log";exit 1; }
if grep -E 'SIGABRT|rust-objcopy|^error' "$a/noyau.log";then exit 2;fi
tail -6 "$a/noyau.log"
controle;point_hote
mkdir -m 700 "$Q"
run sh "$V/chargeur.sh" "$LIM" "$Q/limine" > "$a/limine.log" 2>&1 || { tail -10 "$a/limine.log";exit 1; }
point_hote;espace
run "$LAB" -B "$V/titulaire_nvme_q35.py" preparer-coexistence > "$a/cd.log" 2>&1 || { tail -30 "$a/cd.log";exit 1; }
cat "$Q/entrees.json";point_hote;controle
controle;espace
[[ ! -e "$Q/inactif" && ! -e "$a/q35.log" && -e "$Q/entrees.json" && -e "$a/recu.json" ]]
cmp "$a/recu.json" "$S/components/.novacoreutils.json"
(cd "$S"; shasum -c "$a/verrous-final")
git diff --exit-code 3a66b2c6942a3c2481f0750ab5495010df6219a0 HEAD -- novaOS/tests/nvme_{emprunt,qemu,emprunt_test}.py
cmp "$V/titulaire_nvme_q35.py" "$S/$V/titulaire_nvme_q35.py"
"$LAB" -B "$S/$V/confinement_local.py"
"$py" -B - "$prev/q35" "$Q" <<'PY' | tee "$a/chargeurs"
from pathlib import Path
import json, hashlib, sys
assert not sys.flags.optimize
p,q=map(Path,sys.argv[1:])
ref,cand=(json.loads((x/'entrees.json').read_bytes()) for x in (p,q))
assert ref['revision']=='23a7ed91c2237de5e5f5c237d734ec9d7e0ccb2a' and cand['revision']=='e6fbb86f536442b915d842fc7c46e3fa4cede97b'
assert len(ref['acteurs'])==4 and set(cand['acteurs']) == set(ref['acteurs'])|{'titulaire'} and all(cand['acteurs'][k]==v for k,v in ref['acteurs'].items())
def h(b):return hashlib.sha256(b).hexdigest()
raw=(q/'limine/bin/BOOTX64.EFI').read_bytes()
for n in ('lecture','retrait','client','pertes'):
 reference='lecture' if n=='pertes' else n
 old=(p/reference/'limine.conf').read_bytes()
 new=(q/n/'cd/limine.conf').read_bytes()
 assert h(old)==ref[reference]['conf'] and h(new)==cand[n]['conf']
 for c,nom in ((old,reference),(new,'lecture-pertes' if n=='pertes' else n)):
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
point_hote
rc=0
run "$LAB" -B "$V/titulaire_nvme_q35.py" campagne-coexistence > "$a/q35.log" 2>&1 || rc=$?
controle;point_hote
tail -27 "$a/q35.log"; test ! -e "$Q/inactif/admission.fd";test -e "$Q/retrait.json";(( rc == 0 )) || exit "$rc"
controle;point_hote
[[ ! -e "$Q/inactif/admission.fd" && ! -e "$a/q35" ]]
mkdir -m 700 "$a/q35"
cp "$Q"/{entrees,retrait}.json "$a/q35/"
for nom in lecture retrait client absent pertes;do
  mkdir "$a/q35/$nom"
  cp "$Q/$nom/controle.json" "$Q/$nom"/*/{bilan,commande}.json "$a/q35/$nom/"
  if [[ "$nom" != absent ]]; then cp "$Q/$nom/cd/limine.conf" "$a/q35/$nom/";fi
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
for nom in ('lecture','retrait','client','absent','pertes'):
 d,=(q/nom).glob(('lecture' if nom=='pertes' else nom)+'-2-512-*')
 c=json.loads((r/nom/'bilan.json').read_bytes())
 assert h((d/'image.raw').read_bytes())==c['sha256_raw_avant']==c['sha256_raw_apres']
 for k,v in c['preuves_gzip_base64'].items():assert (d/k).read_bytes()==gzip.decompress(base64.b64decode(v,validate=True))
 print(nom,len(c["preuves_gzip_base64"]),c["sha256_serie"])
PY
for isa in arm64 x86_64;do
  run /usr/bin/arch "-$isa" /usr/bin/python3 -B novaOS/tests/nvme_emprunt.py "$a"/q35/{lecture,retrait,client,absent}/bilan.json > "$a/q35/$isa"
  run /usr/bin/arch "-$isa" /usr/bin/python3 -B "$V/superviseur_nvme.py" "$a/q35" > "$a/superviseur-$isa"
  run /usr/bin/arch "-$isa" /usr/bin/python3 -B "$V/registre_nvme.py" "$a/q35" > "$a/registre-$isa"
  run /usr/bin/arch "-$isa" /usr/bin/python3 -B "$V/alias_nvme.py" "$a/q35" > "$a/alias-$isa"
  run /usr/bin/arch "-$isa" /usr/bin/python3 -B "$V/vues_nvme_q35.py" "$a/q35" > "$a/vues-$isa"
  run /usr/bin/arch "-$isa" /usr/bin/python3 -B "$V/coexistence_nvme.py" "$a/q35" "$prev" > "$a/coexistence-$isa"
  serie_hote mutations-q35-$isa /usr/bin/arch "-$isa" /usr/bin/python3 -B novaOS/tests/nvme_emprunt_test.py -v
done
cmp "$a/coexistence-arm64" "$a/coexistence-x86_64";tail -10 "$a/coexistence-arm64"
cmp "$a/vues-arm64" "$a/vues-x86_64";tail -9 "$a/vues-arm64"
cmp "$a/alias-arm64" "$a/alias-x86_64";tail -9 "$a/alias-arm64"
cmp "$a/registre-arm64" "$a/registre-x86_64";tail -6 "$a/registre-arm64"
cmp "$a/superviseur-arm64" "$a/superviseur-x86_64";cat "$a/superviseur-arm64"
cmp "$a/q35/arm64" "$a/q35/x86_64"
controle;point_hote;du -sk "$a/q35" "$a";espace
for isa in arm64 x86_64;do
  /usr/bin/arch "-$isa" /usr/bin/python3 -B - "$D/relire.py" "$a/q35" "$prev" <<'PY'
from pathlib import Path
import runpy, sys
runpy.run_path(sys.argv[1])["invite"](Path(sys.argv[2]), Path(sys.argv[3]))
PY
done
```

**FR** — La relecture intégrale du premier bloc porte sur la réception conservée et son produit exact. Pour une nouvelle campagne, garder les reçus, les journaux de sélection et les empreintes des quatre CD. Comparer les pièces compressées dans les bilans aux fichiers d'origine et identifier les cinq acteurs dans l’ELF chargé. Vérifier les contrôles par démarrage et le retrait. Avant de retirer les supports jetables et les compilations propres au lot, vérifier les lecteurs UTM, liens entrants, dépendances QCOW dans les deux sens et fichiers externes, processus, consommateurs et empreintes des preuves durables.

**EN** — Full replay in the first block applies to the recorded run and its exact product. For a fresh campaign, keep the receipts, selection logs and four CD hashes. Match compressed evidence to original files and identify all five actors inside the loaded ELF. Verify per-boot controls and release. Before removing the disposable media and build output, check UTM drives, incoming links, QCOW dependencies in both directions, external files, processes, consumers and lasting evidence hashes.

## Preuves vérifiées · Verified evidence

| Pièce / Artifact | SHA-256 |
|---|---|
| `OS-archives/v025-coexistence-nvme-1312/MANIFESTE` · 100 | `ff40ea359d855e5a0780797b91d2b0c878405568e90b24a739638673e2addad1` |
| `recu.json` | `d25452e2e0c4eaaa18762b85ca9b426ac7c0017ac4372d877ad1138ece54048c` |
| Noyau lié / Linked kernel | `cfe3eb652373a93d863cf51b1937b8c2b0155cfcd351659d4a5ae3457c275ef6` |
| ELF chargé / Loaded ELF | `15b3847c0d3ed6805b5a9f5afbd4c3b0fcbe5390daea208c9208aa6773ab7278` |
| Acteur / Actor `nvme_titulaire.bin` · 411 octets / bytes | `0f548e2a9b64d97c1a981027835ef59d6b31c503de835f60672bfe24b188dcfa` |
| `bilan-arm64` et / and `bilan-x86_64` | `8aa5f3dcd012ed5afa0048b152ea9f0172d67c22b41bc563df6dcde73ad6ce00` |
| `relire.py` · 6c5c9a4d9f3cc3cef6fec17b7aba3708b60acad2 | `8b0de4c0aa2cc0eb28d8c0a2dd7c2f9333e528867bd701b4c6eaaa68812a0136` |

La seconde projection de typage et l’assemblage candidat concordent sur neuf fichiers, dont cinq chez NovaKernel. Le lecteur de réception et les documents sont postérieurs au produit mesuré. Les quatre acteurs du stockage sont identiques à leur édition antérieure. Le contrôle des cinq images utilise leurs positions et empreintes dans l’ELF effectivement chargé.

The second type-check projection and the candidate assembly match on nine files, five of them in NovaKernel. The acceptance reader and documentation follow the measured build. The four storage actor images match their previous versions. The five embedded binaries are checked by position and digest in the actual loaded ELF.

| Suite Darwin par ISA / Darwin suite per ISA | Réussis / Passed | Ignorés / Ignored | Refus de compilation attendus / Expected compile failures |
|---|---:|---:|---:|
| Plan invité / Guest plan on host | 82 | 2 | 16 |
| Vues voisines / Neighbour views | 78 | 2 | 16 |
| Alias CPU / CPU mappings | 70 | 2 | 16 |
| Registre / Registry | 53 | 2 | 15 |
| Emprunt / Borrow | 44 | 2 | 14 |
| Inventaire PCI dans trois profils / PCI in three profiles | 3 × 18 | 0 | — |
| Froid / Cold | 20 | 1 | 7 |
| Continuité / Continuity | 1 | 0 | 2 |
| Réservation / Reservation | 62 | 0 | — |
| Coopération / Cooperation | 70 | 2 | — |
| 5U ciblé / Selected 5U | 25 | 0 | — |

559 exécutions réussies par ISA, avec recouvrement. Les treize cas ignorés par ISA exigent des entrées privées des campagnes Dynabook, R05, décodeurs ou DMAR. Les 86 refus de compilation attendus par ISA contrôlent les emprunts et les types. Les 34 parcours de vues sur hôte, dont 33 refus, sont des témoins antérieurs rejoués. Les contrôles sur le vrai Child ont eu lieu dans l’invité.

559 passing executions per ISA with overlapping cases. The thirteen skipped cases per ISA require private Dynabook, R05, decoder or DMAR data. The 86 expected compiler errors per ISA check borrowing and types. The 34 host paths including 33 refusals repeat the existing view tests. The guest exercised the real Child.

Typage / Type checks, cible / target `x86_64-unknown-none` — `nvme-titulaire-lab`, `nvme-vues-lab`, `nvme-registre-lab`, `nvme-lab`, `vtd-lab`, `net-q35-lab`, `ethernet-oem-froid-ram`. Les profils titulaire, vues, registre et froid ont rejeté respectivement 15, 14, 10 et 13 constructions incompatibles. Les 48 sélecteurs, les 40 + 30 refus sur dossiers et le veto GM107 sont conservés. The four profiles rejected 15, 14, 10 and 13 incompatible builds. The 48 selectors, 40 + 30 recorded software refusals and GM107 veto are unchanged.

Les 36 pièces compressées dans les cinq bilans concordent avec leurs sources. Les sorties de relecture ont les mêmes octets sur les deux ISA. Par ISA, 9 tests du lecteur d’emprunt et 40, 24, 33, 43 et 54 mutations rejetées pour le superviseur, le registre, les alias, le plan et la coexistence. Le lecteur de réception vérifie aussi 11 substitutions sur les quatre témoins et 7 sur la variante avec empreintes recalculées. Les mutations n’ont modifié aucun produit invité.

All 36 compressed records in the five reports match the originals. Reader output matches byte for byte on both ISAs. Each ISA ran nine borrow-reader tests and rejected 40, 24, 33, 43 and 54 mutations for the supervisor, registry, mappings, plan and coexistence checks. The acceptance reader also verifies 11 substitutions on the four witnesses and seven on the variant with recomputed hashes. All mutations used offline copies.

La pièce `mutation-initiale` montre pourquoi le lecteur de 3a66b2c6 s’arrête sur la nouvelle série. Son second PID de référence, 6, est devenu celui du titulaire à froid. Le lecteur courant sélectionne les deux pilotes de chaque passe validée et exerce les couples 3/6 et 3/7. Le lecteur d’origine est inchangé.

The record `mutation-initiale` shows why the 3a66b2c6 mutation failed to find its target. The original second PID, 6, now belongs to the cold holder. The new reader uses validated driver IDs from each run and checks both 3/6 and 3/7 pairs. The historical reader is unchanged.

## Clôture · Close-out

Les quatre modes et la variante gardent la géométrie de référence, 256 Mio, deux vCPU et des secteurs de 512 octets. La recette Q35 fixe cette taille. Les points 384 Mio et 4 à 128 Gio, ArmVirt, les autres menus et le démarrage physique n’ont pas été exercés. Les changements portent sur la table IPC et le processus de contrôle x86_64 du profil privé. Les cinq avertissements Cargo du noyau restent ceux de la référence. Le lecteur de variables a signalé la dépréciation de `pkg_resources`.

The four modes and the variant use the reference setup of 256 MiB, two vCPUs and 512-byte sectors. The Q35 recipe fixes this memory size. The 384 MiB and 4–128 GiB points, ArmVirt, other boot modes and physical startup were omitted. The changes concern the IPC table and x86_64 control process in the private profile. The five kernel build warnings match the baseline. The variable reader emitted a `pkg_resources` deprecation warning.

| Dépôt / Repository | Branches locales / Local branches | Références distantes en cache / Cached remote refs | Worktrees |
|---|---:|---:|---:|
| NovaOS | 65 | 1 | 17 |
| NovaKernel | 48 | 1 | 6 |
| NovaDrivers | 9 | 1 | 7 |
| NovaNet | 5 | 0 | 4 |

Un chantier de développement pour ce mandat. Les trois worktrees parallèles préexistants ont été réutilisés et laissés propres. Les lignées non publiées, les travaux suspendus et les références historiques expliquent le dépassement des objectifs. Prochaine revue lors d’une intégration autorisée. Les compteurs distants correspondent au cache local. Aucun contact avec GitHub, aucun push ni fusion.

This mandate covered one development workstream. Three existing parallel worktrees were reused and left clean. Unpublished branches, suspended work and retained history account for the excess over management targets. Review at the next authorized integration. Remote counts reflect local cached references. No GitHub contact, push or merge.

Le contrôle des dépendances a identifié quatre ISO, quatre partitions EFI et cinq disques fictifs. Il a examiné 34 espaces de travail hors chantiers exclus, les configurations et les lecteurs UTM, les en-têtes QCOW, les liens et les fichiers ouverts. Les deux assemblages contenaient 9 394 et 9 396 fichiers. Les temporaires du seul lot ont été retirés. Pic observé de 4 360 460 Kio sur ces chemins. Espace libre initial de 263,67 Gio, minimum mesuré de 262,45 Gio et 390,27 Gio au scellement. Le retrait a coïncidé avec une hausse de 19 440 Kio selon `df -k`. La variation globale du volume reste sans attribution. Ajout privé net de 4 552 Kio, 100 fichiers au manifeste, aucune image disque ni copie OVMF conservée. Magasin retiré, originaux inchangés, verrou libre et aucun QEMU actif.

Dependency checks identified four ISOs, four EFI system partitions and five synthetic drives. They covered 34 worktrees outside excluded work, configuration files, UTM drives, QCOW headers, links and open files. The two assemblies held 9,394 and 9,396 files. Only this campaign's temporary output was removed. Peak observed usage on these paths was 4,360,460 KiB. Free space was initially 263.67 GiB, reached an observed minimum of 262.45 GiB and stood at 390.27 GiB at sealing. During cleanup `df -k` reported a 19,440 KiB increase. The overall volume change remains unattributed. Net private evidence added 4,552 KiB with 100 manifest entries. No disk image or OVMF copy was retained. The original files remained unchanged. The lock was free and no QEMU was running.
