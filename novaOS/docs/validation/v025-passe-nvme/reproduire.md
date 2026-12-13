# Recette et preuves · Reproduction and evidence

13 décembre 2026 · [Décision](README.md) · [Decision](README.en.md)

## Révisions locales · Local revisions

| Composant / Component | Référence / Revision |
|---|---|
| NovaOS départ / baseline | `9448c86b11ecbdb4c8a6f9f1992c7c926d9517fa` |
| NovaOS initial / first run | `e8231e13684053de22bbab5cf6b10c25c48172bf` |
| NovaKernel initial / first run | `157b7bc16b6bf5d24197bb7ef62daf75938362c5` |
| NovaOS corrigé / tested | `f991c2d81d0581bc63c682380f68180b590dbaac` |
| NovaKernel départ / baseline | `9c6c996a22343a7ec6fb8ca0547d6c2ee98f5629` |
| NovaKernel agent titres_bar / visits | `3c6219f2b254d84e338ce1867d99a561d6046c5b` |
| NovaKernel agent relais_titres / borrow | `3c197c3f07f0b047614496cf8e2f075906377899` |
| NovaOS agent preuve_titres / regression tests | `444302cf56bfe0627346bf63dc4a3b2d9c0ae2f2` |
| NovaKernel intégré / integrated | `618f627e28e6b7d5a372501da6679ef14873dd4d` |
| NovaDrivers | `7929b2b5ab7454f6ccdde8e34993b20811839247` |
| NovaNet | `bf3f5920e43b8e17a1a4924e844ef6739a362742` |

**FR** — Branche `codex/ethernet-pcie-v025`. Trois agents en parallèle dans des espaces propres réutilisés. Reprise locale des différences après contrôle des parents, sans fusion. Le lecteur intégré ajoute les contrôles du pont, de la stabilité et de la réentrée. Seul le verrou NovaKernel change parmi neuf, pour `physical_dma.rs` et `mmio_passif.rs` sur 252 entrées. Le commit documentaire suit le produit mesuré. Les résultats du premier candidat restent à la racine de l’archive, ceux du candidat corrigé dans `final/`.

**EN** — Three parallel agents reused clean worktrees. Local integration checked their parents and applied the changes without merging branches. The integrated reader adds checks for a bridge, stability and re-entry. Only the NovaKernel lock changed among nine, for two of 252 entries. The documentation commit follows the tested product. The archive root keeps the first run. Corrected results are under `final/`.

## Relecture des pièces locales · Offline evidence replay

**FR** — À partir du dépôt NovaOS Foundation de remise, sur le banc Darwin déjà équipé. Les pièces ne quittent pas l’archive privée. La commande vérifie le manifeste avant de relire les résultats. Les relevés optiques existants restent en place.

**EN** — Start in the Foundation NovaOS delivery checkout on the provisioned Darwin host. Evidence stays in the private archive. Verify the manifest before replay. Existing optical records stay in place.

```zsh
set -eu
set -o pipefail
export PYTHONDONTWRITEBYTECODE=1 GIT_ALLOW_PROTOCOL=file CARGO_NET_OFFLINE=true
archive="$(cd ../../.. && pwd -P)/OS-archives/v025-passe-nvme-1312"
dossier=novaOS/docs/validation/v025-passe-nvme
(cd "$archive"
 echo '4b6876831947ada4f65e6a436e52a74c38b6b32262532a32aa568c65e2aa0035  MANIFESTE' | shasum -a 256 -c -
 shasum -a 256 -c MANIFESTE >/dev/null)
shasum -a 256 -c "$archive/final/verrous-final"
shasum -a 256 -c "$archive/final/raccords.sha256"
shasum -a 256 -c "$archive/lecteur.sha256"
(cd ../NovaKernel && shasum -a 256 -c "$archive/final/noyau.sha256")
for isa in arm64 x86_64; do
  /usr/bin/arch "-$isa" /usr/bin/python3 -B "$dossier/relire.py" "$archive" | cmp - "$archive/bilan-$isa"
done
git -C ../NovaKernel merge-base --is-ancestor 9c6c996a22343a7ec6fb8ca0547d6c2ee98f5629 618f627e28e6b7d5a372501da6679ef14873dd4d
git merge-base --is-ancestor 9448c86b11ecbdb4c8a6f9f1992c7c926d9517fa f991c2d81d0581bc63c682380f68180b590dbaac
```

## Reconstruction ciblée · Targeted rebuild

**FR** — Sorties neuves privées sous `OS-build/NovaOS` exclusivement. Le fichier d’environnement commun demande les quatre variables ci-dessous. Les chemins LAB et LIM désignent des références préexistantes, inutilisées pour exécuter un firmware. Conserver au moins 30 Gio libres, la fonction `espace` impose une marge de construction. Relever les empreintes des produits avant tout retrait contrôlé. Aucune commande de VM ou d’image. Ne pas publier les sorties de relecture privée.

