# Recette et preuves · Reproduction and evidence

13 décembre 2026 · [Décision](README.md) · [Decision](README.en.md)

## Révisions locales · Local revisions

| Composant / Component | Référence / Revision |
|---|---|
| NovaOS départ / baseline | `19e47e1e249a9d8c5f0d3dcf0cedfda8d174eb4d` |
| NovaOS mesuré / tested | `2d041c3653b0dbe4b670671e2cdb9209b6d9e831` |
| NovaKernel départ / baseline | `928ee657524def2ff503b43b5205fc005991c4f9` |
| NovaKernel agent titres_bar / coverage | `873643224c6ff24f5eeb384e7b12a6f86c61d774` |
| NovaKernel agent relais_titres / borrow | `e6423b9a223de8aec6274912e8e254c4018d1c18` |
| NovaOS agent preuve_titres / regression tests | `7cac9fbddae5b1b03426a10749e832e8559073b1` |
| NovaKernel intégré / integrated | `d6e0c8ec45e78f32f8a75e7744ee221a2e83a993` |
| NovaDrivers | `7929b2b5ab7454f6ccdde8e34993b20811839247` |
| NovaNet | `bf3f5920e43b8e17a1a4924e844ef6739a362742` |

**FR** — Branche `codex/ethernet-pcie-v025`. Trois agents en parallèle dans des espaces existants. Reprise contrôlée après vérification des parents, sans fusion. L’intégration raccorde les six mots du domaine RAM aux sources distinctes de la projection et conserve les injections tardives. Seul le verrou NovaKernel change parmi neuf, deux sources sur 252. Les assemblages d’entrée et du candidat comptent 9 346 et 9 347 fichiers vérifiés hors reçus. La remise documentaire suit le produit mesuré.

**EN** — Three agents worked in parallel in existing worktrees. Parent commits were verified and changes applied locally without a branch merge. Integration links six RAM domain words to separate fixture sources and retains late injections. Only the NovaKernel lock changed among nine, with two of 252 sources updated. The baseline and candidate assemblies have 9,346 and 9,347 verified files excluding receipts. The documentation commit follows the tested product.

## Relecture des pièces locales · Offline evidence replay

**FR** — À partir du dépôt NovaOS Foundation de remise, sur le banc Darwin déjà équipé. Les pièces ne quittent pas l’archive privée. La commande vérifie le manifeste avant de relire les résultats. Les relevés optiques existants restent en place.

**EN** — Start in the Foundation NovaOS delivery checkout on the provisioned Darwin host. Evidence stays in the private archive. Verify the manifest before replay. Existing optical records stay in place.

```zsh
set -eu
set -o pipefail
export PYTHONDONTWRITEBYTECODE=1 GIT_ALLOW_PROTOCOL=file CARGO_NET_OFFLINE=true
archive="$(cd ../../.. && pwd -P)/OS-archives/v025-affectation-nvme-1312"
dossier=novaOS/docs/validation/v025-affectation-nvme
(cd "$archive"
 echo '07d800c03d985203aa8dc8c4809efcfab3607f8f4f469e04d180964f1c9d6706  MANIFESTE' | shasum -a 256 -c -
 shasum -a 256 -c MANIFESTE >/dev/null)
shasum -a 256 -c "$archive/verrous-final"
shasum -a 256 -c "$archive/raccords.sha256"
shasum -a 256 -c "$archive/lecteur.sha256"
(cd ../NovaKernel && shasum -a 256 -c "$archive/noyau.sha256")
for isa in arm64 x86_64; do
  /usr/bin/arch "-$isa" /usr/bin/python3 -B "$dossier/relire.py" "$archive" | cmp - "$archive/bilan-$isa"
done
git -C ../NovaKernel merge-base --is-ancestor 928ee657524def2ff503b43b5205fc005991c4f9 d6e0c8ec45e78f32f8a75e7744ee221a2e83a993
git merge-base --is-ancestor 19e47e1e249a9d8c5f0d3dcf0cedfda8d174eb4d 2d041c3653b0dbe4b670671e2cdb9209b6d9e831
```

