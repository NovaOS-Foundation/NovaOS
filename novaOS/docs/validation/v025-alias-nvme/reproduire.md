# Recette et preuves · Reproduction and evidence

13 décembre 2026 · [FR](README.md) · [EN](README.en.md) · [Lecteur de réception / Acceptance reader](relire.py)

## Révisions locales · Local revisions

| Composant / Component | Commit |
|---|---|
| NovaOS départ / baseline | `1472aee63cffc56608323df45d61915047ba1d5b` |
| NovaKernel départ / baseline | `93a05b1092f5452310b1ebdb1dc0aea1fb7fd33f` |
| NovaKernel plages PCI / PCI ranges | `4266206b84bfb92c3c93a416c034c43378549b13` |
| NovaKernel domaine et bail / domain and lease | `6eb600a211778e3c6648289e498875f0b3cbc2df` |
| NovaOS tests et lecteur / tests and reader | `cb05001e8f42146b0e8f1cb272968541b3d1d4d5` |
| NovaKernel intégré / integrated | `45604b28220d68dc242eaf71eca787180ed47b29` |
| NovaOS mesuré / measured | `5b8d29125c1bd51ced90098466c41e4d9ec31c86` |
| NovaDrivers | `7929b2b5ab7454f6ccdde8e34993b20811839247` |
| NovaNet | `bf3f5920e43b8e17a1a4924e844ef6739a362742` |

## Vérifier sans démarrer · Offline replay

Depuis cette remise de NovaOS Foundation sur Darwin, le premier bloc vérifie les empreintes, les deux bilans hôtes et les traces invitées. La référence de comparaison est [78688864](../v025-registre-nvme/README.md). Sa campagne et son lecteur historique restent intacts.

From the Foundation NovaOS delivery on Darwin, the first block checks the recorded hashes, both host reports and guest traces. The separate 78688864 campaign supplies the command and actor baseline.

```zsh
set -eu
set -o pipefail
export PYTHONDONTWRITEBYTECODE=1 GIT_ALLOW_PROTOCOL=file CARGO_NET_OFFLINE=true
archives="$(cd ../../.. && pwd -P)/OS-archives"
a="$archives/v025-alias-nvme-1312"
d=novaOS/docs/validation/v025-alias-nvme
verifier_archive() {
  (cd "$1"
   echo "$2  MANIFESTE" | shasum -a 256 -c -
   shasum -a 256 -c MANIFESTE >/dev/null)
}
verifier_archive "$archives/v025-registre-nvme-1312" 0f49ec4a5df648a9b51bf255af11222755d880a46f059828ece90869b89bdd98
verifier_archive "$a" e7a87260614af0e816a76b71c844d79f788ed5da19c142860e4dc575003001c7
for f in verrous-final raccords.sha256 lecteur.sha256;do shasum -a 256 -c "$a/$f";done
(cd ../NovaKernel;shasum -a 256 -c "$a/noyau.sha256")
for isa in arm64 x86_64;do
  /usr/bin/arch "-$isa" /usr/bin/python3 -B "$d/relire.py" "$a" | cmp - "$a/bilan-$isa"
done
git -C ../NovaKernel merge-base --is-ancestor 93a05b1092f5452310b1ebdb1dc0aea1fb7fd33f 45604b28220d68dc242eaf71eca787180ed47b29
git merge-base --is-ancestor 1472aee63cffc56608323df45d61915047ba1d5b 5b8d29125c1bd51ced90098466c41e4d9ec31c86
```

## Construction et essais hôtes · Build and host tests

Pour reproduire, employer un nouveau shell Zsh avec les outils privés déjà qualifiés. Exécuter le troisième bloc à la suite du deuxième dans le même shell. Les deux exécutables Darwin passent par `arch`. Les contrôles Cargo ciblent x86_64-unknown-none. Relire les 40 et 30 verdicts des dossiers existants sans collecte. Les commandes de construction et les essais n’écrivent que dans le répertoire du nouveau lot sous OS-build.

For reproduction, use a fresh Zsh with the existing qualified local tools. Run the third block after the second in the same shell. The Darwin executables run through `arch`. Cargo type checks target x86_64-unknown-none. Reuse the archived sets of 40 and 30 decisions. Build and test output goes into the new campaign directory under OS-build.

