# Recette et preuves · Reproduction and evidence

13 décembre 2026 · [Décision](README.md) · [Decision](README.en.md)

## Révisions locales · Local revisions

| Composant / Component | Référence / Revision |
|---|---|
| NovaOS départ / baseline | `693c8e089a930a59eb09f3f2426a7953c90e2cbe` |
| NovaOS mesuré / tested | `757746937980616e709e1c93f32b44f936f42a47` |
| NovaKernel départ / baseline | `90435b0556ae388681c90ea957f8511f334472bc` |
| NovaKernel agent périmètre / scope agent | `1a19a95920b702274dd4b2b62cb64d1c14ab7f5b` |
| NovaKernel agent continuité / continuity agent | `2ebbac84a6cc6d20241c44a0583044fb7664ab57` |
| NovaOS agent réception / acceptance agent | `4b386ca3c83c6d983bc25d4470e7f0b886d4dcdd` |
| NovaKernel intégré / integrated | `4589d816df5a367c1bf0b11b37342c5058dc6261` |
| NovaDrivers | `7929b2b5ab7454f6ccdde8e34993b20811839247` |
| NovaNet | `bf3f5920e43b8e17a1a4924e844ef6739a362742` |

**FR.** Branche `codex/ethernet-pcie-v025`. Trois agents en parallèle dans des espaces réutilisés. Les deux contributions noyau ont le même parent. Les modifications portent sur des sections distinctes de `physical_dma.rs`, reprises localement sans fusion. Le troisième apport fournit 17 cas et la vérification d'archives. L'intégrateur a ajouté cinq cas et le chemin du titulaire. La seule mise à jour des neuf verrous est NovaKernel, avec une seule source modifiée sur 252. Les assemblages avant et après contiennent 9 313 et 9 315 fichiers vérifiés, hors reçus. La remise documentaire suit le produit mesuré.

**EN.** Development branch `codex/ethernet-pcie-v025`. Three parallel agents reused isolated checkouts. Both kernel contributions have the same parent and affect separate sections of `physical_dma.rs`. Changes were applied locally without a branch merge. The third contribution supplies 17 cases and the archive check. Integration added five cases and the holder path. Only the NovaKernel lock changed among nine, with one updated source out of 252. Baseline and final assemblies contain 9,313 and 9,315 verified files excluding receipts. The documentation commit follows the tested product.

## Relecture des pièces locales · Offline evidence replay

**FR.** À partir du dépôt NovaOS Foundation de remise, sur le banc Darwin déjà équipé. Les pièces ne quittent pas l’archive privée. Les sommes des originaux privés ne sont pas publiées. La commande vérifie le manifeste avant de relire les résultats. Les relevés optiques existants restent en place.

**EN.** Start in the Foundation NovaOS delivery checkout on the provisioned Darwin host. Evidence stays in the private archive. Private input hashes remain local. Verify the manifest before replay. Existing optical records stay in place.

```zsh
set -eu
set -o pipefail
export PYTHONDONTWRITEBYTECODE=1 GIT_ALLOW_PROTOCOL=file CARGO_NET_OFFLINE=true
archive="$(cd ../../.. && pwd -P)/OS-archives/v025-relais-dynabook-1312"
dossier=novaOS/docs/validation/v025-relais-dynabook
(cd "$archive"
 echo '176616a58867822c29d71a61b355a45c74719b26ab00ff9d6900cb317438fa7c  MANIFESTE' | shasum -a 256 -c -
 shasum -a 256 -c MANIFESTE >/dev/null)
shasum -a 256 -c "$archive/raccords.sha256"
(cd ../NovaKernel && shasum -a 256 -c "$archive/noyau.sha256")
for isa in arm64 x86_64; do
  /usr/bin/arch "-$isa" /usr/bin/python3 -B "$dossier/relire.py" "$archive" | cmp - "$archive/bilan-$isa"
done
git -C ../NovaKernel merge-base --is-ancestor 90435b0556ae388681c90ea957f8511f334472bc 4589d816df5a367c1bf0b11b37342c5058dc6261
git merge-base --is-ancestor 693c8e089a930a59eb09f3f2426a7953c90e2cbe 757746937980616e709e1c93f32b44f936f42a47
```

## Reconstruction ciblée · Targeted rebuild

**FR.** Sorties neuves privées sous `OS-build/NovaOS` exclusivement. Le fichier d’environnement commun demande les quatre variables ci-dessous. Les chemins LAB et LIM désignent des références préexistantes, inutilisées pour exécuter un firmware. Conserver au moins 30 Gio libres, la fonction `espace` impose une marge de construction. Relever les empreintes des produits avant tout retrait contrôlé. Aucune commande de VM ou d’image. Ne pas publier les sorties de relecture privée.

**EN.** Use fresh private outputs under `OS-build/NovaOS` exclusively. The shared environment requires the four variables below. LAB and LIM name existing references. No firmware is run. Reserve 30 GiB free with the additional build margin enforced by `espace`. Record product hashes before controlled cleanup. No VM or image command. Keep replay output private.