## Reconstruction ciblée · Targeted rebuild

**FR** — Sorties neuves privées sous `OS-build/NovaOS` exclusivement. Le fichier d’environnement commun demande les quatre variables ci-dessous. Les chemins LAB et LIM désignent des références préexistantes, inutilisées pour exécuter un firmware. Conserver au moins 30 Gio libres, la fonction `espace` impose une marge de construction. Relever les empreintes des produits avant tout retrait contrôlé. Aucune commande de VM ou d’image. Ne pas publier les sorties de relecture privée.

**EN** — Use fresh private outputs under `OS-build/NovaOS` exclusively. The shared environment requires the four variables below. LAB and LIM name existing references. No firmware is run. Reserve 30 GiB free with the additional build margin enforced by `espace`. Record product hashes before controlled cleanup. No VM or image command. Keep replay output private.

```zsh
set -eu
set -o pipefail
umask 077
t="$(cd ../../.. && pwd -P)"
export LOT="affectation-nvme-relecture-$$" ARCHIVE="$t/OS-build/NovaOS/affectation-nvme-relecture-$$/preuves"
export LAB="$t/OS-worktrees/tmp/ovmf-net-outils-20261125/venv12/bin/python"
export LIM="$t/OS-archives/historique-worktrees-20261207/preuves-lancement-generique-elf/selection-privee-v_5rasw6/limine-10.8.5.tar.xz"
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
espace
[[ ! -e "$b" && ! -L "$b" ]]
mkdir -p "$a" "$b/tmp" "$CARGO_TARGET_DIR"
assemble 2d041c3653b0dbe4b670671e2cdb9209b6d9e831 "$S"
(cd "$S" && "$py" -B components/novacoreutils.py check)
export DYLD_FALLBACK_LIBRARY_PATH="$("$RUSTC" --print sysroot)/lib"
run "$py" -B "$V/remise_fermee.py" "$b/OS-build/emprunt" --emprunt-nvme
D=novaOS/docs/validation/v025-affectation-nvme
out="$b/OS-build"
for cpu in aarch64 x86_64; do
  espace
  lib="$out/emprunt/deps-$cpu/libnovaos_vtd_multi.rlib"
  run "$RUSTC" --edition=2024 --target "$cpu-apple-darwin" -Coverflow-checks=yes --extern "vtd=$lib" "$O/$D/r05.rs" -o "$out/r05-$cpu"
done
"$py" -B "$D/r05.py" "$S" "$t/OS-archives/v025-r05-physique" "$out"
run "$py" -B "$V/remise_fermee.py" "$b/OS-build/froid" --prise-froide
run "$py" -B "$V/remise_fermee.py" "$b/OS-build/continuite"
run "$py" -B "$V/reservation.py" "$b/OS-build/reservation"
run "$py" -B "$F/hotes.py" "$b/OS-build/host"
rapports="$t/OS-archives/v025-courtier-passif/physique/rapports"
run "$py" -B "$F/trajets.py" "$rapports" "$b/OS-build/host"
(cd "$S" && PATH=/usr/bin:$PATH "$py" -B components/check_sdk_registry.py "$O")
run "$py" -B "$V/perimetre_dynabook.py" "$t/OS-archives" "$b/OS-build/froid"
run "$py" -B "$F/relire_dmar_prive.py" "$t/OS-archives/inventaires-vtd-20261201" "$b/OS-build/host"
for cpu in aarch64 x86_64; do
  isa=$cpu
  [[ $cpu != aarch64 ]] || isa=arm64
  exe="$b/OS-build/5u-$cpu"
  espace
  run "$RUSTC" --edition=2024 --target "$cpu-apple-darwin" -Coverflow-checks=yes --test novaOS/boot/diagnostic-5u/lib.rs -o "$exe"
  lipo -verify_arch "$isa" "$exe"
  run /usr/bin/arch "-$isa" "$exe" --test-threads=1 garde:: reprise_native:: perimetre_commun racine_partagee journal_efi_reprises unite_conservee_groupe remise_froide_isole rtps_sans_tes aucune_ecriture_sur_heritage remise_plateforme:: refus_si_sata_change politique_ne_peut_preter domaine_partage_alias deux_sens_alias_et_limites_decodeur
done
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
 for profil in nvme-lab vtd-lab net-q35-lab; do
   espace
   run cargo check --release --locked --offline --target x86_64-unknown-none --manifest-path novaOS/Cargo.toml -p novaos --features "$profil"
 done
)
(cd "$b" && shasum -a 256 OS-build/{froid,emprunt,continuite,reservation}/{aarch64,x86_64} OS-build/host/{aarch64,x86_64}/validation OS-build/{5u,r05}-{aarch64,x86_64})
espace
```

