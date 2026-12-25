# Recette et preuves · Reproduction and evidence

13 décembre 2026 · [FR](README.md) · [EN](README.en.md) · [Lecteur de réception / Acceptance reader](relire.py)

## Révisions locales · Local revisions

| Composant / Component | Commit |
|---|---|
| NovaOS départ / baseline | `4994050f7513917e3918468c14f7526273364ba8` |
| NovaKernel départ / baseline | `45604b28220d68dc242eaf71eca787180ed47b29` |
| NovaDrivers départ / baseline | `7929b2b5ab7454f6ccdde8e34993b20811839247` |
| Agent pilote / driver | `67dd29cdb30bc821434c33c272ea72f0aba7b47e` |
| Agent registre / registry | `af36e12e326fe4f14a80ba2973c7d20587c14b5b` |
| Agent épreuves / tests | `08944c619f09027b12f2de4822840d310efedf67` |
| NovaDrivers intégré / integrated | `af5747080584ada2f88130b2bdcec0f74b793dea` |
| NovaKernel intégré / integrated | `81ffb2e6434619c1eddfd73a777432503f3676af` |
| NovaOS mesuré / measured | `c2b0f747c6c12e22f5d2d8e19404268331114db2` |
| NovaOS lecteurs / readers | `36bfe74b117e90d7f4413e07f455cb8a5348e19e` |
| NovaNet | `bf3f5920e43b8e17a1a4924e844ef6739a362742` |

## Vérifier sans démarrer · Offline replay

Depuis cette remise NovaOS Foundation sur Darwin, le premier bloc vérifie les empreintes des archives privées et les bilans sur chaque ISA. Le lecteur de [4994050f](../v025-alias-nvme/README.md) conserve ses propres références, dont [78688864](../v025-registre-nvme/README.md). La campagne Q35 reste à sa révision. Les pièces de référence sont relues sans accès matériel.

Run the first block from this Foundation NovaOS delivery on Darwin. It checks the private archives and replays the host evidence on each ISA. The historical reader checks the older guest traces against their own revisions. No device is required.

```zsh
set -eu
set -o pipefail
export PYTHONDONTWRITEBYTECODE=1 GIT_ALLOW_PROTOCOL=file CARGO_NET_OFFLINE=true GIT_NO_LAZY_FETCH=1
archives="$(cd ../../.. && pwd -P)/OS-archives"
a="$archives/v025-vues-voisines-1312"
d=novaOS/docs/validation/v025-vues-voisines
verifier_archive() {
  (cd "$1"
   echo "$2  MANIFESTE" | shasum -a 256 -c -
   shasum -a 256 -c MANIFESTE >/dev/null)
}
verifier_archive "$archives/v025-registre-nvme-1312" 0f49ec4a5df648a9b51bf255af11222755d880a46f059828ece90869b89bdd98
verifier_archive "$archives/v025-alias-nvme-1312" e7a87260614af0e816a76b71c844d79f788ed5da19c142860e4dc575003001c7
verifier_archive "$a" 0723c72dd241110578ce20020c3790441faeb1365248b3f9b44f73a486f6c10b
for f in verrous-final raccords.sha256 lecteur.sha256;do shasum -a 256 -c "$a/$f";done
(cd ../NovaKernel;shasum -a 256 -c "$a/noyau.sha256")
(cd ../NovaDrivers;shasum -a 256 -c "$a/pilote.sha256")
for isa in arm64 x86_64;do
  /usr/bin/arch "-$isa" /usr/bin/python3 -B "$d/relire.py" "$a" | cmp - "$a/bilan-$isa"
done
git -C ../NovaKernel merge-base --is-ancestor 45604b28220d68dc242eaf71eca787180ed47b29 81ffb2e6434619c1eddfd73a777432503f3676af
git -C ../NovaDrivers merge-base --is-ancestor 7929b2b5ab7454f6ccdde8e34993b20811839247 af5747080584ada2f88130b2bdcec0f74b793dea
git merge-base --is-ancestor 4994050f7513917e3918468c14f7526273364ba8 c2b0f747c6c12e22f5d2d8e19404268331114db2
```

