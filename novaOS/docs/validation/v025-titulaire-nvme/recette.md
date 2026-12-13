# Recette et preuves · Reproduction and evidence

13 décembre 2026 · [Décision](README.md) · [Decision](README.en.md)

## Révisions locales · Local revisions

| Composant / Component | Référence / Revision |
|---|---|
| NovaOS départ / baseline | `6f6e164099dd3b8a778d8d1f422413d6b064a8e3` |
| NovaOS hôtes / host | `5078ce2b9fcbd0ae00d305263a87970b677c3df7` |
| NovaOS Q35 / guest | `1679e1cc57e8ee8afa775457ac1d91ba5c148502` |
| NovaKernel départ / baseline | `ef70e4e4ce7614cf43fd6e49e8433cf14bc1a556` |
| NovaKernel agent provenance / origin agent | `09887e7237fe83880339aad1e4fb507461b4e3ac` |
| NovaKernel agent durée / lifetime agent | `90dd4731b2b7b249adb3685f11862e8f063ddd5f` |
| NovaOS agent réception / acceptance agent | `a8a27a71ce3ca1aee8a3419fd9972d2c9353170b` |
| NovaKernel intégré / integrated | `9abc9382443319f1e8ba5dac765bf50184740447` |
| NovaDrivers | `7929b2b5ab7454f6ccdde8e34993b20811839247` |
| NovaNet | `bf3f5920e43b8e17a1a4924e844ef6739a362742` |

Branche `codex/ethernet-pcie-v025`. Trois agents en parallèle dans trois espaces existants. Reprise des différences après vérification des parents et comparaison des fichiers. Les neuf verrous sont vérifiés. Seul NovaKernel change, quatre sources sur 252. Les assemblages d’entrée, de réception hôte et de réception invitée comptent respectivement 9 333, 9 336 et 9 336 fichiers de source vérifiés.

Three agents ran concurrently in existing worktrees. Parent commits and files were checked before local integration. All nine locks were checked. Only NovaKernel changed, with four of 252 sources updated. The entry, host and guest assemblies contain 9,333, 9,336 and 9,336 verified source files respectively.

## Relecture locale · Local replay

Dans la remise Foundation NovaOS sur le banc Darwin. Vérifier les 73 entrées du manifeste privé avant la relecture. Le lecteur ne lance aucune VM. Les noms de chemins privés restent locaux.

From the delivered Foundation NovaOS checkout on the Darwin host, check all 73 private manifest entries before replay. The reader runs offline without a VM. Keep private paths and evidence local.

```zsh
set -eu
set -o pipefail
export PYTHONDONTWRITEBYTECODE=1 GIT_ALLOW_PROTOCOL=file CARGO_NET_OFFLINE=true
archive="$(cd ../../.. && pwd -P)/OS-archives/v025-titulaire-nvme-1312"
dossier=novaOS/docs/validation/v025-titulaire-nvme
(cd "$archive"
 echo '1021af3beb3f0e07b30dbebfebd34e36b2bf2fb763185aa749784fb5f753ae10  MANIFESTE' | shasum -a 256 -c -
 shasum -a 256 -c MANIFESTE >/dev/null)
shasum -a 256 -c "$archive/verrous-final"
shasum -a 256 -c "$archive/raccords.sha256"
(cd ../NovaKernel && shasum -a 256 -c "$archive/noyau.sha256")
for isa in arm64 x86_64; do
  /usr/bin/arch "-$isa" /usr/bin/python3 -B "$dossier/relire.py" "$archive" | cmp - "$archive/bilan-$isa"
done
git -C ../NovaKernel merge-base --is-ancestor ef70e4e4ce7614cf43fd6e49e8433cf14bc1a556 9abc9382443319f1e8ba5dac765bf50184740447
git merge-base --is-ancestor 6f6e164099dd3b8a778d8d1f422413d6b064a8e3 1679e1cc57e8ee8afa775457ac1d91ba5c148502
```

## Contrôles sur hôte · Host checks

