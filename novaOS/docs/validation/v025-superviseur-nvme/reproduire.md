# Recette et preuves · Reproduction and evidence

13 décembre 2026 · [FR](README.md) · [EN](README.en.md) · [Lecteur de réception / Acceptance reader](relire.py)

## Révisions locales · Local revisions

| Composant / Component | Commit |
|---|---|
| NovaOS départ / baseline | `3be3464ed5980e6082951abebcefaf5ee665f4c8` |
| NovaKernel départ / baseline | `618f627e28e6b7d5a372501da6679ef14873dd4d` |
| NovaKernel contrôle commun / shared check | `8bd80facf28fac02231852696d9e282e521c697a` |
| NovaKernel processus / process | `03574f56ce8da86211bd931e49cd161d4094265f` |
| NovaOS lecteur / reader | `526b1425701568f4478d27f26f90cf9bbff918ee` |
| NovaKernel intégré / integrated | `6100be4ea2f4ca708a97bd2d76df752effedfefb` |
| NovaOS mesuré / measured | `1c47985da98ab53867a21674dc72bc941a050f88` |
| NovaDrivers | `7929b2b5ab7454f6ccdde8e34993b20811839247` |
| NovaNet | `bf3f5920e43b8e17a1a4924e844ef6739a362742` |

## Vérifier sans démarrer · Offline replay

Depuis cette remise de NovaOS Foundation sur Darwin, le premier bloc vérifie les empreintes, les deux bilans hôtes et les traces invitées. Les archives privées de [3a66b2c6](../v025-titulaire-nvme/README.md) et de [3be3464e](../v025-passe-nvme/README.md) restent séparées. La première sert aussi de référence pour la séquence des commandes. Le code de lecture historique reste inchangé.

From this Foundation NovaOS delivery on Darwin, the first block checks the hashes, both host reports and guest traces. Private archives for the two earlier revisions stay separate. The first provides the reference command sequence. The historical readers remain unchanged.

```zsh
set -eu
set -o pipefail
export PYTHONDONTWRITEBYTECODE=1 GIT_ALLOW_PROTOCOL=file CARGO_NET_OFFLINE=true
archives="$(cd ../../.. && pwd -P)/OS-archives"
a="$archives/v025-superviseur-nvme-1312"
d=novaOS/docs/validation/v025-superviseur-nvme
verifier_archive() {
  (cd "$1"
   echo "$2  MANIFESTE" | shasum -a 256 -c -
   shasum -a 256 -c MANIFESTE >/dev/null)
}
verifier_archive "$archives/v025-titulaire-nvme-1312" 1021af3beb3f0e07b30dbebfebd34e36b2bf2fb763185aa749784fb5f753ae10
verifier_archive "$archives/v025-passe-nvme-1312" 4b6876831947ada4f65e6a436e52a74c38b6b32262532a32aa568c65e2aa0035
verifier_archive "$a" 8bc36f297595a9349936c7c63a09ec01b842754c60c3c5ea6bc5a3d8c7f6b348
for f in verrous-final raccords.sha256 lecteur.sha256;do shasum -a 256 -c "$a/$f";done
(cd ../NovaKernel;shasum -a 256 -c "$a/noyau.sha256")
for isa in arm64 x86_64;do
  /usr/bin/arch "-$isa" /usr/bin/python3 -B "$d/relire.py" "$a" | cmp - "$a/bilan-$isa"
done
git -C ../NovaKernel merge-base --is-ancestor 618f627e28e6b7d5a372501da6679ef14873dd4d 6100be4ea2f4ca708a97bd2d76df752effedfefb
git merge-base --is-ancestor 3be3464ed5980e6082951abebcefaf5ee665f4c8 1c47985da98ab53867a21674dc72bc941a050f88
```

## Construction et essais hôtes · Build and host tests

Pour reproduire, employer un nouveau shell Zsh avec les outils privés déjà qualifiés. Exécuter le troisième bloc à la suite du deuxième dans le même shell. Les deux exécutables Darwin passent par `arch`. Les contrôles Cargo ciblent x86_64-unknown-none. Relire les 40 et 30 verdicts des dossiers existants sans collecte. Les commandes de construction et les essais n’écrivent que dans le répertoire du nouveau lot sous OS-build.