## Assemblage et essais hôtes · Assembly and host tests

Le second bloc reconstruit le candidat depuis les neuf composants verrouillés et lance les témoins ciblés dans un répertoire neuf de OS-build. Les vérifications de types visent x86_64-unknown-none. Aucun démarrage. Les outils de l’environnement local sont vérifiés par la recette commune. Les deux prévalidations restent documentées dans l’archive. Les commandes ci-dessous rejouent la version intégrée.

The second block rebuilds the candidate against the nine locked sources in a fresh OS-build directory. It runs the selected host tests, type checks the x86_64 consumers and compares the NVMe kernel offline. No VM is started. The archive keeps both pre-integration runs. These commands exercise the integrated sources.

```zsh
set -eu
set -o pipefail
umask 077
t="$(cd ../../.. && pwd -P)"
export LOT="vues-voisines-reproduction-$$"
export ARCHIVE="$t/OS-build/NovaOS/$LOT/preuves"
export LAB="$t/OS-worktrees/tmp/ovmf-net-outils-20261125/venv12/bin/python"
export LIM="$t/OS-archives/historique-worktrees-20261207/preuves-lancement-generique-elf/selection-privee-v_5rasw6/limine-10.8.5.tar.xz"
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
espace
[[ ! -e "$b" && ! -L "$b" ]]
mkdir -m 700 "$b" "$a" "$b/tmp" "$b/OS-build"
assemble c2b0f747c6c12e22f5d2d8e19404268331114db2 "$S"
(cd "$S";"$py" -B components/novacoreutils.py check;shasum -a 256 components/*.lock.json >"$a/verrous-final")
cmp "$a/verrous-final" "$t/OS-archives/v025-vues-voisines-1312/verrous-final"
cp "$S/components/.novacoreutils.json" "$a/recu.json"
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
serie_hote vues "$py" -B "$V/remise_fermee.py" "$b/OS-build/vues" --vues-voisines
serie_hote alias "$py" -B "$V/remise_fermee.py" "$b/OS-build/alias" --alias-nvme
serie_hote registre "$py" -B "$V/remise_fermee.py" "$b/OS-build/registre" --registre-nvme
serie_hote emprunt "$py" -B "$V/remise_fermee.py" "$b/OS-build/emprunt" --emprunt-nvme
for profil in registre emprunt;do
  for cpu in aarch64 x86_64;do
    isa=$cpu;[[ $cpu != aarch64 ]]||isa=arm64
    exe="$b/OS-build/$profil/$cpu"
    lipo -verify_arch "$isa" "$exe"
    serie_hote "pci-$profil-$isa" /usr/bin/arch "-$isa" "$exe" --test-threads=1 hardware::pci_inventory::tests:: --skip profil_nvme_q35
  done
  diff <(grep '^test hardware' "$a/pci-$profil-arm64.log") <(grep '^test hardware' "$a/pci-$profil-x86_64.log")
done
diff <(grep '^test hardware' "$a/pci-registre-arm64.log") <(grep '^test hardware' "$a/pci-emprunt-arm64.log")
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
! grep -E 'rust-objcopy|SIGABRT' "$a/types-verif.log"
point_hote;espace
unset RUSTFLAGS
serie_hote exclusions "$py" -B "$V/test_exclusions_remise.py" --froid
point_hote;espace
serie_hote exclusions-registre "$py" -B "$V/test_exclusions_remise.py" --registre
unset NOVA_THREAD_PROBE_ELF
for profil in nvme-registre-lab nvme-lab vtd-lab net-q35-lab;do
  serie_hote "types-$profil" cargo check --release --locked --offline --target x86_64-unknown-none --manifest-path novaOS/Cargo.toml -p novaos --features "$profil"
done
point_hote;espace
controle;point_hote;espace
export CARGO_TARGET_DIR="$b/OS-build/cargo" DYLD_FALLBACK_LIBRARY_PATH="$("$RUSTC" --print sysroot)/lib"
[[ ! -e "$CARGO_TARGET_DIR" && ! -e "$a/noyau.log" ]]
run sh -ec 'cd novaOS
export DYLD_FALLBACK_LIBRARY_PATH="$("$RUSTC" --print sysroot)/lib"
cargo build --release --locked --offline --target x86_64-unknown-none -p novaos --features nvme-registre-lab' > "$a/noyau.log" 2>&1 || { tail -30 "$a/noyau.log";exit 1; }
if grep -E 'SIGABRT|rust-objcopy|^error' "$a/noyau.log";then exit 2;fi
tail -6 "$a/noyau.log"
controle;point_hote

elf=$b/OS-build/cargo/x86_64-unknown-none/release/novaos
llvm-objcopy --strip-all "$elf" "$b/OS-build/nvme.elf"
"$py" -B - "$prev/q35" "$elf" "$b/OS-build/nvme.elf" > "$a/comparaison" <<'PY'
from pathlib import Path
from hashlib import sha256
import sys,gzip,json
ancien,k,elf=map(Path,sys.argv[1:])
h=lambda x:sha256(x).hexdigest()
avant=json.loads((ancien/'entrees.json').read_bytes())['noyau']
a=gzip.decompress((ancien/'charge.elf.gz').read_bytes())
b=elf.read_bytes()
assert avant=='f14fe11c88179b1fa2db98569ceb5138389b572c1e9acdac294ea38af2162634' and h(a)=='d015012f4dd6095b2959912c4309cd660eec1bd56ae9db4a3fa6e4e50e0ff9ff'
print('noyau',avant,h(k.read_bytes()))
print('charge',h(a),h(b))
print('taille',len(a),len(b))
print('identique',int(a==b))
PY
cat "$a/comparaison"
d=novaOS/docs/validation/v025-vues-voisines
"$py" -B "$d/comparer.py" "$prev/q35" "$b/OS-build/nvme.elf" >"$a/comparaison-elf.json"
cat "$a/comparaison-elf.json"
point_hote
espace
```

