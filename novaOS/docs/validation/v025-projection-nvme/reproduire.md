# Recette et preuves · Reproduction and evidence

13 décembre 2026 · [Décision](README.md) · [Decision](README.en.md)

## Révisions locales · Local revisions

| Composant / Component | Référence / Revision |
|---|---|
| NovaOS départ / baseline | `80ef5b1dd07ce8e5b6e8a5df4c3d951e730f6143` |
| NovaOS mesuré / tested | `099bf42058ac982dc06ff56a89bddaf573242ed1` |
| NovaKernel départ / baseline | `d6e0c8ec45e78f32f8a75e7744ee221a2e83a993` |
| NovaOS agent titres_bar / projection | `5885113ce88479f7eba23a4b84035f4c3bc8ca3b` |
| NovaKernel agent relais_titres / borrow | `a798377d5ba3cc2d100c9a2167f23b1389dbb33b` |
| NovaOS agent preuve_titres / regression tests | `2b200fdbc815ca81deb0f2e64d9b322f1ceef00c` |
| NovaKernel intégré / integrated | `9c6c996a22343a7ec6fb8ca0547d6c2ee98f5629` |
| NovaDrivers | `7929b2b5ab7454f6ccdde8e34993b20811839247` |
| NovaNet | `bf3f5920e43b8e17a1a4924e844ef6739a362742` |

**FR** — Branche `codex/ethernet-pcie-v025`. Trois agents en parallèle dans des espaces propres réutilisés. Reprise locale des différences après contrôle des parents, sans fusion. L’intégration impose l’emprunt de la vue existante, la consommation du relevé et le contrôle indépendant du contexte PI. Seul le verrou NovaKernel change parmi neuf, pour `physical_dma.rs` sur 252 entrées. Le commit documentaire suit le produit mesuré.

**EN** — Three parallel agents reused clean worktrees. Local integration checked their parents and applied the changes without merging branches. It borrows the existing view, consumes the record and independently checks the PI call context. Only the NovaKernel lock changed among nine, for one of 252 entries. The documentation commit follows the tested product.

## Relecture des pièces locales · Offline evidence replay

**FR** — À partir du dépôt NovaOS Foundation de remise, sur le banc Darwin déjà équipé. Les pièces ne quittent pas l’archive privée. La commande vérifie le manifeste avant de relire les résultats. Les relevés optiques existants restent en place.

**EN** — Start in the Foundation NovaOS delivery checkout on the provisioned Darwin host. Evidence stays in the private archive. Verify the manifest before replay. Existing optical records stay in place.

```zsh
set -eu
set -o pipefail
export PYTHONDONTWRITEBYTECODE=1 GIT_ALLOW_PROTOCOL=file CARGO_NET_OFFLINE=true
archive="$(cd ../../.. && pwd -P)/OS-archives/v025-projection-nvme-1312"
dossier=novaOS/docs/validation/v025-projection-nvme
(cd "$archive"
 echo '6849ad8dea78914eea53de7eab0f13ff0a0312f3ed127d6b3434a7134db27777  MANIFESTE' | shasum -a 256 -c -
 shasum -a 256 -c MANIFESTE >/dev/null)
shasum -a 256 -c "$archive/verrous-final"
shasum -a 256 -c "$archive/raccords.sha256"
shasum -a 256 -c "$archive/lecteur.sha256"
(cd ../NovaKernel && shasum -a 256 -c "$archive/noyau.sha256")
for isa in arm64 x86_64; do
  /usr/bin/arch "-$isa" /usr/bin/python3 -B "$dossier/relire.py" "$archive" | cmp - "$archive/bilan-$isa"
done
git -C ../NovaKernel merge-base --is-ancestor d6e0c8ec45e78f32f8a75e7744ee221a2e83a993 9c6c996a22343a7ec6fb8ca0547d6c2ee98f5629
git merge-base --is-ancestor 80ef5b1dd07ce8e5b6e8a5df4c3d951e730f6143 099bf42058ac982dc06ff56a89bddaf573242ed1
```

## Reconstruction ciblée · Targeted rebuild

**FR** — Sorties neuves privées sous `OS-build/NovaOS` exclusivement. Le fichier d’environnement commun demande les quatre variables ci-dessous. Les chemins LAB et LIM désignent des références préexistantes, inutilisées pour exécuter un firmware. Conserver au moins 30 Gio libres, la fonction `espace` impose une marge de construction. Relever les empreintes des produits avant tout retrait contrôlé. Aucune commande de VM ou d’image. Ne pas publier les sorties de relecture privée.

**EN** — Use fresh private outputs under `OS-build/NovaOS` exclusively. The shared environment requires the four variables below. LAB and LIM name existing references. No firmware is run. Reserve 30 GiB free with the additional build margin enforced by `espace`. Record product hashes before controlled cleanup. No VM or image command. Keep replay output private.