For reproduction, use a fresh Zsh with the existing qualified local tools. Run the third block after the second in the same shell. The Darwin executables run through `arch`. Cargo type checks target x86_64-unknown-none. Reuse the archived sets of 40 and 30 decisions. Build and test output goes into the new campaign directory under OS-build.

```zsh
set -eu
set -o pipefail
umask 077
t="$(cd ../../.. && pwd -P)"
export LOT="superviseur-nvme-reproduction-$$"
export ARCHIVE="$t/OS-build/NovaOS/$LOT/preuves"
export LAB="$t/OS-worktrees/tmp/ovmf-net-outils-20261125/venv12/bin/python"
export LIM="$t/OS-archives/historique-worktrees-20261207/preuves-lancement-generique-elf/selection-privee-v_5rasw6/limine-10.8.5.tar.xz"
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
espace
[[ ! -e "$b" && ! -L "$b" ]]
mkdir -m 700 "$b" "$a" "$b/tmp" "$b/OS-build"
assemble 1c47985da98ab53867a21674dc72bc941a050f88 "$S"
(cd "$S";"$py" -B components/novacoreutils.py check;shasum -a 256 components/*.lock.json >"$a/verrous-final")
cmp "$a/verrous-final" "$t/OS-archives/v025-superviseur-nvme-1312/verrous-final"
cp "$S/components/.novacoreutils.json" "$a/recu.json"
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
unset NOVA_THREAD_PROBE_ELF
for profil in nvme-lab vtd-lab net-q35-lab;do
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
cargo build --release --locked --offline --target x86_64-unknown-none -p novaos --features nvme-lab' > "$a/noyau.log" 2>&1 || { tail -30 "$a/noyau.log";exit 1; }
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
point_hote
rc=0
run "$LAB" -B "$V/titulaire_nvme_q35.py" campagne > "$a/q35.log" 2>&1 || rc=$?
controle;point_hote
tail -27 "$a/q35.log"; test ! -e "$Q/inactif/admission.fd";test -e "$Q/retrait.json"
(( rc == 0 )) || exit "$rc"
mkdir "$a/q35"
for nom in lecture retrait client absent;do
  mkdir "$a/q35/$nom"
  cp "$Q/$nom"/*/{bilan,commande}.json "$a/q35/$nom/"
done
for isa in arm64 x86_64;do
  run /usr/bin/arch "-$isa" /usr/bin/python3 -B novaOS/tests/nvme_emprunt_test.py -v
  run /usr/bin/arch "-$isa" /usr/bin/python3 -B "$V/superviseur_nvme.py" "$a/q35" > "$a/superviseur-$isa"
done
cmp "$a/superviseur-arm64" "$a/superviseur-x86_64"
cat "$a/superviseur-arm64"
controle
```

**FR** — La relecture intégrale du premier bloc porte sur la réception conservée et son produit exact. Pour une nouvelle campagne, garder les reçus, les journaux de sélection et les empreintes des trois CD. Comparer les pièces compressées dans les bilans aux fichiers d'origine et identifier les quatre acteurs dans l’ELF chargé. Vérifier les contrôles par démarrage et le retrait. Avant de retirer les supports jetables et les compilations propres au lot, vérifier les lecteurs UTM, liens entrants, dépendances QCOW dans les deux sens et fichiers externes, processus, consommateurs et empreintes des preuves durables.

**EN** — Full replay in the first block applies to the recorded run and its exact product. For a fresh campaign, keep the receipts, selection logs and three CD hashes. Match compressed evidence to original files and identify all four actors inside the loaded ELF. Verify per-boot controls and release. Before removing the disposable media and build output, check UTM drives, incoming links, QCOW dependencies in both directions, external files, processes, consumers and lasting evidence hashes.

## Preuves vérifiées · Verified evidence

