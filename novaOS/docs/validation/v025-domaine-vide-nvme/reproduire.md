# Recette et preuves · Reproduction and evidence

13 décembre 2026 · [FR](README.md) · [EN](README.en.md) · [Relecture / Replay](relire.py)

## Révisions locales · Local revisions

| Composant / Component | Commit |
|---|---|
| NovaOS départ / baseline | `1c74711e693ff4d3e329f8337c241aeaf15c617d` |
| NovaKernel départ / baseline | `c2f783ab49d9b005359a4f67db3a471085a73900` |
| NovaKernel domaine RAM / RAM domain | `3207bef7ef5a24ae491a7eed1df4ad417244e316` |
| NovaKernel durée et titulaires / lifetime and holders | `a3d0d568e5fa53f655b751799aa22021224b663b` |
| NovaOS lecteur / reader | `60dd5c227999ffc24c676197aa77944029fa0f45` |
| NovaKernel intégré / integrated | `31027e10b2a8374c79c7d0a7df2094c87c37b807` |
| NovaOS mesuré / measured | `b2f24d128aa46bdc235d6ee6bd878d89e73bfae8` |
| NovaDrivers | `af5747080584ada2f88130b2bdcec0f74b793dea` |
| NovaNet | `bf3f5920e43b8e17a1a4924e844ef6739a362742` |

Lecteur de réception / Acceptance reader · `434d110b6294fc0fbc744bbea641823fea53d4d9`

## Vérifier sans démarrer · Offline replay

Depuis cette remise, vérifier les deux séries de référence et le nouveau lot privé. La comparaison des cinq scénarios prend les commandes de [1c74711e](../v025-coexistence-nvme/README.md). Le lecteur de son contrôle de coexistence conserve sa référence [84140044](../v025-voisin-invite/README.md).

From this delivery, verify both reference series and the new private run. Check the five command streams against 1c74711e. Its existing coexistence reader keeps 84140044 as its own baseline.

```zsh
set -eu
set -o pipefail
export PYTHONDONTWRITEBYTECODE=1 GIT_ALLOW_PROTOCOL=file CARGO_NET_OFFLINE=true
archives="$(cd ../../.. && pwd -P)/OS-archives"
a="$archives/v025-domaine-vide-nvme-1312"
d=novaOS/docs/validation/v025-domaine-vide-nvme
verifier_archive() {
  (cd "$1"
   echo "$2  MANIFESTE" | shasum -a 256 -c -
   shasum -a 256 -c MANIFESTE >/dev/null)
}
verifier_archive "$archives/v025-voisin-invite-1312" 8d468f913d41f3fca6d31f28144ca8e403f9188dd567b6b550f4b7006afd352e
verifier_archive "$archives/v025-coexistence-nvme-1312" ff40ea359d855e5a0780797b91d2b0c878405568e90b24a739638673e2addad1
verifier_archive "$a" df7445bf760e02ad776aaf453a85f26b8f70097fe1912c6336e89385048c7a43
for f in verrous-final raccords.sha256 lecteur.sha256;do shasum -a 256 -c "$a/$f";done
(cd ../NovaKernel;shasum -a 256 -c "$a/noyau.sha256")
for isa in arm64 x86_64;do
  /usr/bin/arch "-$isa" /usr/bin/python3 -B "$d/relire.py" "$a" | cmp - "$a/bilan-$isa"
done
git -C ../NovaKernel merge-base --is-ancestor c2f783ab49d9b005359a4f67db3a471085a73900 31027e10b2a8374c79c7d0a7df2094c87c37b807
git merge-base --is-ancestor 1c74711e693ff4d3e329f8337c241aeaf15c617d b2f24d128aa46bdc235d6ee6bd878d89e73bfae8
```

## Construction et essais hôtes · Build and host tests