```zsh
set -eu
set -o pipefail
umask 077
t="$(cd ../../.. && pwd -P)"
export LOT="projection-nvme-relecture-$$" ARCHIVE="$t/OS-build/NovaOS/projection-nvme-relecture-$$/preuves"
export LAB="$t/OS-worktrees/tmp/ovmf-net-outils-20261125/venv12/bin/python"
export LIM="$t/OS-archives/historique-worktrees-20261207/preuves-lancement-generique-elf/selection-privee-v_5rasw6/limine-10.8.5.tar.xz"
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
espace
[[ ! -e "$b" && ! -L "$b" ]]
mkdir -p "$a" "$b/tmp" "$CARGO_TARGET_DIR"
assemble 099bf42058ac982dc06ff56a89bddaf573242ed1 "$S"
(cd "$S" && "$py" -B components/novacoreutils.py check)
export DYLD_FALLBACK_LIBRARY_PATH="$("$RUSTC" --print sysroot)/lib"
run "$py" -B "$V/remise_fermee.py" "$b/OS-build/emprunt" --emprunt-nvme
run "$py" -B "$V/projection_r05.py" "$t/OS-archives" "$b/OS-build/emprunt"
for cpu in aarch64 x86_64; do
  isa=$cpu
  [[ $cpu != aarch64 ]] || isa=arm64
  espace
  run /usr/bin/arch "-$isa" "$b/OS-build/emprunt/$cpu" --test-threads=1 amont::rapport:: amont::populations:: amont::inactives:: amont::canaux_tests:: amont::constructeurs:: amont::virtualisation::
done
run "$py" -B "$V/remise_fermee.py" "$b/OS-build/froid" --prise-froide
run "$py" -B "$V/remise_fermee.py" "$b/OS-build/continuite"
run "$py" -B "$V/reservation.py" "$b/OS-build/reservation"
run "$py" -B "$F/hotes.py" "$b/OS-build/host"
rapports="$t/OS-archives/v025-courtier-passif/physique/rapports"
run "$py" -B "$F/trajets.py" "$rapports" "$b/OS-build/host"
(cd "$S" && PATH=/usr/bin:$PATH "$py" -B components/check_sdk_registry.py "$O")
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
(cd "$b" && shasum -a 256 OS-build/{froid,emprunt,continuite,reservation}/{aarch64,x86_64} OS-build/host/{aarch64,x86_64}/validation OS-build/5u-{aarch64,x86_64})
espace
```

## Historique · Historical replay

**FR** — Même environnement. Vérifier les manifestes des deux lots puis comparer la relecture aux résultats archivés sur chaque ISA. Le lecteur de la première édition est inchangé dans la seconde.

**EN** — Use the same environment. Verify both private manifests and compare each replay with the archived result for its ISA. The earlier reader remains unchanged in the second edition.