**FR** — La réception hôte utilise `5078ce2b`. Les scripts Python appellent les exécutables Rust ARM64 natifs puis x86_64 sous Rosetta. Le contrôle des types cible x86_64-unknown-none. Les rapports optiques sont seulement relus. Maintenir 30 Gio libres et conserver les preuves utiles avant de nettoyer les répertoires propres à cette reproduction.

**EN** — Host acceptance uses `5078ce2b`. The Python harnesses run native ARM64 and Rosetta x86_64 Rust executables. Type checks target x86_64-unknown-none. Existing optical reports are read offline. Reserve 30 GiB free and preserve useful evidence before cleaning only this reproduction’s temporary directories.

```zsh
set -eu
set -o pipefail
umask 077
t="$(cd ../../.. && pwd -P)"
export LOT="titulaire-nvme-relecture-$$" ARCHIVE="$t/OS-build/NovaOS/titulaire-nvme-relecture-$$/preuves"
export LAB="$t/OS-worktrees/tmp/ovmf-net-outils-20261125/venv12/bin/python"
export LIM="$t/OS-archives/historique-worktrees-20261207/preuves-lancement-generique-elf/selection-privee-v_5rasw6/limine-10.8.5.tar.xz"
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
espace
[[ ! -e "$b" && ! -L "$b" ]]
mkdir -p "$a" "$b/tmp" "$CARGO_TARGET_DIR"
assemble 5078ce2b9fcbd0ae00d305263a87970b677c3df7 "$S"
(cd "$S" && "$py" -B components/novacoreutils.py check)
for isa in arm64 x86_64; do
  run /usr/bin/arch "-$isa" /usr/bin/python3 -B novaOS/tests/nvme_emprunt_test.py -v
done
run "$py" -B "$V/remise_fermee.py" "$b/OS-build/emprunt" --emprunt-nvme
run "$py" -B "$V/remise_fermee.py" "$b/OS-build/froid" --prise-froide
run "$py" -B "$V/remise_fermee.py" "$b/OS-build/continuite"
run "$py" -B "$V/reservation.py" "$b/OS-build/reservation"
run "$py" -B "$F/hotes.py" "$b/OS-build/host"
rapports="$t/OS-archives/v025-courtier-passif/physique/rapports"
run "$py" -B "$F/trajets.py" "$rapports" "$b/OS-build/host"
(cd "$S" && PATH=/usr/bin:$PATH "$py" -B components/check_sdk_registry.py "$O")
rep="$t/OS-archives/v025-agents-1213"
(cd "$rep"
 echo 'dc9b5f72c07c3b5564f20addc9778b8ad388296327e03ae12258b885510392d7  MANIFESTE' | shasum -a 256 -c -
 grep '  elf-2/acteur.elf$' MANIFESTE | shasum -a 256 -c -)
(
 export NOVA_THREAD_PROBE_ELF="$rep/elf-2/acteur.elf"
 export CARGO_TARGET_DIR="$b/OS-build/cargo-verif"
 export DYLD_FALLBACK_LIBRARY_PATH="$("$RUSTC" --print sysroot)/lib"
 run cargo check --release --locked --offline --target x86_64-unknown-none --manifest-path novaOS/Cargo.toml -p novaos --features ethernet-oem-froid-ram
 run "$py" -B "$V/test_exclusions_remise.py" --froid
 unset NOVA_THREAD_PROBE_ELF
 for profil in vtd-lab net-q35-lab; do
   espace
   run cargo check --release --locked --offline --target x86_64-unknown-none --manifest-path novaOS/Cargo.toml -p novaos --features "$profil"
 done
)
(cd "$b" && shasum -a 256 OS-build/{froid,emprunt,continuite,reservation}/{aarch64,x86_64} OS-build/host/{aarch64,x86_64}/validation)
espace
```

## Q35 x86_64 · nvme-lab

**FR** — Dans un shell neuf à la racine du dépôt Foundation NovaOS, avec les outils locaux déjà qualifiés. Le second assemblage reprend les mêmes sources NovaKernel. La seule différence de source entre les deux candidats NovaOS porte sur le préparateur du reçu. Le contrôle des quatre acteurs s’applique au noyau dépouillé réellement copié dans chaque CD. Isoler la copie de variables sous le verrou du projet. Les disques RAW sont générés par cellule et ouverts en lecture seule. La cellule `absent` ne rattache aucun espace de noms NVMe.