```zsh
set -eu
set -o pipefail
umask 077
t="$(cd ../../.. && pwd -P)"
export LOT="alias-nvme-reproduction-$$"
export ARCHIVE="$t/OS-build/NovaOS/$LOT/preuves"
export LAB="$t/OS-worktrees/tmp/ovmf-net-outils-20261125/venv12/bin/python"
export LIM="$t/OS-archives/historique-worktrees-20261207/preuves-lancement-generique-elf/selection-privee-v_5rasw6/limine-10.8.5.tar.xz"
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
espace
[[ ! -e "$b" && ! -L "$b" ]]
mkdir -m 700 "$b" "$a" "$b/tmp" "$b/OS-build"
assemble 5b8d29125c1bd51ced90098466c41e4d9ec31c86 "$S"
(cd "$S";"$py" -B components/novacoreutils.py check;shasum -a 256 components/*.lock.json >"$a/verrous-final")
cmp "$a/verrous-final" "$t/OS-archives/v025-alias-nvme-1312/verrous-final"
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
git diff --exit-code 6b938cf6a6ec2e390bcf92b182fd14b79304c66f HEAD -- "$V/titulaire_nvme_q35.py" novaOS/tests/nvme_{emprunt,qemu,emprunt_test}.py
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
  run /usr/bin/arch "-$isa" /usr/bin/python3 -B "$V/alias_nvme.py" "$a/q35" > "$a/alias-$isa"
  run /usr/bin/arch "-$isa" /usr/bin/python3 -B "$V/registre_nvme.py" "$a/q35" > "$a/registre-$isa"
  run /usr/bin/arch "-$isa" /usr/bin/python3 -B "$V/superviseur_nvme.py" "$a/q35" > "$a/superviseur-$isa"
done
cmp "$a/superviseur-arm64" "$a/superviseur-x86_64"
cmp "$a/registre-arm64" "$a/registre-x86_64"
cmp "$a/alias-arm64" "$a/alias-x86_64"
cat "$a/alias-arm64"
controle
```

**FR** — La relecture intégrale du premier bloc porte sur la réception conservée et son produit exact. Pour une nouvelle campagne, garder les reçus, les journaux de sélection et les empreintes des trois CD. Comparer les pièces compressées dans les bilans aux fichiers d'origine et identifier les quatre acteurs dans l’ELF chargé. Vérifier les contrôles par démarrage et le retrait. Avant de retirer les supports jetables et les compilations propres au lot, vérifier les lecteurs UTM, liens entrants, dépendances QCOW dans les deux sens et fichiers externes, processus, consommateurs et empreintes des preuves durables.

**EN** — Full replay in the first block applies to the recorded run and its exact product. For a fresh campaign, keep the receipts, selection logs and three CD hashes. Match compressed evidence to original files and identify all four actors inside the loaded ELF. Verify per-boot controls and release. Before removing the disposable media and build output, check UTM drives, incoming links, QCOW dependencies in both directions, external files, processes, consumers and lasting evidence hashes.

## Preuves vérifiées · Verified evidence

| Pièce / Artifact | SHA-256 |
|---|---|
| `OS-archives/v025-alias-nvme-1312/MANIFESTE` · 80 | `e7a87260614af0e816a76b71c844d79f788ed5da19c142860e4dc575003001c7` |
| `recu.json` | `41cffd33cf565cdd5ae871425977d23253e9942ab7d0fd6d62a1d2326807952b` |
| Noyau lié / Linked kernel | `f14fe11c88179b1fa2db98569ceb5138389b572c1e9acdac294ea38af2162634` |
| ELF chargé / Loaded ELF | `d015012f4dd6095b2959912c4309cd660eec1bd56ae9db4a3fa6e4e50e0ff9ff` |
| `bilan-arm64` et / and `bilan-x86_64` | `4721fdfafe2793bae7d05ed1a811f603925291c6561bc62ea58da0a74f709103` |

Les neuf verrous et les deux reçus relient les sources au produit. Trois sources modifiées sur les 252 de NovaKernel. Les huit autres verrous sont inchangés. La présérie compare neuf fichiers de l’assemblage provisoire à l’assemblage Git. La relecture vérifie aussi les empreintes des seize produits hôtes et les refus attendus.