| Pièce / Artifact | SHA-256 |
|---|---|
| `OS-archives/v025-superviseur-nvme-1312/MANIFESTE` · 70 | `8bc36f297595a9349936c7c63a09ec01b842754c60c3c5ea6bc5a3d8c7f6b348` |
| `recu.json` | `74aca989ab1f27a41682ed0e7814ddd7a14b8cb899a1c122f75f7839464a88ab` |
| Noyau lié / Linked kernel | `037cc969c60d0c4ed919ffc317bce067309f74ec6098d0a0499cf05543a6400a` |
| ELF chargé / Loaded ELF | `b76d335af3d1faa42435067f2f14dcd0d726b416d74cb6db622f015d508d03d1` |
| Module partagé / Shared module | `da721dca743287b6f5f77fee2e6ce3d8a6b4ab5b603bea8863dd3066e436020a` |
| `bilan-arm64` et / and `bilan-x86_64` | `5a56ac266f20793c47d044ec7dbfd2b7cca67832a2b0dedb9f9a5b991cd29204` |

**FR** — `entree`, `base-recu.json`, `recu.json`, `filiation`, `verrous` et `verrous-final` rattachent 9 366 puis 9 367 sources aux neuf fournisseurs verrouillés et à NovaOS. Seul NovaKernel change parmi les fournisseurs, deux sources sur 252. La présérie dans une copie isolée compare les six fichiers aux mêmes sources réassemblées depuis Git. Le lecteur rapproche les douze produits hôtes, les lignes du module commun dans `froid.log` et `emprunt.log`, les profils vérifiés et les scénarios Q35. Il n’additionne pas les essais redondants comme des cas distincts.

**EN** — The entry, receipts, commit history and lock records tie 9,366 then 9,367 sources to NovaOS and nine pinned providers. Only NovaKernel changed among providers, two out of 252 sources. The isolated preflight checks six files against the Git assembly. Replay checks twelve host products, the shared module hash in `froid.log` and `emprunt.log`, profile checks and Q35 scenarios. Repeated runs overlap.

| Suite par ISA / Suite per ISA | Réussis / Passed | Ignorés / Ignored | Refus de compilation attendus / Expected compile failures |
|---|---:|---:|---:|
| Emprunt / Borrow | 44 | 2 | 14 |
| Froid / Cold | 20 | 1 | 7 |
| Continuité / Continuity | 1 | 0 | 2 |
| Réservation / Reservation | 62 | 0 | — |
| Coopération / Cooperation | 70 | 2 | — |
| 5U ciblé / Selected 5U | 25 | 0 | — |

**FR** — 222 réussites par ISA Darwin, avec recouvrement entre suites. Les cinq ignorés par ISA exigent les entrées privées des deux acquisitions Dynabook, de R05, des décodeurs et des déclarations DMAR. Les deux acquisitions ont une entrée dans deux suites. Ni nouvelle projection du dossier ni collecte. La régression `constat_emprunte` exige E0506 si la quarantaine intervient pendant l’emprunt. Le témoin complet contrôle les priorités sur sept refus. Sur les 19 cas de domaine par ISA, deux vues courantes sont incomplètes et 17 indisponibles. Le relais ne prépare rien pour ces 19 cas. Le témoin complet séparé conserve ses réussites.

**EN** — 222 passes per Darwin ISA with overlapping suites. The five skips per ISA require private inputs for the two Dynabook acquisitions, R05, decoders and DMAR declarations. Two suites include the acquisition case. No fresh dossier projection or collection. The `constat_emprunte` regression requires E0506 for quarantine during a borrow. A complete fixture checks priority across seven refusals. Of 19 domain cases per ISA, two current views lack evidence and 17 are unavailable. The relay prepares nothing in those 19 cases. The separate complete fixture retains its positive results.

**FR** — Les contrôles de types concernent `ethernet-oem-froid-ram`, `nvme-lab`, `vtd-lab` et `net-q35-lab`. Treize compositions interdites refusées. Registre ABI à 48 sélecteurs, 40 + 30 refus sur dossiers identiques, veto GM107 conservé. Aucun incident bloquant. Les cinq avertissements Cargo du profil NVMe figurent déjà dans la série précédente. Le lecteur de variables affiche un avertissement de dépréciation de `pkg_resources`. Aucun changement d’outil ou de réglage.

**EN** — Type checks cover the four named profiles. Thirteen forbidden compositions rejected. ABI registry at 48 selectors, unchanged 40 + 30 archive refusals and GM107 veto. No blocking incident. The previous NVMe profile already showed the same five Cargo warnings. The variable reader emitted a `pkg_resources` deprecation warning. No tool or setting changed.