**EN** — Start in a fresh shell in Foundation NovaOS with the existing qualified local tools. The second assembly uses the same kernel sources. Only the receipt builder changed between NovaOS candidates. The four actors are checked inside the stripped kernel copied to every CD. Use the project lock and a single private variable store. A fresh RAW file is generated per cell and attached read-only. The `absent` cell has no NVMe namespace.

```zsh
set -eu
set -o pipefail
umask 077
t="$(cd ../../.. && pwd -P)"
export LOT="titulaire-nvme-invite-$$" ARCHIVE="$t/OS-build/NovaOS/titulaire-nvme-invite-$$/preuves"
export LAB="$t/OS-worktrees/tmp/ovmf-net-outils-20261125/venv12/bin/python"
export LIM="$t/OS-archives/historique-worktrees-20261207/preuves-lancement-generique-elf/selection-privee-v_5rasw6/limine-10.8.5.tar.xz"
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
espace
[[ ! -e "$b" && ! -L "$b" ]]
mkdir -p "$a" "$b/tmp" "$b/OS-build"
controle
assemble 1679e1cc57e8ee8afa775457ac1d91ba5c148502 "$S"
(cd "$S" && "$py" -B components/novacoreutils.py check)
run sh -ec 'cd novaOS
export DYLD_FALLBACK_LIBRARY_PATH="$("$RUSTC" --print sysroot)/lib"
cargo build --release --locked --offline --target x86_64-unknown-none -p novaos --features nvme-lab' > "$a/noyau.log" 2>&1
if grep -E 'SIGABRT|rust-objcopy|^error' "$a/noyau.log";then exit 2;fi
controle
mkdir -m 700 "$Q"
run sh "$V/chargeur.sh" "$LIM" "$Q/limine" > "$a/limine.log" 2>&1
controle
run "$LAB" -B "$V/titulaire_nvme_q35.py" preparer > "$a/cd.log" 2>&1
cat "$Q/entrees.json"
"$LAB" -B "$S/$V/confinement_local.py"
controle
rc=0
run "$LAB" -B "$V/titulaire_nvme_q35.py" campagne > "$a/q35.log" 2>&1 || rc=$?
controle
[[ ! -e "$Q/inactif/admission.fd" && -e "$Q/retrait.json" ]]
(( rc == 0 )) || exit "$rc"
for isa in arm64 x86_64;do
  run /usr/bin/arch "-$isa" /usr/bin/python3 -B novaOS/tests/nvme_emprunt_test.py -v
  run /usr/bin/arch "-$isa" /usr/bin/python3 -B novaOS/tests/nvme_emprunt.py "$Q"/{lecture,retrait,client,absent}/*/bilan.json > "$a/$isa"
done
cmp "$a/arm64" "$a/x86_64"
controle
```

**FR** — La commande `preparer` valide les FAT, relit les fichiers dans l’ISO et vérifie le reçu sérialisé. `campagne` prend le verrou pour la création, chaque démarrage et le retrait. Le contrôle des originaux et des bases est également exécuté sur la sortie d’erreur. Les quatre séries incluent les commandes, les octets série, les traces QEMU et les pages lues par QMP selon la cellule. Comparer les sources compressées avec les originaux avant retrait. Identifier et vérifier les preuves sous l’archive privée autorisée, vérifier les lecteurs UTM, liens entrants, dépendances QCOW et processus avant tout retrait de temporaires propres au lot. Ne conserver aucune image de campagne.

**EN** — `preparer` checks the FATs, reads files back from the ISO and validates the serialized receipt. `campagne` takes the lock for creation, each boot and removal. Originals and trust databases are also checked on the error path. Each cell records the command, serial output, QEMU events and applicable QMP pages. Check compressed sources against their originals before removal. Preserve verified evidence in the authorized private archive. Review UTM drives, incoming links, QCOW dependencies and open handles before removing the campaign’s own temporary files. Keep no campaign disk images.

## Mesures et portée · Results and scope