Nine locks and two receipts tie the sources to the product. Three of NovaKernel’s 252 files changed. The other eight locks are unchanged. The preflight compares nine provisional files with the Git assembly. Replay also checks the sixteen host product hashes and the expected refusals.

| Suite par ISA Darwin / Suite per Darwin ISA | Réussis / Passed | Ignorés / Ignored | Refus de compilation attendus / Expected compile failures |
|---|---:|---:|---:|
| Alias CPU / CPU mappings | 70 | 2 | 16 |
| Registre / Registry | 53 | 2 | 15 |
| Emprunt historique / Historical borrow | 44 | 2 | 14 |
| Inventaire PCI dans les deux profils / PCI in both profiles | 2 × 18 | 0 | — |
| Froid / Cold | 20 | 1 | 7 |
| Continuité / Continuity | 1 | 0 | 2 |
| Réservation / Reservation | 62 | 0 | — |
| Coopération / Cooperation | 70 | 2 | — |
| 5U ciblé / Selected 5U | 25 | 0 | — |

**FR** — 381 exécutions réussies par ISA avec recouvrement, hors présérie. Les neuf exclusions par ISA correspondent à des entrées privées requises pour les acquisitions Dynabook, R05, les décodeurs et les déclarations DMAR. Les 18 témoins d’inventaire par profil comprennent les refus EDU et les deux espaces d’adressage. Les 16 contre-épreuves de typage du profil privé incluent `cle_alias_double`, refus E0382 de réemploi d’une clé déplacée, et `registre_emprunte`, refus E0502 lors d’une tentative de modification sous emprunt. Sur les 19 cas de domaine par ISA, 17 vues indisponibles, deux incomplètes, zéro préparation Ethernet. Le témoin complet séparé conserve ses réussites.

**EN** — 381 successful executions per ISA with overlap, excluding preflight. The nine skips per ISA require private Dynabook acquisition, R05, decoder and DMAR inputs. The 18 inventory tests per profile include EDU refusals and both address spaces. The 16 negative compile tests in the private profile include E0382 when reusing a moved key and E0502 when attempting to mutate a borrowed registry. Of the 19 domain cases per ISA, 17 views were unavailable and two were incomplete. None prepared Ethernet. The separate complete fixture retained its successes.

**FR** — Typage x86_64-unknown-none de `nvme-registre-lab`, `nvme-lab`, `vtd-lab`, `net-q35-lab` et `ethernet-oem-froid-ram`. Les constructions interdites ont été refusées dans dix cas du nouveau profil et treize du profil froid. Registre ABI à 48 sélecteurs. Les 40 + 30 refus sur dossiers concordent à l’octet près avec la réception précédente. Veto GM107 maintenu.

**EN** — The five profiles above passed x86_64-unknown-none type checks. Ten incompatible builds of the private profile and thirteen of the cold profile were rejected. The ABI registry retained its 48 selectors. All 40 + 30 archived software refusals match the previous run byte for byte. The GM107 veto is intact.

**FR** — La série `q35/` conserve l’ELF chargé compressé, les positions des quatre acteurs, les sélections et commandes de démarrage, les bilans et les contrôles du magasin. Les 29 pièces compressées dans les bilans ont été rapprochées des fichiers de départ. Le lecteur compare les lignes de commandes administratives et de lecture, les LBA, longueurs, empreintes attendues et les livraisons. Il refuse les trois séries historiques avec bail dépourvues des observations d’alias. Sur chaque ISA, 33 mutations des alias, 24 du registre, 40 du superviseur et 11 des mesures recalculées sont rejetées. Neuf tests du lecteur historique passent également. Les altérations concernent des copies en mémoire.

**EN** — The `q35/` directory holds the compressed loaded ELF, locations of all four actors, boot selections, command lines, results and variable-store checks. All 29 compressed items in the reports matched their source files. Replay checks administrative commands and reads, LBAs, lengths, expected hashes and deliveries. The new reader rejects the three earlier runs with leases and no mapping observations. Each ISA rejected 33 mapping mutations, 24 registry mutations, 40 supervisor mutations and 11 rehashed measurement mutations. Nine legacy reader tests also passed. All changes used in-memory copies.