```zsh
set -eu
set -o pipefail
umask 077
t="$(cd ../../.. && pwd -P)"
export LOT="relais-dynabook-relecture-$$" ARCHIVE="$t/OS-build/NovaOS/relais-dynabook-relecture-$$/preuves"
export LAB="$t/OS-worktrees/tmp/ovmf-net-outils-20261125/venv12/bin/python"
export LIM="$t/OS-archives/historique-worktrees-20261207/preuves-lancement-generique-elf/selection-privee-v_5rasw6/limine-10.8.5.tar.xz"
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
espace
[[ ! -e "$b" && ! -L "$b" ]]
mkdir -p "$a" "$b/tmp" "$CARGO_TARGET_DIR"
assemble 757746937980616e709e1c93f32b44f936f42a47 "$S"
(cd "$S" && "$py" -B components/novacoreutils.py check)
run "$py" -B "$V/remise_fermee.py" "$b/OS-build/froid" --prise-froide
run "$py" -B "$V/perimetre_dynabook.py" "$t/OS-archives" "$b/OS-build/froid" >"$a/perimetre.log"
run "$py" -B "$V/remise_fermee.py" "$b/OS-build/continuite"
run "$py" -B "$V/reservation.py" "$b/OS-build/reservation"
for cpu in aarch64 x86_64;do
 isa=$cpu;[[ $cpu != aarch64 ]]||isa=arm64
 exe="$b/OS-build/5u-$cpu"
 run "$RUSTC" --edition=2024 --target "$cpu-apple-darwin" -Coverflow-checks=yes --test novaOS/boot/diagnostic-5u/lib.rs -o "$exe"
 lipo -verify_arch "$isa" "$exe"
 run /usr/bin/arch "-$isa" "$exe" --test-threads=1 garde:: reprise_native:: perimetre_commun racine_partagee journal_efi_reprises unite_conservee_groupe remise_froide_isole rtps_sans_tes aucune_ecriture_sur_heritage
done
run "$py" -B "$F/hotes.py" "$b/OS-build/host"
rapports="$t/OS-archives/v025-courtier-passif/physique/rapports"
for isa in arm64 x86_64; do
  run /usr/bin/arch "-$isa" /usr/bin/python3 -B "$V/plateformes_remise.py" --rapports "$rapports" >"$a/plateformes-$isa.log"
  run /usr/bin/arch "-$isa" /usr/bin/python3 -B "$V/plateformes_remise_test.py" --rapports "$rapports" -v
done
cmp "$a/plateformes-arm64.log" "$a/plateformes-x86_64.log"
run "$py" -B "$F/relire_dmar_prive.py" "$t/OS-archives/inventaires-vtd-20261201" "$b/OS-build/host" >"$a/dmar.log"
run "$py" -B "$F/trajets.py" "$rapports" "$b/OS-build/host" >"$a/trajets.log"
(cd "$S" && PATH=/usr/bin:$PATH "$py" -B components/check_sdk_registry.py "$O")
rep="$t/OS-archives/v025-agents-1213"
(cd "$rep"
 echo 'dc9b5f72c07c3b5564f20addc9778b8ad388296327e03ae12258b885510392d7  MANIFESTE' | shasum -a 256 -c -
 grep '  elf-2/acteur.elf$' MANIFESTE | shasum -a 256 -c -)
export NOVA_THREAD_PROBE_ELF="$rep/elf-2/acteur.elf"
(
 export CARGO_TARGET_DIR="$b/OS-build/cargo-verif"
 export DYLD_FALLBACK_LIBRARY_PATH="$("$RUSTC" --print sysroot)/lib"
 run cargo check --release --locked --offline --target x86_64-unknown-none --manifest-path novaOS/Cargo.toml -p novaos --features ethernet-oem-froid-ram
 run "$py" -B "$V/test_exclusions_remise.py" --froid
)
(cd "$b" && shasum -a 256 OS-build/{froid,continuite,reservation}/{aarch64,x86_64} OS-build/5u-{aarch64,x86_64} OS-build/host/{aarch64,x86_64}/validation)
espace
```

## Mesures · Measurements

| Contrôle / Check | Darwin ARM64 | Darwin x86_64 Rosetta |
|---|---:|---:|
| Projection froide intégrée / integrated cold projection | 17 | 17 |
| Scénarios inclus dans un test / scenarios inside one test | 22 | 22 |
| Réservation / reservation | 62 | 62 |
| Sélection 5U / 5U selection | 12 | 12 |
| Relecture Dynabook isolée / separate Dynabook replay | 1 | 1 |
| Refus Rust attendus / expected compiler rejections | 7 | 7 |
| Continuité réservée / reserved continuity | 1 | 1 |
| Coopération / cooperation | 70 | 70 |
| DMAR privée et trajets / private DMAR and paths | 2 | 2 |
| Tests du lecteur des plateformes / platform reader tests | 9 | 9 |
| Refus TGP, ALX et veto GM107 / TGP, ALX refusals and GM107 veto | 40 + 30, oui | 40 + 30, yes |

