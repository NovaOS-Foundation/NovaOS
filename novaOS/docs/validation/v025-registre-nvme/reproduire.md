# Recette et preuves · Reproduction and evidence

13 décembre 2026 · [FR](README.md) · [EN](README.en.md) · [Lecteur de réception / Acceptance reader](relire.py)

## Révisions locales · Local revisions

| Composant / Component | Commit |
|---|---|
| NovaOS départ / baseline | `1d85bfb5a705dc1672c6894861ebc82791d560a7` |
| NovaKernel départ / baseline | `6100be4ea2f4ca708a97bd2d76df752effedfefb` |
| NovaKernel plages PCI / PCI ranges | `7d7fb469030b2619123f573cf316d07fe3f74e47` |
| NovaKernel domaine et bail / domain and lease | `ef1de89f0128cecdf159f3c1ae8398146609e456` |
| NovaOS tests et lecteur / tests and reader | `6fe2db2228eb23f6788a42a23ba76b1d119e8093` |
| NovaKernel intégré / integrated | `93a05b1092f5452310b1ebdb1dc0aea1fb7fd33f` |
| NovaOS mesuré / measured | `1d7cdcde8fb1464b75fb9c54f7e59fc390599c62` |
| NovaDrivers | `7929b2b5ab7454f6ccdde8e34993b20811839247` |
| NovaNet | `bf3f5920e43b8e17a1a4924e844ef6739a362742` |

## Vérifier sans démarrer · Offline replay

Depuis cette remise de NovaOS Foundation sur Darwin, le premier bloc vérifie les empreintes, les deux bilans hôtes et les traces invitées. La référence de comparaison est [1d85bfb5](../v025-superviseur-nvme/README.md). Sa campagne et son lecteur historique restent intacts.

From the Foundation NovaOS delivery on Darwin, the first block checks the recorded hashes, both host reports and guest traces. The separate 1d85bfb5 campaign supplies the command and actor baseline.

```zsh
set -eu
set -o pipefail
export PYTHONDONTWRITEBYTECODE=1 GIT_ALLOW_PROTOCOL=file CARGO_NET_OFFLINE=true
archives="$(cd ../../.. && pwd -P)/OS-archives"
a="$archives/v025-registre-nvme-1312"
d=novaOS/docs/validation/v025-registre-nvme
verifier_archive() {
  (cd "$1"
   echo "$2  MANIFESTE" | shasum -a 256 -c -
   shasum -a 256 -c MANIFESTE >/dev/null)
}
verifier_archive "$archives/v025-superviseur-nvme-1312" 8bc36f297595a9349936c7c63a09ec01b842754c60c3c5ea6bc5a3d8c7f6b348
verifier_archive "$a" 0f49ec4a5df648a9b51bf255af11222755d880a46f059828ece90869b89bdd98
for f in verrous-final raccords.sha256 lecteur.sha256;do shasum -a 256 -c "$a/$f";done
(cd ../NovaKernel;shasum -a 256 -c "$a/noyau.sha256")
for isa in arm64 x86_64;do
  /usr/bin/arch "-$isa" /usr/bin/python3 -B "$d/relire.py" "$a" | cmp - "$a/bilan-$isa"
done
git -C ../NovaKernel merge-base --is-ancestor 6100be4ea2f4ca708a97bd2d76df752effedfefb 93a05b1092f5452310b1ebdb1dc0aea1fb7fd33f
git merge-base --is-ancestor 1d85bfb5a705dc1672c6894861ebc82791d560a7 1d7cdcde8fb1464b75fb9c54f7e59fc390599c62
```

## Construction et essais hôtes · Build and host tests

Pour reproduire, employer un nouveau shell Zsh avec les outils privés déjà qualifiés. Exécuter le troisième bloc à la suite du deuxième dans le même shell. Les deux exécutables Darwin passent par `arch`. Les contrôles Cargo ciblent x86_64-unknown-none. Relire les 40 et 30 verdicts des dossiers existants sans collecte. Les commandes de construction et les essais n’écrivent que dans le répertoire du nouveau lot sous OS-build.

For reproduction, use a fresh Zsh with the existing qualified local tools. Run the third block after the second in the same shell. The Darwin executables run through `arch`. Cargo type checks target x86_64-unknown-none. Reuse the archived sets of 40 and 30 decisions. Build and test output goes into the new campaign directory under OS-build.