## Produits et limites · Products and limits

| SHA-256 | Historique / Historical | Reconstruction / Rebuilt |
|---|---|---|
| Noyau / Kernel | `f14fe11c88179b1fa2db98569ceb5138389b572c1e9acdac294ea38af2162634` | `303f9af9c74838f3cfcf8c6eaf126fd7c240bd2fc18dd9f06a19d25864f4a543` |
| ELF dépouillé / Stripped ELF | `d015012f4dd6095b2959912c4309cd660eec1bd56ae9db4a3fa6e4e50e0ff9ff` | `d608f1cc1f3f876a9eddc64b87ed3366b705f9bdb0641d2f94c2d35ba28dc5b7` |

Les deux charges font 6 533 072 octets. [Le comparateur](comparer.py) confronte les plages des quatre acteurs aux fichiers complets produits par la construction. Il identifie chaque objet modifié par comparaison avec un fichier complet et vérifie tous les octets hors de ces objets. Le SHA-256 de `.text` est `12b22250f84aad1d3734d5a7c95157e04acec7c69a624f9ebc5f0aa15888e909`. La comparaison initiale a précédé le retrait des intermédiaires. Le premier bloc vérifie le relevé scellé. Le second permet une nouvelle comparaison. Un écart hors des objets identifiés interrompt ce contrôle.

Both stripped images contain 6,533,072 bytes. The comparator checks the four actors against complete build outputs and matches each differing embedded object to a build output. It verifies all bytes outside those objects. The initial comparison ran before cleanup. The first block checks the sealed report. The second runs a new comparison and stops if a difference falls outside the identified objects.

| Preuve / Evidence | SHA-256 |
|---|---|
| `comparaison-elf.json` | `9d9def9f4e052bd004a576b47d4518567d55d292aa05cf2365c19609928f3c4d` |
| `bilan-arm64` et / and `bilan-x86_64` | `800196916c1418ac7ec9bbb276eaeab808b06aa7864906ce8ca7aa7e621fdf61` |