**EN** — Use fresh private outputs under `OS-build/NovaOS` exclusively. The shared environment requires the four variables below. LAB and LIM name existing references. No firmware is run. Reserve 30 GiB free with the additional build margin enforced by `espace`. Record product hashes before controlled cleanup. No VM or image command. Keep replay output private.

```zsh
set -eu
set -o pipefail
umask 077
t="$(cd ../../.. && pwd -P)"
export LOT="passe-nvme-relecture-$$" ARCHIVE="$t/OS-build/NovaOS/passe-nvme-relecture-$$/preuves"
export LAB="$t/OS-worktrees/tmp/ovmf-net-outils-20261125/venv12/bin/python"
export LIM="$t/OS-archives/historique-worktrees-20261207/preuves-lancement-generique-elf/selection-privee-v_5rasw6/limine-10.8.5.tar.xz"
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
espace
[[ ! -e "$b" && ! -L "$b" ]]
mkdir -p "$a" "$b/tmp" "$CARGO_TARGET_DIR"
assemble f991c2d81d0581bc63c682380f68180b590dbaac "$S"
(cd "$S" && "$py" -B components/novacoreutils.py check)
export DYLD_FALLBACK_LIBRARY_PATH="$("$RUSTC" --print sysroot)/lib"
run "$py" -B "$V/remise_fermee.py" "$b/OS-build/emprunt" --emprunt-nvme > "$a/emprunt.log" 2>&1
run "$py" -B "$V/projection_r05.py" "$t/OS-archives" "$b/OS-build/emprunt" > "$a/r05.log" 2>&1
run "$py" -B "$V/passe_nvme.py" "$a/emprunt.log" "$a/r05.log"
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
 export RUSTFLAGS="-Dunexpected_cfgs"
 run cargo check --release --locked --offline --target x86_64-unknown-none --manifest-path novaOS/Cargo.toml -p novaos --features ethernet-oem-froid-ram
 unset RUSTFLAGS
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

**FR** — Même environnement. Vérifier le manifeste du lot antérieur puis comparer la relecture aux résultats archivés sur chaque ISA. Le lecteur de cette édition inclut les régressions des titres et de l’affectation.

**EN** — Use the same environment. Verify the preceding manifest and compare each replay with the archived result for its ISA. The earlier reader includes the ownership and assignment regressions.

```zsh
espace
assemble 9448c86b11ecbdb4c8a6f9f1992c7c926d9517fa "$b/base"
(cd "$b/base" && "$py" -B components/novacoreutils.py check)
precedent="$t/OS-archives/v025-projection-nvme-1312"
(cd "$precedent"
 echo '6849ad8dea78914eea53de7eab0f13ff0a0312f3ed127d6b3434a7134db27777  MANIFESTE' | shasum -a 256 -c -
 shasum -a 256 -c MANIFESTE >/dev/null)
for isa in arm64 x86_64; do
  /usr/bin/arch "-$isa" /usr/bin/python3 -B "$b/base/novaOS/docs/validation/v025-projection-nvme/relire.py" "$precedent" | cmp - "$precedent/bilan-$isa"