```zsh
set -eu
set -o pipefail
umask 077
t="$(cd ../../.. && pwd -P)"
export LOT="registre-nvme-reproduction-$$"
export ARCHIVE="$t/OS-build/NovaOS/$LOT/preuves"
export LAB="$t/OS-worktrees/tmp/ovmf-net-outils-20261125/venv12/bin/python"
export LIM="$t/OS-archives/historique-worktrees-20261207/preuves-lancement-generique-elf/selection-privee-v_5rasw6/limine-10.8.5.tar.xz"
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
espace
[[ ! -e "$b" && ! -L "$b" ]]
mkdir -m 700 "$b" "$a" "$b/tmp" "$b/OS-build"
assemble 1d7cdcde8fb1464b75fb9c54f7e59fc390599c62 "$S"
(cd "$S";"$py" -B components/novacoreutils.py check;shasum -a 256 components/*.lock.json >"$a/verrous-final")
cmp "$a/verrous-final" "$t/OS-archives/v025-registre-nvme-1312/verrous-final"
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
if grep -E 'rust-objcopy|SIGABRT' "$a/types-verif.log";then exit 2;fi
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
cargo build --release --locked --offline --target x86_64-unknown-none -p novaos --features nvme-registre-lab' > "$a/noyau.log" 2>&1 || { tail -30 "$a/noyau.log";exit 1; }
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
  run /usr/bin/arch "-$isa" /usr/bin/python3 -B "$V/registre_nvme.py" "$a/q35" > "$a/registre-$isa"
  run /usr/bin/arch "-$isa" /usr/bin/python3 -B "$V/superviseur_nvme.py" "$a/q35" > "$a/superviseur-$isa"
done
cmp "$a/superviseur-arm64" "$a/superviseur-x86_64"
cmp "$a/registre-arm64" "$a/registre-x86_64"
cat "$a/registre-arm64"
controle
```

**FR** — La relecture intégrale du premier bloc porte sur la réception conservée et son produit exact. Pour une nouvelle campagne, garder les reçus, les journaux de sélection et les empreintes des trois CD. Comparer les pièces compressées dans les bilans aux fichiers d'origine et identifier les quatre acteurs dans l’ELF chargé. Vérifier les contrôles par démarrage et le retrait. Avant de retirer les supports jetables et les compilations propres au lot, vérifier les lecteurs UTM, liens entrants, dépendances QCOW dans les deux sens et fichiers externes, processus, consommateurs et empreintes des preuves durables.

**EN** — Full replay in the first block applies to the recorded run and its exact product. For a fresh campaign, keep the receipts, selection logs and three CD hashes. Match compressed evidence to original files and identify all four actors inside the loaded ELF. Verify per-boot controls and release. Before removing the disposable media and build output, check UTM drives, incoming links, QCOW dependencies in both directions, external files, processes, consumers and lasting evidence hashes.

## Preuves vérifiées · Verified evidence

| Pièce / Artifact | SHA-256 |
|---|---|
| `OS-archives/v025-registre-nvme-1312/MANIFESTE` · 77 | `0f49ec4a5df648a9b51bf255af11222755d880a46f059828ece90869b89bdd98` |
| `recu.json` | `a0eab0ec261c0231db7ba8946b750f0747051e5f09e50c237f527edd5e48e2e5` |
| Noyau lié / Linked kernel | `acbd41dc3e8b9c82ad3eaef44627b56a6f127f6df0e9b0ca01a7354a32a9145f` |
| ELF chargé / Loaded ELF | `f865558f72171875b9067570c543ea7d6949d20af0f14569d7f694e2447e9bd7` |
| `bilan-arm64` et / and `bilan-x86_64` | `9ac5fa7e384dc04068938d250f7ae5d0cfba39ab8aed0a76fd3237525285f2bc` |

Les neuf verrous et les deux reçus relient les sources au produit. Cinq sources modifiées sur les 252 de NovaKernel. Les huit autres verrous sont inchangés. La présérie compare onze fichiers de l’assemblage provisoire à l’assemblage Git. La relecture vérifie aussi les empreintes des quatorze produits hôtes et les refus attendus.

Nine locks and two receipts tie the sources to the product. Five of NovaKernel’s 252 files changed. The other eight locks are unchanged. The preflight compares eleven provisional files with the Git assembly. Replay also checks the fourteen host product hashes and the expected refusals.

| Suite par ISA Darwin / Suite per Darwin ISA | Réussis / Passed | Ignorés / Ignored | Refus de compilation attendus / Expected compile failures |
|---|---:|---:|---:|
| Registre / Registry | 53 | 2 | 15 |
| Emprunt historique / Historical borrow | 44 | 2 | 14 |
| Inventaire PCI dans les deux profils / PCI in both profiles | 2 × 18 | 0 | — |
| Froid / Cold | 20 | 1 | 7 |
| Continuité / Continuity | 1 | 0 | 2 |
| Réservation / Reservation | 62 | 0 | — |
| Coopération / Cooperation | 70 | 2 | — |
| 5U ciblé / Selected 5U | 25 | 0 | — |

**FR** — 311 exécutions réussies par ISA avec recouvrement, hors présérie. Les sept exclusions par ISA correspondent à des entrées privées requises pour les acquisitions Dynabook, R05, les décodeurs et les déclarations DMAR. Les 18 témoins d’inventaire par profil comprennent les refus EDU et les deux espaces d’adressage. Les 15 contre-épreuves de typage du nouveau profil incluent `registre_emprunte`, refus E0502 lors d’une tentative de modification sous emprunt. Sur les 19 cas de domaine par ISA, 17 vues indisponibles, deux incomplètes, zéro préparation Ethernet. Le témoin complet séparé conserve ses réussites.