## Lecture des résultats · Reading the results

- `vues.log` donne les relevés, les rappels par borne, le nombre de lectures de descripteurs du modèle et les validations terminées. `contre-exemple-lecteur` conserve le cas où une mutation atteignait la mauvaise série. `trajets.log` est une relecture sur dossiers.
- `vues.log` records observations, callbacks by boundary, descriptor reads in the model and completed checks. `contre-exemple-lecteur` preserves the initially misdirected mutation. `trajets.log` contains offline case-file results.
- Les numéros de fonction et les adresses du banc sont fictifs. L’index physique de BAR est distinct de l’index de routage. `comparaison` donne pour chaque objet son empreinte précédente puis l’empreinte reconstruite. Conserver les preuves indispensables, vérifier les dépendances avant le retrait des seuls intermédiaires de cette reproduction.
- The model uses test identities and addresses. The physical BAR index is separate from the routing index. In `comparaison` each previous digest precedes the rebuilt digest. Keep essential evidence and check dependencies before removing this run’s own reproducible intermediates.

## Clôture · Closeout

- Le premier bloc a été exécuté à la remise. Les deux blocs ont été contrôlés par `zsh -fn`. Les étapes du second bloc ont été exercées pendant la qualification. Aucune seconde construction après nettoyage. Les huit sources modifiées ont été comparées à la seconde prévalidation. Les deux assemblages contenaient 9 383 puis 9 384 fichiers de sources vérifiés. Seuls les verrous NovaKernel et NovaDrivers changent.
- The first block ran at delivery. Both blocks passed `zsh -fn`. The build and tests in the second block ran during qualification, with no second build after cleanup. The eight changed source files matched the second pre-integration run. Both assemblies were checked against 9,383 and 9,384 source files respectively. Only the NovaKernel and NovaDrivers locks changed.

| Dépôt / Repository | Branches locales / Local branches | Références distantes locales / Cached remote refs | Espaces / Worktrees |
|---|---:|---:|---:|
| NovaOS | 63 | 1 | 17 |
| NovaKernel | 44 | 1 | 6 |
| NovaDrivers | 9 | 1 | 7 |
| NovaNet | 5 | 0 | 4 |

Une seule lignée de travail pour ce mandat, `codex/ethernet-pcie-v025`. Trois espaces propres réutilisés pour le parallélisme. Les lignées non publiées, suspensions et assemblages protégés restent en place, à revoir après vérification de leur intégration et de leurs dépendances. Aucun contact GitHub. Le nombre actuel de branches distantes et l’activité des autres chantiers ne sont pas établis. Le bilan d’espace porte sur ce lot exclusivement.

One active work stream for this mandate on `codex/ethernet-pcie-v025`, with three clean worktrees reused in parallel. Unpublished history, suspended work and protected assemblies remain pending integration and dependency checks. No GitHub contact. Current remote branch counts and other work streams were not surveyed. The space figures cover this run only.

- `OS-archives/v025-vues-voisines-1312` contient 55 pièces vérifiées par le manifeste, 2 092 Kio avec le manifeste. `inventaire-local` précise le périmètre de recherche des dépendances. `retrait` et `espace` consignent les mesures. Le seul lot de 4 038 488 Kio sous OS-build a été retiré. Espace libre de 178,51 Gio au départ, 175,77 Gio au minimum et 177,99 Gio au scellement. Gain observé pendant le retrait de 2,19 Gio sur le volume partagé.
- The manifest covers 55 files, 2,092 KiB including the manifest. `inventaire-local` records the scope of dependency checks. `retrait` and `espace` record disk usage. Only this run’s 4,038,488 KiB of OS-build intermediates were removed. Free space was 178.51 GiB at entry, 175.77 GiB at the minimum and 177.99 GiB when the evidence was sealed. The shared volume gained 2.19 GiB during cleanup.