## Clôture · Close-out

Les quatre modes historiques imposent la géométrie mémoire de 256 Mio. La matrice de 384 Mio à 128 Gio, les autres menus, ArmVirt, l’activation Ethernet et les pièces de plateforme privées ne font pas partie de cette sélection. Aucun exercice d’EFI réel. L’émission de la clé utilise un compteur local de 64 bits sans recyclage, avec refus explicite à épuisement. Les deux reçus par BAR correspondent aux deux pages du modèle, avec un coût constant et sans nouvelle allocation sous mapping.

The four authorized modes fix guest memory at 256 MiB. The 384 MiB to 128 GiB matrix, other menus, ArmVirt, Ethernet activation and private platform fixtures are outside this run. No physical EFI was exercised. A local 64-bit counter issues keys without recycling and refuses on exhaustion. The two insertion records match the model’s two mapped pages. Space is constant and no extra allocation occurs during mapping.

Aucun échec de réception. Les cinq avertissements Cargo du profil historique NVMe se retrouvent dans la sélection privée. Le lecteur de variables indique la dépréciation de `pkg_resources`. Une prélecture à sec dans le bac à sable a signalé un avertissement Darwin de répertoire temporaire, sans écriture de preuve. Les deux relectures consignées sont identiques. Les originaux et PK, KEK, db, dbx concordent aux deux bornes de chaque démarrage. La copie inactive unique est retirée, le verrou libéré et aucun QEMU ne reste actif.

No acceptance failure. The same five Cargo warnings appeared in the historical and private NVMe profiles. The variable reader emitted a `pkg_resources` deprecation warning. A sandbox dry run printed a Darwin temporary directory warning without writing evidence. Both recorded replays agree. The original files and PK, KEK, db and dbx matched before and after each boot. The single inactive copy was removed, the lock released and no QEMU remained active.

| Dépôt / Repository | Branches locales / Local branches | Références distantes en cache / Cached remote refs | Worktrees |
|---|---:|---:|---:|
| NovaOS | 62 | 1 | 17 |
| NovaKernel | 43 | 1 | 6 |
| NovaDrivers | 8 | 1 | 7 |
| NovaNet | 5 | 0 | 4 |

Un chantier avec trois espaces de travail parallèles réutilisés et laissés propres. Les références locales conservent les filiations, les travaux suspendus et les contributions avant reprise contrôlée. Les autres chantiers et les assemblages protégés restent hors périmètre. Comptage GitHub direct non effectué, aucun contact extérieur. Réexamen des espaces après décision de publication et contrôle de restauration. L’inventaire a vérifié 9 377 puis 9 379 fichiers d’assemblage, dix supports ou ESP de travail et les dépendances dans le périmètre autorisé. Aucun lien entrant trouvé dans les recettes et configurations examinées jusqu’à 1 Mio, ni dépendance QCOW ou UTM identifiée. Seul `OS-build/NovaOS/alias-nvme-1312` a été retiré, soit 3,11 Gio mesurés par `du`. Hausse globale de 2,26 Gio libres pendant le retrait. Le journal `df -k` relève 178,92 Gio au début, un minimum de 176,25 Gio et 178,52 Gio à la clôture du banc. Une lecture intermédiaire en console indique 176,24 Gio. La variation globale ne se déduit pas de la seule activité du lot. Preuves privées ajoutées de 4 324 Kio, sans image disque.

One workstream used three existing parallel worktrees, all left clean. Local references preserve history, suspended work and individual contributions. Other projects and protected assemblies remain out of scope. No external query was made to count current GitHub branches. Review retained worktrees after a publication decision and restoration checks. The audit verified 9,377 baseline and 9,379 candidate files, ten working media or ESP files and dependencies within scope. It found no incoming references in the recipes and configurations examined up to 1 MiB, and no QCOW or UTM dependency. Only `OS-build/NovaOS/alias-nvme-1312` was removed, totaling 3.11 GiB according to `du`. Global available space grew by 2.26 GiB during removal. The `df -k` log shows 178.92 GiB available initially, a minimum of 176.25 GiB and 178.52 GiB at bench close. An interim console reading showed 176.24 GiB. Global changes cannot be attributed solely to this work. New private evidence totals 4,324 KiB, with no disk images.