**EN** — 311 successful executions per ISA with overlap, excluding preflight. The seven skips per ISA require private Dynabook acquisition, R05, decoder and DMAR inputs. The 18 inventory tests per profile include EDU refusals and both address spaces. The 15 negative compile tests in the private profile include E0502 when attempting to mutate a borrowed registry. Of the 19 domain cases per ISA, 17 views were unavailable and two were incomplete. None prepared Ethernet. The separate complete fixture retained its successes.

**FR** — Typage x86_64-unknown-none de `nvme-registre-lab`, `nvme-lab`, `vtd-lab`, `net-q35-lab` et `ethernet-oem-froid-ram`. Les constructions interdites ont été refusées dans dix cas du nouveau profil et treize du profil froid. Registre ABI à 48 sélecteurs. Les 40 + 30 refus sur dossiers concordent à l’octet près avec la réception précédente. Veto GM107 maintenu.

**EN** — The five profiles above passed x86_64-unknown-none type checks. Ten incompatible builds of the private profile and thirteen of the cold profile were rejected. The ABI registry retained its 48 selectors. All 40 + 30 archived software refusals match the previous run byte for byte. The GM107 veto is intact.

**FR** — La série `q35/` conserve l’ELF chargé compressé, les positions des quatre acteurs, les sélections et les commandes de démarrage, les bilans et les contrôles du magasin. Les 29 pièces compressées dans les bilans ont été rapprochées des fichiers de départ. Le lecteur compare les lignes de commandes administratives et de lecture, les LBA, longueurs, empreintes attendues et les livraisons. Il refuse les trois séries historiques avec bail dépourvues des nouvelles observations. Sur chaque ISA, 24 mutations propres au registre, 40 du superviseur et 11 des mesures recalculées sont rejetées. Neuf tests du lecteur historique passent également. Les altérations concernent des copies en mémoire.

**EN** — The `q35/` directory holds the compressed loaded ELF, locations of all four actors, boot selections, command lines, results and variable-store checks. All 29 compressed items in the reports matched their source files. Replay checks administrative commands and reads, LBAs, lengths, expected hashes and deliveries. The new reader rejects the three earlier runs with leases and no registry observations. Each ISA rejected 24 registry mutations, 40 supervisor mutations and 11 rehashed measurement mutations. Nine legacy reader tests also passed. All changes used in-memory copies.

## Clôture · Close-out

Aucun échec de réception. La lecture des processus limitée dans le bac à sable a été refaite avec l’autorisation requise. Les cinq avertissements Cargo du profil historique NVMe se retrouvent à l’identique dans la sélection privée. Le lecteur de variables indique la dépréciation de `pkg_resources`. Aucun changement d’outil. Les originaux et PK, KEK, db, dbx concordent aux deux bornes de chaque démarrage. La copie inactive unique est retirée, le verrou libéré et aucun QEMU ne reste actif.

No acceptance failure. The sandbox restricted one process check, which succeeded with the required permission. The same five Cargo warnings appeared in the historical and private NVMe profiles. The variable reader emitted a `pkg_resources` deprecation warning. No tool change. The original files and PK, KEK, db and dbx matched before and after each boot. The single inactive copy was removed, the lock released and no QEMU remained active.

| Dépôt / Repository | Branches locales / Local branches | Références distantes en cache / Cached remote refs | Worktrees |
|---|---:|---:|---:|
| NovaOS | 61 | 1 | 17 |
| NovaKernel | 41 | 1 | 6 |
| NovaDrivers | 8 | 1 | 7 |
| NovaNet | 5 | 0 | 4 |

Un chantier avec trois espaces de travail parallèles réutilisés et laissés propres. Les références locales conservent les filiations, les travaux suspendus et les contributions avant reprise contrôlée. Les autres chantiers et les assemblages protégés restent hors périmètre. Comptage GitHub direct non effectué, aucun contact extérieur. Réexamen des espaces après décision de publication et contrôle de restauration. L’inventaire a vérifié 9 371 puis 9 373 fichiers d’assemblage, dix supports ou ESP de travail et les dépendances dans le périmètre autorisé. Seul `OS-build/NovaOS/registre-nvme-1312` a été retiré, soit 3,09 Gio mesurés par `du`. Hausse globale observée pendant ce retrait de 2,22 Gio. Mesures `df -k` de 179,36 Gio au début, minimum consigné de 176,68 Gio, puis 178,93 Gio à la clôture du banc. Les variations globales ne sont pas toutes attribuables au lot. Croissance des preuves privées de 4 180 Kio. Aucune image disque conservée pour cette campagne.

One workstream used three existing parallel worktrees, all left clean. Local references preserve history, suspended tasks and original contributions. Other projects and protected assemblies were excluded. Direct GitHub counts were not collected. Review after a publication decision and recovery checks. The audit verified 9,371 then 9,373 assembly files, ten media or ESP files and dependencies within scope. The 3.09 GiB temporary directory named above was the only one removed. Global free space increased by 2.22 GiB during removal. Free space was 179.36 GiB at entry, 176.68 GiB at the logged minimum and 178.93 GiB at bench close. Other changes cannot be fully attributed. The private evidence archive grew by 4,180 KiB. No disk image from this campaign was retained.