## Historique · Historical replay

**FR** — Poursuivre dans le même environnement de reconstruction. Vérifier les 40 entrées du manifeste de la tranche précédente avec son lecteur à sa propre révision. La relecture porte sur ses journaux hôtes et son bilan historique. Les anciennes exécutions invitées restent rattachées à leurs propres produits. Aucun rejeu du firmware.

**EN** — Continue in the same rebuild environment. Verify all 40 entries of the preceding archive using its own reader at that revision. This checks its host logs and historical summary. Earlier guest results remain scoped to their original products. Firmware is never executed.

```zsh
espace
assemble 19e47e1e249a9d8c5f0d3dcf0cedfda8d174eb4d "$b/base"
(cd "$b/base" && "$py" -B components/novacoreutils.py check)
precedent="$t/OS-archives/v025-titres-nvme-1312"
(cd "$precedent"
 echo '9b87aadfea17f9dcda23d03eac6476c3ff4f3225f59f49c3695de2990cb1b324  MANIFESTE' | shasum -a 256 -c -
 shasum -a 256 -c MANIFESTE >/dev/null)
for isa in arm64 x86_64; do
  /usr/bin/arch "-$isa" /usr/bin/python3 -B "$b/base/novaOS/docs/validation/v025-titres-nvme/relire.py" "$precedent" | cmp - "$precedent/bilan-$isa"
done
espace
```

## Mesures · Measurements

| Contrôle / Check | ARM64 | x86_64 Rosetta |
|---|---:|---:|
| Emprunt / borrow | 39 | 39 |
| Sélection froide incluse, rejouée séparément / cold subset also run separately | 20 | 20 |
| Continuité réservée / reserved continuity | 1 | 1 |
| Réservation / reservation | 62 | 62 |
| Coopération / cooperation | 70 | 70 |
| 5U ciblé / targeted 5U | 25 | 25 |
| Périmètre Dynabook, décodeurs, DMAR / separate archived inputs | 1 + 1 + 1 | 1 + 1 + 1 |
| R05 voisin, deux omissions sur copies / R05 neighbour and omissions | 1 + 2 | 1 + 2 |
| Refus Rust attendus, emprunt puis froid puis continuité / expected Rust rejections | 10 + 7 + 2 | 10 + 7 + 2 |
| Refus sur dossiers TGP et ALX / dossier rejections | 40 + 30 | 40 + 30 |
| Altérations rejetées par le lecteur, affectation et historique / replay mutations rejected | 14 + 12 | 14 + 12 |