**FR.** Les tests privés ignorés par les filtres ordinaires passent séparément sur les deux ISA. La décision sur archives repose sur les relevés déjà vérifiés, sans nouvel inventaire. Le lecteur rejette les mutations d'identité de cas, de borne de dette, de motif et d'extrémité manquante. Les deux erreurs de compilation initiales sont propres aux nouveaux tests de ce lot. E0506 dans la première projection du périmètre venait d'une mutation pendant l'emprunt de la liste de fonctions. Correction sur copie. E0659 dans la première jonction venait de noms `Cas` et `Fonction` ambigus importés par glob. Correction par imports explicites. Les journaux, différences et régressions permanentes sont conservés. Les premiers échecs précèdent les commits locaux. Le profil froid x86_64 nu a passé le typage avec les mêmes 19 avertissements qu'à la base et 13 exclusions attendues. Registre ABI de 48 sélecteurs, 9 + 5 tests réussis. Aucun démarrage ni mesure mémoire en invité, le mandat ne permet que l'hôte et le contrôle de types. L'image passive 7fde4fa2 et ses résultats restent à leur révision.

**EN.** Private tests skipped by default filters passed separately on both ISAs. Archive decisions reuse verified inputs without new collection. The reader rejects mutations of case identity, debt boundary, reason and missing endpoint. Both initial build failures occurred in new tests before the local commits. E0506 came from mutating a borrowed function list in the first scope projection. A separate copy fixed it. E0659 in the first integration came from ambiguous glob imports of `Cas` and `Fonction`. Explicit imports fixed it. Logs, source differences and permanent regression tests were retained. Bare x86_64 cold profile type checking succeeded with the same 19 warnings as the baseline and 13 expected exclusion checks. The ABI registry retains 48 selectors, with 9 + 5 passing checks. Guest execution and memory sizes were outside this host and type-check mandate. The 7fde4fa2 passive image and its results stay at their original revision.

## Empreintes et clôture · Hashes and closure

| SHA-256 | Pièce / Item |
|---|---|
| `a568bb98379db0d4a2aef18c157392a1731d3ff7a506406da17945cb613c6458` | froid ARM64 |
| `5e6b7d33594aef0234a758afec733190e6b1c62ea2edd0fd0891634abd34a446` | froid x86_64 |
| `54e93c2065568004b07d25b94560c0f41a41768c60f408abfc9c3e233dfe1999` | physical_dma.rs |
| `a18c50629ee70c9b20d7e74c6359e2ea0d586f6f1480bb1892d96617f3142e5d` | repos |
| `176616a58867822c29d71a61b355a45c74719b26ab00ff9d6900cb317438fa7c` | MANIFESTE, 47 pièces / items |

**FR.** Archive privée `OS-archives/v025-relais-dynabook-1312`, 1 528 Kio ajoutés. `produits` conserve les dix empreintes d'exécution. `froid.log`, `perimetre.log`, `5u-*.log`, `trajets.log`, `abi`, `inventaire-local` et `retrait` délimitent les faits mesurés. Les 4 472 288 Kio d'intermédiaires ont été retirés après contrôle des dépendances. Espace libre à l'entrée 192,22 Gio, minimum journalisé 188,21, après scellement 190,05. Le delta global inclut les variations du volume partagé. Les archives totalisent 135,83 Gio, au-delà de l'objectif de 100 Gio. Conserver les références protégées, réexaminer les dépendances avant toute réduction. Aucun verrou ni processus QEMU à la clôture du banc.

**EN.** Private archive `OS-archives/v025-relais-dynabook-1312`, 1,528 KiB added. The ten executable hashes are in `produits`. Execution logs and the cleanup record above bound the evidence. Dependency checks preceded removal of 4,472,288 KiB of intermediates. Available space at entry was 192.22 GiB, recorded minimum 188.21, after sealing 190.05. The global change includes shared volume activity. Total archives are 135.83 GiB, above the 100 GiB target. Retain protected references and review dependencies before reduction. No QEMU lock or process at bench closure.

| Dépôt / Repository | Branches locales / local | Suivis GitHub locaux / cached refs | Espaces / checkouts |
|---|---:|---:|---:|
| NovaOS | 51 | 1 | 17 |
| NovaKernel | 24 | 1 | 6 |
| NovaDrivers | 8 | 1 | 7 |
| NovaNet | 5 | 0 | 4 |

**FR.** Un seul chantier pour cette tranche. Les trois branches agents `codex/v025-{ensembles,continuite,reception}-dynabook-1312` sont conservées pour filiation. Aucun nouvel espace. Les autres travaux et suspensions restent en place, sans démonstration de publication ni de retrait autorisé. Nombre de branches distantes actuel inconnu hors ligne. Aucune fusion, aucun envoi distant.

**EN.** One workstream for this tranche. The three agent branches above retain their lineage. No new checkout. Other work and suspensions remain in place pending publication and removal checks. Current remote branch counts are unknown offline. No merge or remote operation.