| Par ISA hôte / Per host ISA | Réussites / Passed | Ignorés / Ignored |
|---|---:|---:|
| Emprunt / Borrow | 32 | 1 |
| Contrôle à froid / Cold check | 20 | 1 |
| Continuité / Continuity | 1 | 0 |
| Réservation / Reservation | 62 | 0 |
| Coopération / Cooperation | 70 | 2 |
| Lecteur sur copies historiques / Reader on historical copies | 9 | 0 |

**FR** — 185 exécutions Rust réussies par ISA, avec recoupements entre suites. Les quatre occurrences ignorées concernent trois tests exigeant des entrées privées distinctes, dont la table Dynabook dans deux suites. Les 22 cas de relais, 26 de voisin et 19 d’emprunt sont inclus dans les essais hôtes. Dix refus de compilation attendus pour l’emprunt, dont `suivi_double` (E0382) et deux modifications sous emprunt (E0506). Sept pour la voie froide. Treize compositions exclues. Types vérifiés pour `ethernet-oem-froid-ram`, `vtd-lab` et `net-q35-lab`. Registre à 48 sélecteurs, 40 et 30 refus sur alias non établis, veto GM107. Le lecteur est rejoué sur le candidat Q35. Il traite les traces historiques enrichies uniquement dans ses tests. Les onze mutations du lecteur de remise portent sur les mesures nouvelles avec empreintes recalculées.

**EN** — 185 passing Rust test executions per ISA with overlap between suites. The four ignored occurrences require three separate private inputs, including the Dynabook table in two suites. The host tests include 22 handover cases, 26 neighbour cases and 19 borrowing cases. Ten expected compile failures for borrowing include `suivi_double` (E0382) and two mutations while borrowed (E0506). Seven apply to cold admission. Thirteen profile combinations rejected. Type checks passed for `ethernet-oem-froid-ram`, `vtd-lab` and `net-q35-lab`. The registry retains 48 selectors, the offline review retains 40 and 30 alias refusals and the GM107 veto. The reader suite ran again on the Q35 candidate. Only its tests use augmented historical traces. The delivery reader mutates eleven copies of fresh measurements and recomputes their hashes.

| Produit Q35 / Q35 product | SHA-256 |
|---|---|
| NovaOS ELF complet / full | `7f45817698a3513f02b3b347859e7b762e6242da14579af759f23ff7b7d09665` |
| ELF chargé / booted | `25e61c00f8e262698ab23f1b6ec82f81beeba1668b390a6b4ec3f06dbde133fd` |
| Pilote / driver | `8351692d316eb46398f5308ad2767f8c574cbe9a8b31f8123ca695f32b0b754a` |
| Bloc / block | `8c564db6bba98831b71c77c7b44465812ee605284d05450d0d5daf0bc5f64f2e` |
| Client | `c70dc7e61400db19bac55a071fa63ab2f4eab92a26a092dc2e06f41dba37535c` |
| Gestionnaire / manager | `0e3c87760a4536abc00a88b4fd2678a357a5317cefa6abd8ad1f5599c9a4e285` |
| Disque synthétique / synthetic RAW | `0bdeae2c9e25d26126f1d7ba12e4e9040fdde6879e979632fb09ff68a02e6458` |

**FR** — Voir `q35/entrees.json`, `positions.json`, `charge.elf.gz`, `retrait.json` et, pour chaque cellule, `commande.json`, `bilan.json` et `controle.json`. Les 29 sources compressées des quatre bilans ont été comparées aux fichiers de mesure. Le verrou exclusif et la copie unique inactive ont été contrôlés. PK, KEK, db et dbx inchangés aux huit bornes, seules initialisations admises certdb et VendorKeysNv. Les profils historiques délimitent la mémoire à 256 Mio dans `nvme_domaine.py` et `vtd_edu.py::table`. Maintien de cette géométrie pour relire les tables. Aucune extension aux points de 384 Mio à 128 Gio, à ArmVirt, aux écritures ou au matériel. Le BAR est déjà au-dessus de 4 Gio.

