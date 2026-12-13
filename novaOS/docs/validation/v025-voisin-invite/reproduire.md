# Recette et preuves · Reproduction and evidence

13 décembre 2026 · [FR](README.md) · [EN](README.en.md) · [Lecteur de réception / Acceptance reader](relire.py)

## Révisions locales · Local revisions

| Composant / Component | Commit |
|---|---|
| NovaOS départ / baseline | `d3be8c7c95e0ffe2544cd4b26a914a3d02a8e670` |
| NovaKernel départ / baseline | `81ffb2e6434619c1eddfd73a777432503f3676af` |
| NovaKernel plages PCI / PCI ranges | `1d95873b9ca8b6efb5fc03f18132dd1988556cbe` |
| NovaKernel domaine et bail / domain and lease | `eb66932f78eea7c41e51907540a75116781e1b5b` |
| NovaOS tests et lecteur / tests and reader | `ec9a331db8254aec23c86d9daa4e23bcddd8a899` |
| NovaKernel intégré / integrated | `947f7d3f115a80a62cf22c10df5022996da654b7` |
| NovaOS mesuré / measured | `23a7ed91c2237de5e5f5c237d734ec9d7e0ccb2a` |
| NovaDrivers | `af5747080584ada2f88130b2bdcec0f74b793dea` |
| NovaNet | `bf3f5920e43b8e17a1a4924e844ef6739a362742` |

## Vérifier sans démarrer · Offline replay

Depuis cette remise de NovaOS Foundation sur Darwin, le premier bloc vérifie les empreintes, les deux bilans hôtes et les traces invitées. La référence de comparaison est [eea73837](../v025-alias-nvme/README.md). Sa campagne et son lecteur historique restent intacts.

From the Foundation NovaOS delivery on Darwin, the first block checks the recorded hashes, both host reports and guest traces. The separate eea73837 campaign supplies the command and actor baseline.

```zsh
set -eu
set -o pipefail
export PYTHONDONTWRITEBYTECODE=1 GIT_ALLOW_PROTOCOL=file CARGO_NET_OFFLINE=true
archives="$(cd ../../.. && pwd -P)/OS-archives"
a="$archives/v025-voisin-invite-1312"
d=novaOS/docs/validation/v025-voisin-invite
verifier_archive() {
  (cd "$1"
   echo "$2  MANIFESTE" | shasum -a 256 -c -
   shasum -a 256 -c MANIFESTE >/dev/null)
}
verifier_archive "$archives/v025-alias-nvme-1312" e7a87260614af0e816a76b71c844d79f788ed5da19c142860e4dc575003001c7
verifier_archive "$a" 8d468f913d41f3fca6d31f28144ca8e403f9188dd567b6b550f4b7006afd352e
for f in verrous-final raccords.sha256 lecteur.sha256;do shasum -a 256 -c "$a/$f";done
(cd ../NovaKernel;shasum -a 256 -c "$a/noyau.sha256")
for isa in arm64 x86_64;do
  /usr/bin/arch "-$isa" /usr/bin/python3 -B "$d/relire.py" "$a" | cmp - "$a/bilan-$isa"
done
git -C ../NovaKernel merge-base --is-ancestor 81ffb2e6434619c1eddfd73a777432503f3676af 947f7d3f115a80a62cf22c10df5022996da654b7
git merge-base --is-ancestor d3be8c7c95e0ffe2544cd4b26a914a3d02a8e670 23a7ed91c2237de5e5f5c237d734ec9d7e0ccb2a
```

## Construction et essais hôtes · Build and host tests

Pour reproduire, employer un nouveau shell Zsh avec les outils privés déjà qualifiés. Exécuter le troisième bloc à la suite du deuxième dans le même shell. Les deux exécutables Darwin passent par `arch`. Les contrôles Cargo ciblent x86_64-unknown-none. Relire les 40 et 30 verdicts des dossiers existants sans collecte. Les commandes de construction et les essais n’écrivent que dans le répertoire du nouveau lot sous OS-build.

For reproduction, use a fresh Zsh with the existing qualified local tools. Run the third block after the second in the same shell. The Darwin executables run through `arch`. Cargo type checks target x86_64-unknown-none. Reuse the archived sets of 40 and 30 decisions. Build and test output goes into the new campaign directory under OS-build.