**FR** — Les séries se recouvrent. Les 28 parcours et les limites sont inclus dans les tests de l’emprunt. Les trois tests à entrées privées sont exécutés séparément par `perimetre_dynabook.py`, `trajets.py` et `relire_dmar_prive.py`. Les 40 + 30 verdicts et le veto GM107 sont identiques à la tranche précédente. Les quatre profils `ethernet-oem-froid-ram`, `nvme-lab`, `vtd-lab` et `net-q35-lab` sont vérifiés par typage x86_64-unknown-none, avec 13 exclusions de composition et contrôle du registre ABI à 48 sélecteurs. Aucun démarrage. La matrice mémoire invitée est hors mandat.

**EN** — Suites overlap. The borrow tests include all 28 paths and the boundaries. The three tests requiring private inputs ran separately through `perimetre_dynabook.py`, `trajets.py` and `relire_dmar_prive.py`. The 40 + 30 decisions and GM107 veto match the preceding run. Four profiles were type-checked for x86_64-unknown-none with 13 excluded combinations and verification of all 48 ABI selectors. No boot or guest memory matrix was in scope.

## Preuves et ressources · Evidence and resources

**FR** — `OS-archives/v025-affectation-nvme-1312` conserve 42 entrées vérifiées, 1 608 Kio ajoutés. Le manifeste est épinglé dans la première commande. `base-recu.json` et `recu.json` identifient les deux assemblages, `produits` conserve les 14 SHA-256, `lecteur.sha256` couvre les trois fichiers de validation, dont le [programme Rust R05](r05.rs) construit contre la bibliothèque 5U de l’assemblage candidat. `pre1.log` donne 38 succès puis `pre2.log` 39 après ajout des cinq contrôles dans un test. Les deux prévalidations portent sur des copies de travail identifiées. Seuls les résultats de l’assemblage figé servent à la réception. Voir `emprunt.log`, `r05.log`, `perimetre.log`, `trajets.log`, `bilan-arm64` et `bilan-x86_64`. Le premier échec historique des titres demeure dans l’archive précédente. Aucun nouvel incident produit.

**EN** — The private archive contains 42 verified entries, adding 1,608 KiB. The first command pins the manifest. The two receipts identify the assemblies. `produits` lists 14 SHA-256 values and `lecteur.sha256` identifies the validation sources, including the [R05 adapter](r05.py) and the Rust program linked against the candidate’s 5U library. The working copies passed 38 then 39 tests after five extra checks were grouped into one test. Only the locked assembly supplies acceptance results. The historical title failure remains in the previous archive. No new product incident occurred.

**FR** — Un chantier et trois espaces réutilisés. NovaOS, NovaKernel, NovaDrivers et NovaNet comptent respectivement 56/34/8/5 branches locales, 17/6/7/4 espaces et 1/1/1/0 références distantes en cache. Les nombres GitHub sont inconnus hors ligne. Filiation, suspensions, assemblages protégés et publication en attente justifient le maintien des espaces et des références, à revoir à l’intégration autorisée. Après contrôle des dépendances sur 34 espaces et vérification des ouvertures, retrait des seuls intermédiaires propres du lot, 3 735 828 Kio recensés. Espace libre à l’entrée de l’assemblage 180,55 Gio, minimum mesuré 178,26 Gio, après scellement 180,21 Gio. Le volume est partagé. Ces écarts ne mesurent pas le gain réel du retrait. Aucun processus QEMU ni verrou partagé présent aux contrôles. Aucun magasin engagé.

**EN** — One workstream reused three existing worktrees. Local branches total 56/34/8/5, worktrees 17/6/7/4 and cached remote references 1/1/1/0 in NovaOS, NovaKernel, NovaDrivers and NovaNet order. Live GitHub counts are unknown offline. Preserve historical lineage, suspended work, protected assemblies and unpublished references until approved integration. Dependency checks covered 34 worktrees and open files before removing only this run’s 3,735,828 KiB of reproducible outputs. Free space was 180.55 GiB before assembly, 178.26 GiB at the measured minimum and 180.21 GiB after sealing. Other activity affects the volume. QEMU and its shared lock were absent at checks. No firmware store was used.