**EN** — See `q35/entrees.json`, `positions.json`, `charge.elf.gz`, `retrait.json` and each cell’s `commande.json`, `bilan.json` and `controle.json`. All 29 compressed sources were compared with the measurements. The exclusive lock and the single inactive copy were checked. PK, KEK, db and dbx were unchanged across eight boundaries. Only certdb and VendorKeysNv initializations were accepted. The historical table readers in `nvme_domaine.py` and `vtd_edu.py::table` impose a 256 MiB address bound. That geometry was retained. No coverage of 384 MiB through 128 GiB, ArmVirt, writes or real hardware. The MMIO BAR is already above 4 GiB.

## Incidents et clôture · Incidents and closeout

**FR** — La première liaison depuis la racine avec `--manifest-path` ignorait les options statiques locales et a échoué sur R_X86_64_64. Construire depuis `novaOS`. À `5078ce2b` le CD client écrasait la clé du binaire client dans le reçu. `entrees-pre1.json` et `refus-pre1` conservent le contre-exemple. À `1679e1cc`, les quatre empreintes ont leur propre section relue après sérialisation et avant démarrage. Le répertoire du chargeur manquait au début de la deuxième préparation, désormais créé explicitement. Les deux assemblages contenaient les mêmes quatre acteurs, mais 466 660 octets de `.rodata` différaient. La cause complète de ces écarts n’est pas attribuée. Seul le second produit a démarré. Un avertissement de `rust-objcopy` sur le script de construction hôte a été résolu en donnant à la commande interne le répertoire de libLLVM du sysroot. La reconstruction au même chemin, sans cet avertissement, a reproduit les deux ELF à l’octet près (`reconstruction`, `verification-q35.log`). Aucun réglage persistant.

**EN** — The initial root build with `--manifest-path` missed local static flags and failed with R_X86_64_64. Build from `novaOS`. At `5078ce2b` the client CD replaced the binary’s key in the receipt. The counterexample remains in `entrees-pre1.json` and `refus-pre1`. At `1679e1cc` all four hashes are stored separately and verified after serialization and before boot. The second preparation initially lacked the loader directory, now created explicitly. The four actors matched between builds while 466,660 bytes in `.rodata` differed. The full cause of this difference is undetermined. Only the second product booted. Setting the sysroot libLLVM path inside the build command fixed a host build script `rust-objcopy` warning. A clean rebuild at the same path reproduced both ELF files byte for byte (`reconstruction`, `verification-q35.log`). No persistent settings changed.

| NovaOS / NovaKernel / NovaDrivers / NovaNet | Totaux / Counts |
|---|---|
| Branches locales / Local branches | 54 / 30 / 8 / 5 |
| Références distantes en cache / Cached remote refs | 1 / 1 / 1 / 0 |
| Espaces enregistrés / Registered worktrees | 17 / 6 / 7 / 4 |

**FR** — Un chantier, trois espaces parallèles réutilisés, aucune fusion. Comptage GitHub direct hors périmètre. Les filiations locales, travaux suspendus et assemblages protégés restent en place, à revoir après décision de publication et contrôle de restauration. Deux répertoires de ce lot retirés après contrôle des dépendances autorisées et des fichiers ouverts. Occupation cumulée de 4,13 Gio avant retrait, variation de l’espace disponible de +3,26 Gio pendant l’opération. Espace libre à l’entrée 188,85 Gio, minimum consigné pendant la campagne 183,79 Gio, puis 187,07 Gio à la clôture du banc. Archive privée supplémentaire de 4 296 Kio par `du -sk`. Les variations globales ne sont pas toutes attribuables au lot.

**EN** — One workstream, three reused parallel checkouts, no merge. Live GitHub counts were outside scope. Local history, suspended work and protected assemblies remain pending publication decisions and restore checks. Two campaign directories were removed after checking permitted dependencies and open handles. Combined usage was 4.13 GiB before cleanup. Available space increased by 3.26 GiB during removal. Free space was 188.85 GiB at entry, 183.79 GiB at the recorded campaign minimum and 187.07 GiB at bench close. Additional private archive usage was 4,296 KiB by `du -sk`. Other global storage changes remain unattributed.