```zsh
set -eu
set -o pipefail
umask 077
t="$(cd ../../.. && pwd -P)"
export LOT="voisin-invite-reproduction-$$"
export ARCHIVE="$t/OS-build/NovaOS/$LOT/preuves"
export LAB="$t/OS-worktrees/tmp/ovmf-net-outils-20261125/venv12/bin/python"
export LIM="$t/OS-archives/historique-worktrees-20261207/preuves-lancement-generique-elf/selection-privee-v_5rasw6/limine-10.8.5.tar.xz"
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
espace
[[ ! -e "$b" && ! -L "$b" ]]
mkdir -m 700 "$b" "$a" "$b/tmp" "$b/OS-build"
assemble 23a7ed91c2237de5e5f5c237d734ec9d7e0ccb2a "$S"
(cd "$S";"$py" -B components/novacoreutils.py check;shasum -a 256 components/*.lock.json >"$a/verrous-final")
cmp "$a/verrous-final" "$t/OS-archives/v025-voisin-invite-1312/verrous-final"
cp "$S/components/.novacoreutils.json" "$a/recu.json"
D=novaOS/docs/validation/v025-voisin-invite
prev="$t/OS-archives/v025-alias-nvme-1312"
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
for profil in nvme-vues-lab nvme-registre-lab nvme-lab vtd-lab net-q35-lab;do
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
cargo build --release --locked --offline --target x86_64-unknown-none -p novaos --features nvme-vues-lab' > "$a/noyau.log" 2>&1 || { tail -30 "$a/noyau.log";exit 1; }
if grep -E 'SIGABRT|rust-objcopy|^error' "$a/noyau.log";then exit 2;fi
tail -6 "$a/noyau.log"
controle;point_hote
mkdir -m 700 "$Q"
run sh "$V/chargeur.sh" "$LIM" "$Q/limine" > "$a/limine.log" 2>&1 || { tail -10 "$a/limine.log";exit 1; }
point_hote;espace
run "$LAB" -B "$V/titulaire_nvme_q35.py" preparer > "$a/cd.log" 2>&1 || { tail -30 "$a/cd.log";exit 1; }
cat "$Q/entrees.json";point_hote;controle
controle;espace
[[ ! -e "$Q/inactif" && ! -e "$a/q35.log" && -e "$Q/entrees.json" && -e "$a/recu.json" ]]
cmp "$a/recu.json" "$S/components/.novacoreutils.json"
(cd "$S"; shasum -c "$a/verrous-final")
git diff --exit-code 3a66b2c6942a3c2481f0750ab5495010df6219a0 HEAD -- "$V/titulaire_nvme_q35.py" novaOS/tests/nvme_{emprunt,qemu,emprunt_test}.py
cmp "$V/titulaire_nvme_q35.py" "$S/$V/titulaire_nvme_q35.py"
"$LAB" -B "$S/$V/confinement_local.py"
"$py" -B - "$prev/q35" "$Q" <<'PY' | tee "$a/chargeurs"
from pathlib import Path
import json, hashlib, sys
assert not sys.flags.optimize
p,q=map(Path,sys.argv[1:])
ref,cand=(json.loads((x/'entrees.json').read_bytes()) for x in (p,q))
assert ref['revision']=='cdc0bfe1a1ede28d93fd5c5c395a49509efedee1' and cand['revision']=='23a7ed91c2237de5e5f5c237d734ec9d7e0ccb2a'
assert len(ref['acteurs'])==4 and cand['acteurs']==ref['acteurs']
def h(b):return hashlib.sha256(b).hexdigest()
raw=(q/'limine/bin/BOOTX64.EFI').read_bytes()
for n in ('lecture','retrait','client'):
 old=(p/n/'limine.conf').read_bytes()
 new=(q/n/'cd/limine.conf').read_bytes()
 assert h(old)==ref[n]['conf'] and h(new)==cand[n]['conf']
 for c in (old,new):
  assert c.endswith(('\n    cmdline: nvme-'+n+'\n').encode())
 assert new.split(b'#')[0]==old.split(b'#')[0]
 boot=(q/n/'BOOTX64.EFI').read_bytes()
 d=hashlib.blake2b(new).hexdigest().encode()
 i=boot.index(d)
 assert h(boot)==cand[n]['boot'] and boot.count(d)==1
 assert boot[:i]+b'0'*len(d)+boot[i+len(d):]==raw
 assert h(boot[:i]+hashlib.blake2b(old).hexdigest().encode()+boot[i+len(d):])==ref[n]['boot']
 print(n,i,len(d),h(raw),ref[n]['boot'],cand[n]['boot'])
PY
point_hote
rc=0
run "$LAB" -B "$V/titulaire_nvme_q35.py" campagne > "$a/q35.log" 2>&1 || rc=$?
controle;point_hote
tail -27 "$a/q35.log"; test ! -e "$Q/inactif/admission.fd";test -e "$Q/retrait.json";(( rc == 0 )) || exit "$rc"
controle;point_hote
[[ ! -e "$Q/inactif/admission.fd" && ! -e "$a/q35" ]]
mkdir -m 700 "$a/q35"
cp "$Q"/{entrees,retrait}.json "$a/q35/"
for nom in lecture retrait client absent;do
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
for nom in ('lecture','retrait','client','absent'):
 d,=(q/nom).glob(nom+'-2-512-*')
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
  serie_hote mutations-q35-$isa /usr/bin/arch "-$isa" /usr/bin/python3 -B novaOS/tests/nvme_emprunt_test.py -v
done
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

**FR** — La relecture intégrale du premier bloc porte sur la réception conservée et son produit exact. Pour une nouvelle campagne, garder les reçus, les journaux de sélection et les empreintes des trois CD. Comparer les pièces compressées dans les bilans aux fichiers d'origine et identifier les quatre acteurs dans l’ELF chargé. Vérifier les contrôles par démarrage et le retrait. Avant de retirer les supports jetables et les compilations propres au lot, vérifier les lecteurs UTM, liens entrants, dépendances QCOW dans les deux sens et fichiers externes, processus, consommateurs et empreintes des preuves durables.

**EN** — Full replay in the first block applies to the recorded run and its exact product. For a fresh campaign, keep the receipts, selection logs and three CD hashes. Match compressed evidence to original files and identify all four actors inside the loaded ELF. Verify per-boot controls and release. Before removing the disposable media and build output, check UTM drives, incoming links, QCOW dependencies in both directions, external files, processes, consumers and lasting evidence hashes.

## Preuves vérifiées · Verified evidence

| Pièce / Artifact | SHA-256 |
|---|---|
| `OS-archives/v025-voisin-invite-1312/MANIFESTE` · 90 | `8d468f913d41f3fca6d31f28144ca8e403f9188dd567b6b550f4b7006afd352e` |
| `recu.json` | `06c948fbb297d54dfda79ee309d9e6f1a454cb66eb41b75a90d09e809abd7ecb` |
| Noyau lié / Linked kernel | `720066db9d4f0affb23b6e1b5c35aaa3ec8b571a196f9d72f4336b96a98224b7` |
| ELF chargé / Loaded ELF | `19b956dc170ed166ecc59d8b4317f624ca8802b9da011d01a84d54c02e343daa` |
| `bilan-arm64` et / and `bilan-x86_64` | `2c9ad8106ca56011ac999fd000da9c7ca2251997e5e08ba79a80f43f97b76baa` |
| `relire.py` · b203e05a00dc8aa1513a029c8fb6fde76c6ff624 | `01a0f427c72f27772951f098efa13cd92004fc6a4690b71ff3f18e77a03729f5` |

La présérie et l’assemblage candidat concordent sur les quatre sources de tests NovaOS et les six fichiers modifiés parmi les 252 de NovaKernel. Seul le verrou NovaKernel change. Le raccord final journalise les décalages et les motifs fournis par le contrôle. Les archives conservent les 20 empreintes des produits de test hôtes, les deux reçus, les neuf verrous et les journaux.

The preflight and candidate assemblies agree on the four NovaOS test files and six changed files among 252 in NovaKernel. Only the NovaKernel lock changed. Integration logs offsets and refusals from the check itself. Evidence includes 20 host test product hashes, both receipts, nine locks and logs.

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

**FR** — 559 exécutions réussies par ISA avec recouvrement, hors présérie. Les treize exclusions par ISA correspondent aux entrées privées des acquisitions Dynabook, R05, décodeurs et DMAR. Les quatre nouveaux tests vérifient le registre d’origine et la priorité du conflit PCI, l’absence de lecture lors d’un refus initial, les deux seules feuilles NVMe et le désaccord d’une feuille malgré un reçu de pose intact. Le modèle hôte antérieur conserve ses 34 parcours dont 33 refus. Son nominal TGP/NVMe vérifie quatre bornes et seize descripteurs. ALX reste séparé.

**EN** — 559 passing executions per ISA with overlapping cases, excluding preflight. The thirteen skipped cases require private Dynabook, R05, decoder and DMAR inputs. The four new tests check source registry and PCI conflict priority, no reads on early rejection, exactly two NVMe leaves, and a leaf mismatch despite intact mapping receipts. The preceding host model retains 34 paths, including 33 refusals. Its nominal TGP/NVMe case checks four boundaries and sixteen descriptors. ALX remains separate.

Typage / Type checks, cible / target `x86_64-unknown-none` — `nvme-vues-lab`, `nvme-registre-lab`, `nvme-lab`, `vtd-lab`, `net-q35-lab`, `ethernet-oem-froid-ram`. Les constructions incompatibles ont été refusées dans 14, 10 et 13 cas respectivement pour les vues, le registre et la voie froide. Le registre conserve 48 sélecteurs. Les 40 + 30 refus sur dossiers concordent à l’octet près avec la référence. Le veto GM107 demeure. The views, registry and cold profiles rejected 14, 10 and 13 incompatible builds. The ABI retains 48 selectors. All 40 + 30 archived software refusals match the reference byte for byte. The GM107 veto remains.

**FR** — Les 29 pièces compressées dans les quatre bilans ont été rapprochées des originaux. Les quatre acteurs figurent chacun une seule fois dans l’ELF. Pour les trois PE, seul le champ de 128 caractères à l’octet 228309 contenant le condensat de la configuration explique le changement d’empreinte par rapport à la référence. Le contrôle `chargeurs` vérifie ce point en mémoire avant démarrage. Sur chaque ISA, 43 mutations des vues, 33 des alias, 24 du registre, 40 du superviseur et 11 des mesures recalculées sont rejetées sur copies. Neuf tests du lecteur historique passent. Les trois séries historiques avec bail restent lisibles à leur édition et sont refusées à la première borne de vues absente par le nouveau lecteur.

**EN** — All 29 compressed items in the four reports matched their source files. Each of four actors appears once in the ELF. For the three PE files the 128-character configuration digest at byte offset 228309 accounts for the changed hashes relative to the reference. The pre-boot check recorded in `chargeurs` verified this in memory. Each ISA rejected 43 view, 33 mapping, 24 registry, 40 supervisor and 11 rehashed measurement mutations on copies. Nine legacy reader tests passed. The three historical runs with leases remain valid under their original reader. The new reader rejects them at the first missing view check.

### Écart antérieur · Prior discrepancy

Le manifeste de `v025-vues-voisines-1312` a l’empreinte attendue `0723c72dd241110578ce20020c3790441faeb1365248b3f9b44f73a486f6c10b`. Une dernière mesure `df` avait ajouté 194 octets à `espace` après scellement. Le fichier entier échoue au contrôle historique. Les 20 688 premiers octets et les 54 autres pièces concordent. `verifier_ancienne_archive` vérifie également l’empreinte entière du fichier constaté et son suffixe. Aucune pièce antérieure n’a été modifiée. Les vérifications après scellement du présent lot sont en lecture seule.

The preceding host archive has the expected manifest hash above. A final `df` appended 194 bytes to `espace` after sealing. The full file fails the historical checksum. Its first 20,688 bytes and the other 54 artifacts match. The new reader also checks the observed full-file hash and suffix. The older archive remains untouched. Post-seal checks for this campaign are read-only.

## Clôture · Close-out

Les quatre modes de référence fixent la mémoire à 256 Mio. La matrice de 384 Mio à 128 Gio, ArmVirt, les autres menus et les essais physiques ne font pas partie des scénarios autorisés. Seule la sélection privée ajoute le contrôle, sans allocation supplémentaire pour les plans dans le noyau. Deux pages NVMe et deux décalages TGP correspondent aux contrats du profil et de la famille. Une géométrie différente est refusée par cette sélection. Aucune hypothèse de taille universelle ne s’en déduit.

The four reference modes fix memory at 256 MiB. The 384 MiB to 128 GiB matrix, ArmVirt, other menus and physical tests are outside the authorized scenarios. Only the private selection adds this check. The kernel allocates no extra heap storage for plans. The two NVMe pages and two TGP offsets follow the profile and family contracts. This selection rejects other geometries. These counts establish no universal size constraint.

Les cinq avertissements Cargo du noyau restent identiques à ceux du profil de référence. Le lecteur de variables indique la dépréciation de `pkg_resources`. Une prélecture dans le bac à sable a signalé un avertissement Darwin de répertoire temporaire. Le contrôle des processus a été confirmé en lecture seule hors du bac qui interdit `ps`. Les originaux et PK, KEK, db, dbx concordent aux deux bornes de chaque démarrage. Copie inactive unique retirée, verrou libéré, zéro QEMU actif.

All five kernel build warnings match the reference profile. The variable reader emitted a `pkg_resources` deprecation warning. A sandbox dry run printed a Darwin temporary directory warning. Process status was checked read-only outside the sandbox where `ps` was unavailable. The original files and PK, KEK, db and dbx matched before and after each boot. The single temporary inactive copy was removed, the lock released and no QEMU remained active.

| Dépôt / Repository | Branches locales / Local branches | Références distantes en cache / Cached remote refs | Worktrees |
|---|---:|---:|---:|
| NovaOS | 64 | 1 | 17 |
| NovaKernel | 46 | 1 | 6 |
| NovaDrivers | 9 | 1 | 7 |
| NovaNet | 5 | 0 | 4 |

Un chantier avec trois espaces parallèles réutilisés et laissés propres. Les références et les espaces conservent les filiations, les travaux suspendus et les contributions locales. Les autres chantiers et les assemblages protégés restent hors périmètre. Aucun décompte GitHub direct hors ligne. Réexamen après décision de publication et contrôle de restauration. L’inventaire a vérifié 9 389 puis 9 390 fichiers d’assemblage, dix supports ou ESP temporaires et les dépendances dans le périmètre autorisé. Aucun lien entrant trouvé dans les recettes et configurations examinées jusqu’à 1 Mio, ni dépendance QCOW ou UTM identifiée. Seul `OS-build/NovaOS/voisin-invite-1312` a été retiré, soit 3 361 740 Kio mesurés. Gain global pendant le retrait de 2,33 Gio. Le journal `df -k` relève 177,98 Gio libres au début, un minimum de 175,20 Gio et 177,55 Gio à la clôture du banc. Une lecture intermédiaire en console indique 175,09 Gio. La variation globale ne se déduit pas de la seule activité du lot. Preuves privées ajoutées de 4 516 Kio, sans image disque.

One workstream used three existing parallel worktrees, all left clean. Local references and worktrees preserve history, suspended work and individual contributions. Other projects and protected assemblies remain out of scope. Current GitHub branch counts were unavailable offline. Review retained worktrees after a publication decision and restoration checks. The audit verified 9,389 baseline and 9,390 candidate files, ten working media or ESP files and dependencies within scope. It found no incoming references in the recipes and configurations examined up to 1 MiB, and no QCOW or UTM dependency. Only `OS-build/NovaOS/voisin-invite-1312` was removed, totaling 3,361,740 KiB. Global available space grew by 2.33 GiB during removal. The `df -k` log shows 177.98 GiB available initially, a minimum of 175.20 GiB and 177.55 GiB at bench close. An interim console reading showed 175.09 GiB. Global changes cannot be attributed solely to this work. New private evidence totals 4,516 KiB with no disk images.