**FR** — Sous `q35/`, `entrees.json`, `charge.elf.gz`, `positions.json`, les trois `limine.conf` et les quatre triplets `commande.json`, `controle.json`, `bilan.json` permettent de vérifier le produit, ses acteurs, ses sélections, les variables et les 29 pièces compressées. `retrait.json` constate le retrait de la copie et la libération. Les quatre acteurs sont identiques à ceux de 3a66b2c6. Dans chaque scénario, mêmes lignes de commandes administratives et d’E/S et mêmes paramètres READ. Au total 30 commandes administratives et sept READ, aucun WRITE ni FLUSH. Les lecteurs vérifient 40 mutations nouvelles et 11 historiques sur copies des mesures, ainsi que neuf tests Python par ISA. Les trois anciennes séries avec bail sont rejetées par le nouveau lecteur pour absence des bornes. Le lecteur de leur propre édition les accepte.

**EN** — Under `q35/`, the receipt, compressed ELF, offsets, three boot selections and four sets of command, control and measurement records verify the product, actors, variables and 29 compressed items. The retirement record confirms copy removal and lock release. All four actors match 3a66b2c6. Each case retains the administrative and I/O command lines and READ parameters. In total 30 administrative commands and seven READs, no WRITE or FLUSH. The readers reject 40 new and 11 historical mutations on copies of measurements. Nine Python tests pass per ISA. The new reader rejects all three older lease records for missing boundaries. Their original reader accepts them.

**FR** — Aucun écart PK/KEK/db/dbx. Seules exceptions constatées lors de l’initialisation, `certdb=04000000` et `VendorKeysNv=01`. Aucun autre démarrage. La mémoire reste celle de 3a66b2c6, hors matrice de livraison. BAR0 déjà au-dessus de 4 Gio, aucune nouvelle allocation, aucun mapping, changement de géométrie ou de conversion d’adresse dans le contrôle. Aucun besoin de rejouer 384 Mio, 4/16/32/64/128 Gio, ArmVirt ou un profil réseau pour ce mandat limité à nvme-lab x86_64.

**EN** — PK/KEK/db/dbx unchanged. The only initialization exceptions were `certdb=04000000` and `VendorKeysNv=01`. No additional boots. RAM matches 3a66b2c6, outside the delivery matrix. BAR0 already exceeds 4 GiB. The check adds no allocation, mapping, geometry change or address conversion. The 384 MiB and 4/16/32/64/128 GiB points, ArmVirt and network profiles were outside this x86_64 NVMe-only run.

## Clôture · Closeout

| Dépôt / Repository | Branches locales / Local branches | Références distantes en cache / Cached remote refs | Espaces / Worktrees |
|---|---:|---:|---:|
| NovaOS | 60 | 1 | 17 |
| NovaKernel | 39 | 1 | 6 |
| NovaDrivers | 8 | 1 | 7 |
| NovaNet | 5 | 0 | 4 |

**FR** — Un chantier actif pour ce mandat, trois espaces parallèles réutilisés et laissés propres. Conservation des filiations, suspensions, assemblages protégés et travaux hors périmètre. Comptage GitHub direct non demandé et hors du mandat local. Réexamen après décision de publication et contrôle de restauration. Le lot occupe 3,02 Gio avant nettoyage. Après contrôle des dépendances, retrait des dix supports et ESP de travail et du reste du seul lot. Gain global observé de 2,18 Gio pendant le retrait. Espace disponible au début de la campagne 180,18 Gio, minimum consigné dans les preuves 177,22 Gio et clôture du banc 179,40 Gio. Les variations globales ne sont pas toutes attribuables à ce lot. Archive privée supplémentaire de 4 200 Kio. Aucune image de campagne conservée.

**EN** — One workstream for this mandate. Three parallel worktrees reused and left clean. Local history, suspended tasks, protected assemblies and unrelated work preserved. Direct GitHub counts were outside local scope. Review again after a publication decision and recovery checks. Temporary usage was 3.02 GiB. Dependency checks covered ten working media and ESP files before removing only this campaign directory. Global available space rose 2.18 GiB during removal. Free space was 180.18 GiB at campaign entry, 177.22 GiB at the evidence log minimum and 179.40 GiB at bench close. Other global changes cannot be fully attributed. The private archive grew by 4,200 KiB. No campaign disk image retained.