Pour reproduire, employer un nouveau shell Zsh avec les outils privés déjà qualifiés. Exécuter le troisième bloc à la suite du deuxième dans le même shell. Les deux exécutables Darwin passent par `arch`. Les contrôles Cargo ciblent x86_64-unknown-none. Relire les 40 et 30 verdicts des dossiers existants sans collecte. Les commandes de construction et les essais n’écrivent que dans le répertoire du nouveau lot sous OS-build.

For reproduction, use a fresh Zsh with the existing qualified local tools. Run the third block after the second in the same shell. The Darwin executables run through `arch`. Cargo type checks target x86_64-unknown-none. Reuse the archived sets of 40 and 30 decisions. Build and test output goes into the new campaign directory under OS-build.

```zsh
set -eu
set -o pipefail
umask 077
t="$(cd ../../.. && pwd -P)"
export LOT="domaine-vide-nvme-reproduction-$$"
export ARCHIVE="$t/OS-build/NovaOS/$LOT/preuves"
export LAB="$t/OS-worktrees/tmp/ovmf-net-outils-20261125/venv12/bin/python"
export LIM="$t/OS-archives/historique-worktrees-20261207/preuves-lancement-generique-elf/selection-privee-v_5rasw6/limine-10.8.5.tar.xz"
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
espace
[[ ! -e "$b" && ! -L "$b" ]]
mkdir -m 700 "$b" "$a" "$b/tmp" "$b/OS-build"
assemble b2f24d128aa46bdc235d6ee6bd878d89e73bfae8 "$S"
(cd "$S";"$py" -B components/novacoreutils.py check;shasum -a 256 components/*.lock.json >"$a/verrous-final")
cmp "$a/verrous-final" "$t/OS-archives/v025-domaine-vide-nvme-1312/verrous-final"
cp "$S/components/.novacoreutils.json" "$a/recu.json"
D=novaOS/docs/validation/v025-domaine-vide-nvme
prev="$t/OS-archives/v025-coexistence-nvme-1312"
ancienne="$t/OS-archives/v025-voisin-invite-1312"
assemble 1c74711e693ff4d3e329f8337c241aeaf15c617d "$b/base" >"$a/base-assemblage.log"
"$py" -B - "$b/base" "$S" <<'PY'
from pathlib import Path
from hashlib import sha256
import sys
a,b=[Path(x)/"novaOS/kernel/src" for x in sys.argv[1:]]
def part(s,fn):
    t=s.split("fn "+fn+"(",1)[1]
    return t.split("\n}",1)[0].split("{\n",1)[1]
def h(t):return sha256(t.encode()).hexdigest()
for f in ["hardware/physical_dma.rs","sched/process/ipc/mod.rs","hardware/nvme_domain.rs","hardware/vtd_lab.rs"]:
    assert (a/f).read_bytes()==(b/f).read_bytes()
    print(f,h((a/f).read_text()))
t,u=((x/"hardware/physical_dma/natif.rs").read_text() for x in (a,b))
v=part(t,"verifier_domaine_oem_vide").removeprefix("    let d = &u.domaines[k];\n")
p=part(u,"verifier_etat_oem_vide")
assert v==p.replace("u.disponible\n","u.disponible.get()\n")
assert part(u,"verifier_domaine_oem_vide").strip()=="""let portee = PorteeFroide {
        disponible: u.disponible.get(),
        boot: u.boot,
        base: u.base,
        segment: u.segment,
    };
    verifier_etat_oem_vide(&portee, &u.domaines[k], token, borne)"""
print("verifier_domaine_oem_vide",h(v))
o,n=part(t,"relever_froid"),part(u,"relever_froid")
g=part(u,"identite_oem_vide")
expr=g.split("(d.sid",1)[1].split(".then_some",1)[0].strip()
assert g.strip().startswith("let [nic] = d.identites.as_slice() else { return None };")
assert expr.endswith(")") and g.strip().endswith(".then_some(())?;\n    Some((nic, super::port_oem::lecture::profil(nic.id, nic.classe_revision)?))")
expr="d.sid "+expr[:-1].replace("d.did == did","d.did == 1").replace("d.incarnation == incarnation","d.incarnation == 1").replace("d.epoque == epoque","d.epoque == 1")
expr+="\n        && super::port_oem::lecture::profil(nic.id, nic.classe_revision).is_some()"
assert expr in o
assert o==n.replace("identite_oem_vide(d, 1, 1, 1).is_some()",expr)
print("relever_froid",h(o))
for nom in ("precontroler_oem_ferme","prendre_et_rendre_oem_ferme","domaine_oem_vide","registre_reseau_vide"):
    assert part(t,nom)==part(u,nom)
    print(nom,h(part(u,nom)))
PY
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
serie_hote domaine "$py" -B "$V/remise_fermee.py" "$b/OS-build/domaine" --domaine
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
serie_hote exclusions-domaine "$py" -B "$V/test_exclusions_remise.py" --domaine
for profil in nvme-domaine-lab nvme-titulaire-lab nvme-vues-lab nvme-registre-lab nvme-lab vtd-lab net-q35-lab;do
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
cargo build --release --locked --offline --target x86_64-unknown-none -p novaos --features nvme-domaine-lab' > "$a/noyau.log" 2>&1 || { tail -30 "$a/noyau.log";exit 1; }
if grep -E 'SIGABRT|rust-objcopy|^error' "$a/noyau.log";then exit 2;fi
tail -6 "$a/noyau.log"
controle;point_hote
mkdir -m 700 "$Q"
run sh "$V/chargeur.sh" "$LIM" "$Q/limine" > "$a/limine.log" 2>&1 || { tail -10 "$a/limine.log";exit 1; }
point_hote;espace
run "$LAB" -B "$V/titulaire_nvme_q35.py" preparer-coexistence > "$a/cd.log" 2>&1 || { tail -30 "$a/cd.log";exit 1; }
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
controle;espace
[[ ! -e "$Q/inactif" && ! -e "$a/q35.log" && -e "$Q/entrees.json" && -e "$a/recu.json" ]]
cmp "$a/recu.json" "$S/components/.novacoreutils.json"
(cd "$S"; shasum -c "$a/verrous-final")
git diff --exit-code 6b938cf6a6ec2e390bcf92b182fd14b79304c66f HEAD -- novaOS/tests/nvme_{emprunt,qemu,emprunt_test}.py
git diff --exit-code 1c74711e693ff4d3e329f8337c241aeaf15c617d HEAD -- "$V/titulaire_nvme_q35.py" novaOS/user "$V/coexistence_nvme.py"
cmp "$V/titulaire_nvme_q35.py" "$S/$V/titulaire_nvme_q35.py"
"$LAB" -B "$S/$V/confinement_local.py"
"$py" -B - "$prev/q35" "$Q" <<'PY' | tee "$a/chargeurs"
from pathlib import Path
import json, hashlib, sys
assert not sys.flags.optimize
p,q=map(Path,sys.argv[1:])
ref,cand=(json.loads((x/'entrees.json').read_bytes()) for x in (p,q))
assert ref['revision']=='2a62731d9518c97cdb3a5ab73f370938aa00c9ca' and cand['revision']=='b2f24d128aa46bdc235d6ee6bd878d89e73bfae8'
assert len(ref['acteurs']) == 5 and cand['acteurs'] == ref['acteurs']
def h(b):return hashlib.sha256(b).hexdigest()
raw=(q/'limine/bin/BOOTX64.EFI').read_bytes()
for n in ('lecture','retrait','client','pertes'):
 reference=n
 old=(p/reference/'limine.conf').read_bytes()
 new=(q/n/'cd/limine.conf').read_bytes()
 assert h(old)==ref[reference]['conf'] and h(new)==cand[n]['conf']
 for c,nom in ((old,'lecture-pertes' if n=='pertes' else n),(new,'lecture-pertes' if n=='pertes' else n)):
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
tail -27 "$a/q35.log"; test ! -e "$Q/inactif/admission.fd";test -e "$Q/retrait.json";exit $rc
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
  run /usr/bin/arch "-$isa" /usr/bin/python3 -B "$V/coexistence_nvme.py" "$a/q35" "$ancienne" > "$a/coexistence-$isa"
  run /usr/bin/arch "-$isa" /usr/bin/python3 -B "$V/domaine_nvme.py" "$a/q35" "$prev" > "$a/domaine-$isa"
  serie_hote mutations-q35-$isa /usr/bin/arch "-$isa" /usr/bin/python3 -B novaOS/tests/nvme_emprunt_test.py -v
done
cmp "$a/domaine-arm64" "$a/domaine-x86_64";tail -9 "$a/domaine-arm64"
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
| `OS-archives/v025-domaine-vide-nvme-1312/MANIFESTE` | `df7445bf760e02ad776aaf453a85f26b8f70097fe1912c6336e89385048c7a43` |
| `recu.json` | `4fb3e426f990d853453ba0edcb0ea7ee0d0bb07f85c1f00c93fc9715cd976e11` |
| `verrous-final` | `6358e50b996ad647445d4fe2aef62cbe0dba631d9c5fc5f5651ef450974bcc1d` |
| `predicats` | `8b280bfb05a68d9afcd235f7fba5cf7092df774eb846350216603a0d39f7ed03` |
| `chargeurs` | `2087f18edcff430f474852bfc681a58a90fa0461221abf5758ea93091b0be738` |
| `q35/entrees.json` | `d70d323eeccc65a10e1ff89d0ef7eb3a750cd83d0337fecb5518356a24b923ec` |
| `q35/retrait.json` | `421b38484a6565c0f5a597064066b9285f6ec6dfcf2e50148383b9daac41c547` |
| `mutation-initiale` | `4c58d1e95ce5ceda34362684fea1b976f8f0ab4cf704039c93fbb12ecf821204` |
| `bilan-arm64` | `4649cd4e6439d385289964154027787dd15ec1f3f6356756b464a05db4d7ff5a` |
| `bilan-x86_64` | `4649cd4e6439d385289964154027787dd15ec1f3f6356756b464a05db4d7ff5a` |
| `noyau` | `1a3b696d08105ffd040544e3452c0ef7729f09b38aa7e5e377cd234228242533` |
| `charge` | `94a57c0f1d1f18940d6a8358e924425cdb13e9ea1ed8dfe2186a0ef38588e05e` |
| `driver` | `8351692d316eb46398f5308ad2767f8c574cbe9a8b31f8123ca695f32b0b754a` |
| `block` | `8c564db6bba98831b71c77c7b44465812ee605284d05450d0d5daf0bc5f64f2e` |
| `client` | `c70dc7e61400db19bac55a071fa63ab2f4eab92a26a092dc2e06f41dba37535c` |
| `manager` | `0e3c87760a4536abc00a88b4fd2678a357a5317cefa6abd8ad1f5599c9a4e285` |
| `titulaire` | `0f548e2a9b64d97c1a981027835ef59d6b31c503de835f60672bfe24b188dcfa` |
| `lecture ISO` | `503ab7018ffdf8a5b29fd1d372ffb3264b57dcc27124bf8d4620eb826610d388` |
| `retrait ISO` | `aa6d5a0158453883e05a2413f95f14dce088162af6edf1bf12a67c462dbc9c37` |
| `client ISO` | `00d2cdf48e327f01eacc0c3c2765bd462390e604a6b159bce64f1ce5d5526418` |
| `pertes ISO` | `63b341b5f95f69c968a8286d2c30fd32e4d947ad5b05268dab9dc68012235673` |
| `lecture série / serial` | `1bfac7aab80bfdf95080ca336b45c08c9d9329861b5eb7e9328549aef6437531` |
| `retrait série / serial` | `83bde21073265b6732d97e7e5fbafb88f0c6938ea35015f886ddf3cb14743284` |
| `client série / serial` | `a3ea2718706226d2b65f52a314e37b3565852798d23924cc45be11c0e8a22aaf` |
| `absent série / serial` | `771bca8810bf23254e4d26f10b2d9293b96203def6bcef2eb481ae7350b474aa` |
| `pertes série / serial` | `b6b226665df1b2364e90ed3b3831f85b8717d2e084cfbec6662215eb6411252d` |

La projection de typage et l’assemblage candidat concordent sur les sept sources touchées, quatre chez NovaKernel et trois chez NovaOS. Le nouveau verrou ne change que les quatre entrées Kernel et la filiation correspondante. Le relevé `predicats` compare le corps commun après extraction et les six conditions du profil historique. La voie froide conserve ses contrôles du stockage représenté. Aucune variation de comportement identifiée ne justifie de rejouer sa campagne invitée.

The type check and measured assembly match on seven source files, four in NovaKernel and three in NovaOS. Only the four kernel entries and their ancestry changed in the lock. The `predicats` record compares the extracted common body and the six historical profile conditions. The cold path retains its separate storage checks. No identified behavior change warranted a new guest campaign for that profile.

### Exécution par ISA · Execution per ISA

| Suite | Réussis / Passed | Ignorés / Skipped |
|---|---:|---:|
| Domaine RAM et continuité / RAM domain and continuity | 5 | 0 |
| Continuité / Continuity | 1 | 0 |
| Froid / Cold | 20 | 1 |
| Emprunt / Borrow | 44 | 2 |
| Registre / Registry | 53 | 2 |
| Alias | 70 | 2 |
| Vues voisines / Neighbor views | 78 | 2 |
| Plan invité sur hôte / Guest plan on host | 82 | 2 |
| Réservation / Reservation | 62 | 0 |
| Coopération / Cooperation | 70 | 2 |
| 5U | 25 | 0 |
| Inventaire sur trois projections / Inventory on three projections | 54 | 0 |
| **Total** | **564** | **13** |

Ces passages incluent les recouvrements entre suites. Les treize cas ignorés exigent les entrées privées des campagnes Dynabook, R05, décodeurs ou DMAR. Les sept suites historiques de remise fermée comptent 86 refus de compilation attendus par ISA. La sélection `--domaine` en ajoute six, dont quatre spécifiques à la confidentialité du jeton, au réemploi et à la durée du constat. Les quatre nouveaux tests exécutent entre autres 35 altérations appliquées avant le premier constat puis après un premier succès. Ces altérations sont injectées sur hôte.

These counts include overlapping suites. The thirteen skipped cases require private Dynabook, R05, decoder or DMAR inputs. The seven historical closed handoff suites verify 86 expected compiler refusals per ISA. The `--domaine` selection verifies another six including four on token privacy, reuse and borrow lifetime. The four new tests include 35 host-only alterations applied before the first observation and after a successful observation.

Typage / Type checks · `x86_64-unknown-none` · `nvme-domaine-lab`, `nvme-titulaire-lab`, `nvme-vues-lab`, `nvme-registre-lab`, `nvme-lab`, `vtd-lab`, `net-q35-lab`, `ethernet-oem-froid-ram`. Les profils domaine, titulaire, vues, registre et froid ont exclu 16, 15, 14, 10 et 13 constructions. Le registre ABI a conservé 48 sélecteurs. Les 40 + 30 refus sur dossiers et le veto GM107 restent inchangés. The domain, holder, view, registry and cold profiles rejected 16, 15, 14, 10 and 13 incompatible builds. The 48 selectors, 40 + 30 offline refusals and GM107 veto are unchanged.

Les 36 pièces compressées dans les cinq bilans concordent avec les fichiers originaux de cette exécution. Par ISA, neuf tests du lecteur d’emprunt et 40, 24, 33, 43, 54 et 62 mutations rejetées pour le superviseur, le registre, les alias, le plan, la coexistence et le domaine RAM. Le lecteur de réception vérifie aussi 11 substitutions sur les quatre témoins et sept sur la variante, avec empreintes recalculées. Le contre-exemple `mutation-initiale` motive le contrôle supplémentaire du même champ sur deux événements distincts. Aucune panne artificielle n’a été injectée dans les VM.

All 36 compressed records match their source files. Each ISA ran nine borrow-reader tests and rejected 40, 24, 33, 43, 54 and 62 offline mutations for supervisor, registry, mappings, plan, coexistence and RAM domain. The acceptance reader also verifies 11 substitutions on the four scenarios and seven on the variant with recomputed hashes. The `mutation-initiale` counterexample explains the additional check targeting the same field on two distinct events. No artificial hardware faults were injected into the VMs.

## Clôture · Close-out

La recette prescrite fixe 256 Mio, deux vCPU et des secteurs de 512 octets. Pas de changement de géométrie des mappings. Les points 384 Mio et 4 à 128 Gio, ArmVirt, les autres menus et le matériel sont hors de cette réception x86_64 privée. Cinq avertissements de compilation identiques à la référence et avertissement de dépréciation de `pkg_resources` du lecteur de variables. Aucun changement de réglage.

The required recipe uses 256 MiB, two vCPUs and 512-byte sectors. Mapping geometry is unchanged. The 384 MiB and 4–128 GiB points, ArmVirt, other menus and hardware were outside this private x86_64 run. Five compiler warnings match the baseline. The variable reader emitted a `pkg_resources` deprecation warning. Settings were unchanged.

| Dépôt / Repository | Branches locales / Local branches | Références distantes en cache / Cached remote refs | Worktrees |
|---|---:|---:|---:|
| NovaOS | 66 | 1 | 17 |
| NovaKernel | 50 | 1 | 6 |
| NovaDrivers | 9 | 1 | 7 |
| NovaNet | 5 | 0 | 4 |

Un chantier de développement pour ce mandat, trois espaces parallèles réutilisés et propres. Les lignées non publiées, les travaux suspendus et les références historiques motivent le dépassement des objectifs. Revue à la prochaine intégration autorisée. Comptages distants limités au cache local. Aucun contact avec GitHub, push ou fusion.

One development workstream with three reused and clean parallel checkouts. Unpublished branches, suspended work and retained history account for the excess over management targets. Review at the next authorized integration. Remote counts reflect local cached references. No GitHub contact, push or merge.

Le contrôle des dépendances a identifié quatre ISO, quatre partitions EFI et cinq disques fictifs. Il a examiné 34 espaces de travail hors chantiers exclus, les configurations et lecteurs UTM, liens entrants, en-têtes QCOW et fichiers ouverts. Les deux assemblages contenaient 9 400 et 9 401 fichiers. Les seuls temporaires du mandat ont été retirés après double vérification. Pic observé de 3 546 716 Kio sous OS-build. Espace disponible au début du journal de campagne de 392,27 Gio, minimum journalisé de 389,37 Gio et 389,42 Gio au scellement. Le retrait a coïncidé avec une hausse de 38 928 Kio selon `df -k`. La variation globale reste sans attribution. L’ajout privé net est de 4 672 Kio, 104 pièces au manifeste, aucune image disque ni copie OVMF conservée. Originaux inchangés, verrou libre et aucun QEMU actif.

Dependency checks identified four ISOs, four EFI system partitions and five synthetic drives. Checks covered 34 worktrees outside excluded work, UTM configurations and drives, incoming links, QCOW headers and open files. The two assemblies held 9,400 and 9,401 files. Only this campaign’s temporary output was removed after two checks. Peak observed usage in OS-build was 3,546,716 KiB. Logged free space started at 392.27 GiB, reached a low of 389.37 GiB and stood at 389.42 GiB at sealing. During cleanup `df -k` reported a 38,928 KiB increase. The overall volume change remains unattributed. Net private evidence added 4,672 KiB with 104 manifest entries. No disk image or OVMF copy was retained. The originals were unchanged, the lock was free and no QEMU was running.