```zsh
espace
assemble 80ef5b1dd07ce8e5b6e8a5df4c3d951e730f6143 "$b/base"
(cd "$b/base" && "$py" -B components/novacoreutils.py check)
precedent="$t/OS-archives/v025-affectation-nvme-1312"
(cd "$precedent"
 echo '07d800c03d985203aa8dc8c4809efcfab3607f8f4f469e04d180964f1c9d6706  MANIFESTE' | shasum -a 256 -c -
 shasum -a 256 -c MANIFESTE >/dev/null)
for isa in arm64 x86_64; do
  /usr/bin/arch "-$isa" /usr/bin/python3 -B "$b/base/novaOS/docs/validation/v025-affectation-nvme/relire.py" "$precedent" | cmp - "$precedent/bilan-$isa"
done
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

| Contrôle / Check | Darwin ARM64 | x86_64 Rosetta |
|---|---:|---:|
| Emprunt / borrow | 42 | 42 |
| Relais dans ces tests / handoff within that suite | 32 | 32 |
| Emprunts dans ces parcours / observations in those paths | 83 | 83 |
| Filiation dans ces tests / bridge cases within that suite | 5 | 5 |
| R05 5725, une source / one source | 1 | 1 |
| Tests amont distincts / separate upstream tests | 24 | 24 |
| Froid, sélection recouvrante / overlapping cold subset | 20 | 20 |
| Continuité réservée / reserved continuity | 1 | 1 |
| Réservation / reservation | 62 | 62 |
| Coopération / cooperation | 70 | 70 |
| 5U ciblé / targeted 5U | 25 | 25 |
| Refus Rust attendus, emprunt puis froid puis continuité / expected Rust rejections | 11 + 7 + 2 | 11 + 7 + 2 |
| Refus inchangés sur dossiers TGP et ALX / unchanged dossier rejections | 40 + 30 | 40 + 30 |

**FR** — Ne pas additionner ces sélections. Le lecteur R05 vérifie une fois 14 copies altérées et six textes avant les deux exécutions. [Le lecteur de réception](relire.py) exige la succession des motifs locaux et globaux, les nombres d’appels, les bornes, le refus de réemploi et l’égalité des mesures entre architectures. Il rejette 17 mutations propres et reprend les 14 + 12 mutations antérieures. Le premier écart de présérie concerne uniquement l’attendu du test ARM64. Les deux préséries suivantes sont conformes. La dernière contient le contrôle supplémentaire de compilation `projection_perimee`. Les fichiers de chaque étape sont identifiés par leurs empreintes dans les journaux.

**EN** — The selections overlap. The R05 reader checks 14 altered copies and six text mutations once before both executions. The [acceptance reader](relire.py) checks the sequence of local and global outcomes, call counts, boundaries, reuse rejection and agreement between architectures. It rejects 17 new mutations and reuses 14 + 12 earlier ones. The first preflight failed on the ARM64 test expectation only. Both subsequent preflights passed. The last one adds the `projection_perimee` compile rejection. Logs give hashes for the sources used at each stage.

**FR** — Les quatre profils `ethernet-oem-froid-ram`, `nvme-lab`, `vtd-lab` et `net-q35-lab` ont été contrôlés par typage x86_64-unknown-none, avec 13 exclusions et 48 sélecteurs ABI. Les avertissements de ces profils et de la coopération concordent avec la révision précédente. Les 70 refus sur dossiers et le veto GM107 sont inchangés. Le périmètre et les tables DMAR d’autres acquisitions restent à leur révision. Aucun rapprochement avec 5725. Le mandat hors ligne exclut l’exécution EFI, les invités, la matrice mémoire et tout essai physique.

**EN** — The four profiles above were type-checked for x86_64-unknown-none, with 13 exclusions and 48 ABI selectors. Their warnings and the cooperation warnings match the preceding edition. The 70 dossier rejections and the GM107 veto remain unchanged. Other acquisitions, including scope and DMAR records, retain their own revision and are never joined to 5725. The offline scope excludes EFI execution, guest runs, the guest memory matrix and physical tests.

## Conservation · Retention

**FR** — `OS-archives/v025-projection-nvme-1312` contient 48 entrées au manifeste, 1 684 Kio alloués avec le manifeste. SHA-256 du manifeste `6849ad8dea78914eea53de7eab0f13ff0a0312f3ed127d6b3434a7134db27777`. Le fichier `produits` référence douze exécutables. Les deux bilans du lecteur ont l’empreinte `2b58cb4884753373e444ff885fe03496a63b0ba26d9c0939f687d56b8ee76337`. Les sources privées antérieures restent référencées en place. Les assemblages d’entrée et du candidat comptent 9 353 et 9 355 fichiers vérifiés hors reçus. Après vérification des empreintes, des liens, des processus et des dépendances, seul le temporaire de ce mandat a été retiré. Occupation recensée de 4 573 284 Kio. Libre mesuré de 180,18 Gio à l’entrée, 177,84 au minimum et 179,77 à la clôture du manifeste. Aucun usage du banc QEMU. Le verrou était absent au dernier contrôle.

**EN** — The private archive above contains 48 manifest entries and uses 1,684 KiB including the manifest. The hashes above identify the manifest and both reader summaries. File `produits` identifies twelve executables. Earlier private records are referenced in place. The baseline and candidate assemblies contained 9,353 and 9,355 verified files excluding receipts. Hashes, links, processes and dependencies were checked before removing only this task’s temporary outputs, which accounted for 4,573,284 KiB. Measured free space started at 180.18 GiB, reached a low of 177.84 GiB and was 179.77 GiB at manifest closure. QEMU was unused. The shared lock was absent at the last check.

| Dépôt / Repository | Branches locales / local branches | Références distantes en cache / cached remote refs | Espaces / worktrees |
|---|---:|---:|---:|
| NovaOS | 58 | 1 | 17 |
| NovaKernel | 35 | 1 | 6 |
| NovaDrivers | 8 | 1 | 7 |
| NovaNet | 5 | 0 | 4 |

**FR** — Un chantier actif pour cette tranche. Les trois espaces parallèles propres sont conservés avec leurs branches et les lignées antérieures. Le dépassement des objectifs globaux tient à la préservation des branches historiques, suspendues et des reprises locales sans fusion. La revue de retrait attend une filiation publiée vérifiable. Aucun décompte GitHub en direct dans ce mandat hors ligne.

**EN** — One workstream for this task. The three clean parallel worktrees and earlier lineages were retained. Totals include historical and suspended work and locally integrated changes without branch merges. Removal review requires verifiable published ancestry. Live GitHub counts were outside this offline task.