done
espace
```

## Mesures · Measurements

| Contrôle / Check | Darwin ARM64 | x86_64 Rosetta |
|---|---:|---:|
| Emprunt / borrow | 43 | 43 |
| Cas de passe au sein de cette suite / pass cases within that suite | 14 | 14 |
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
| Refus Rust attendus, emprunt puis froid puis continuité / expected Rust rejections | 13 + 7 + 2 | 13 + 7 + 2 |
| Refus inchangés sur dossiers TGP et ALX / unchanged dossier rejections | 40 + 30 | 40 + 30 |

**FR** — Ne pas additionner ces sélections. Le lecteur R05 vérifie une fois 14 copies altérées et six textes avant les deux exécutions. [Le lecteur de réception](relire.py) exige la succession des motifs locaux et globaux, les nombres d’appels, les bornes, le refus de réemploi et l’égalité des mesures entre architectures. Il exécute les 34 mutations du [lecteur de passe](../../../tests/vtd_natif/passe_nvme.py) et les contrôles historiques. Après le défaut de contexte de la première présérie, les 11 cas de la deuxième passent. La troisième ajoute trois cas, la quatrième intègre l’isolation des gardes de compilation. Sur les deux ISA, Rust doit refuser le double déplacement `passe_double` (E0382) et la sortie d’emprunt `passe_echappee` (E0521). R05 est exécuté par son lanceur dédié. La table de deux acquisitions et les deux tests de coopération nécessitant des pièces privées distinctes restent hors de la sélection.

**EN** — The selections overlap. The R05 reader checks 14 altered copies and six text mutations once before both executions. The [acceptance reader](relire.py) checks call counts, outcomes, boundaries and both architecture logs, including 34 pass mutations and the earlier regression checks. After the first preflight exposed a test setup defect, all 11 cases passed on the second. The third added three cases. The fourth isolated test configuration guards. Both architectures must reject moving the same pass twice (E0382) and retaining a callback borrow (E0521). A dedicated runner executes R05. The two-acquisition table and two cooperation tests requiring separate private evidence are excluded.

**FR** — Les quatre profils `ethernet-oem-froid-ram`, `nvme-lab`, `vtd-lab` et `net-q35-lab` ont été contrôlés par typage x86_64-unknown-none, avec 13 exclusions et 48 sélecteurs ABI. Les listes d’avertissements du candidat corrigé et de la coopération concordent avec la base. Le typage du profil fermé rend `unexpected_cfgs` bloquant. Les 70 refus sur dossiers et le veto GM107 sont inchangés. Le périmètre et les tables DMAR d’autres acquisitions restent à leur révision. Aucun rapprochement avec 5725. Le mandat hors ligne exclut l’exécution EFI, les invités, la matrice mémoire et tout essai physique.

**EN** — The four profiles above were type-checked for x86_64-unknown-none, with 13 exclusions and 48 ABI selectors. Their warning lists and the cooperation warning list match the baseline after correction. The closed profile rejects `unexpected_cfgs` at type checking. The 70 dossier rejections and the GM107 veto remain unchanged. Other acquisitions, including scope and DMAR records, retain their own revision and are never joined to 5725. The offline scope excludes EFI execution, guest runs, the guest memory matrix and physical tests.

## Conservation · Retention

**FR** — `OS-archives/v025-passe-nvme-1312` contient 77 pièces au manifeste et occupe 2 824 Kio, manifeste compris. SHA-256 du manifeste `4b6876831947ada4f65e6a436e52a74c38b6b32262532a32aa568c65e2aa0035`. Les deux bilans de relecture ont l’empreinte `9cef72dff1d4c5e16c260b50b9628efba9fedbc495b8c2eba9e2741acf389f07`. Les listes `produits` et `final/produits` identifient les douze exécutables de chaque réception. Les archives privées antérieures restent référencées en place. Les trois assemblages contiennent respectivement 9 359, 9 362 et 9 362 fichiers vérifiés hors reçus.

**EN** — The manifest covers 77 files. The archive uses 2,824 KiB including the manifest. The hashes above identify the manifest and the two matching reader summaries. Files `produits` and `final/produits` identify twelve executables per acceptance run. Earlier private records are referenced in place. The three assemblies contain 9,359, 9,362 and 9,362 checked files excluding receipts.

**FR** — L’audit local de retrait s’est interrompu avant suppression sur une variable de chemin masquée, puis sur la comparaison du premier verrou avec le second produit. `examen-deux-produits.py` contrôle chaque verrou contre son propre commit et son assemblage. Les premières sorties sont conservées. Les contrôles de références, liens, produits et fichiers ouverts ont précédé le retrait du seul lot `OS-build/NovaOS/passe-nvme-1312`, 6 591 856 Kio recensés. Espace libre mesuré sur le volume partagé de 179,76 Gio au départ, 176,13 au minimum et 180,22 à la clôture du manifeste. La variation du volume n’est pas attribuable au seul retrait. Aucun usage de QEMU, verrou absent au dernier contrôle.

**EN** — The local cleanup audit stopped before deletion on a shadowed path variable and again when it compared the first lock to the second product. The corrected audit checks each lock against its own commit and assembly. Initial results are retained. Reference, link, product and open-file checks preceded removal of this task’s temporary outputs alone, accounting for 6,591,856 KiB. Measured shared-volume free space was 179.76 GiB initially, 176.13 GiB at the minimum and 180.22 GiB at manifest closure. The total change cannot be attributed to this cleanup alone. No QEMU use. The lock was absent on the last check.

| Dépôt / Repository | Branches locales / local branches | Références distantes en cache / cached remote refs | Espaces / worktrees |
|---|---:|---:|---:|
| NovaOS | 59 | 1 | 17 |
| NovaKernel | 37 | 1 | 6 |
| NovaDrivers | 8 | 1 | 7 |
| NovaNet | 5 | 0 | 4 |

**FR** — Un chantier actif pour cette tranche. Les trois espaces parallèles propres sont conservés avec leurs branches et les lignées antérieures. Le dépassement des objectifs globaux tient à la préservation des branches historiques, suspendues et des reprises locales sans fusion. La revue de retrait attend une filiation publiée vérifiable. Aucun décompte GitHub en direct dans ce mandat hors ligne.

**EN** — One workstream for this task. The three clean parallel worktrees and earlier lineages were retained. Totals include historical and suspended work and locally integrated changes without branch merges. Removal review requires verifiable published ancestry. Live GitHub counts were outside this offline task.
