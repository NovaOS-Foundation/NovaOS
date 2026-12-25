# Recette et preuves · Reproduction and evidence

13 décembre 2026 · [Décision](README.md) · [Decision](README.en.md)

## Révisions locales · Local revisions

| Composant / Component | Référence / Revision |
|---|---|
| NovaOS départ / baseline | `6b938cf6a6ec2e390bcf92b182fd14b79304c66f` |
| NovaOS mesuré / tested | `167197f5939bb5747178172b6b13dc9d818074f4` |
| NovaKernel départ / baseline | `9abc9382443319f1e8ba5dac765bf50184740447` |
| NovaKernel agent titres_bar / coverage | `4671c9f8c2843849ca98a7eb867524c737bec8e8` |
| NovaKernel agent relais_titres / borrow | `eea0a95afddea9f6530959de20b0a93e9eaec4a0` |
| NovaOS agent preuve_titres / regression tests | `834071dffecdca1826bca0d370aecc5529d5f9ab` |
| NovaKernel intégré / integrated | `928ee657524def2ff503b43b5205fc005991c4f9` |
| NovaDrivers | `7929b2b5ab7454f6ccdde8e34993b20811839247` |
| NovaNet | `bf3f5920e43b8e17a1a4924e844ef6739a362742` |

**FR** — Branche `codex/ethernet-pcie-v025`. Trois agents en parallèle dans des espaces existants. Reprise contrôlée après vérification des parents, sans fusion. L’intégration raccorde la sonde avant/après et les tests de limites, tout en conservant les injections tardives. Seul le verrou NovaKernel change parmi neuf, deux sources sur 252. Les assemblages d’entrée et du candidat comptent 9 340 et 9 342 fichiers vérifiés hors reçus. La remise documentaire suit le produit mesuré.

**EN** — Three agents worked in parallel in existing worktrees. Parent commits were verified and changes applied locally without a branch merge. Integration connects the before/after probe and boundary tests, retaining the late injections. Only the NovaKernel lock changed among nine, with two of 252 sources updated. The baseline and candidate assemblies have 9,340 and 9,342 verified files excluding receipts. The documentation commit follows the tested product.

## Relecture des pièces locales · Offline evidence replay

**FR** — À partir du dépôt NovaOS Foundation de remise, sur le banc Darwin déjà équipé. Les pièces ne quittent pas l’archive privée. Les sommes des originaux privés ne sont pas publiées. La commande vérifie le manifeste avant de relire les résultats. Les relevés optiques existants restent en place.

**EN** — Start in the Foundation NovaOS delivery checkout on the provisioned Darwin host. Evidence stays in the private archive. Private input hashes remain local. Verify the manifest before replay. Existing optical records stay in place.

```zsh
set -eu
set -o pipefail
export PYTHONDONTWRITEBYTECODE=1 GIT_ALLOW_PROTOCOL=file CARGO_NET_OFFLINE=true
archive="$(cd ../../.. && pwd -P)/OS-archives/v025-titres-nvme-1312"
dossier=novaOS/docs/validation/v025-titres-nvme
(cd "$archive"
 echo '9b87aadfea17f9dcda23d03eac6476c3ff4f3225f59f49c3695de2990cb1b324  MANIFESTE' | shasum -a 256 -c -
 shasum -a 256 -c MANIFESTE >/dev/null)
shasum -a 256 -c "$archive/verrous-final"
shasum -a 256 -c "$archive/raccords.sha256"
shasum -a 256 -c "$archive/lecteur.sha256"
(cd ../NovaKernel && shasum -a 256 -c "$archive/noyau.sha256")
for isa in arm64 x86_64; do
  /usr/bin/arch "-$isa" /usr/bin/python3 -B "$dossier/relire.py" "$archive" | cmp - "$archive/bilan-$isa"
done
git -C ../NovaKernel merge-base --is-ancestor 9abc9382443319f1e8ba5dac765bf50184740447 928ee657524def2ff503b43b5205fc005991c4f9
git merge-base --is-ancestor 6b938cf6a6ec2e390bcf92b182fd14b79304c66f 167197f5939bb5747178172b6b13dc9d818074f4
```

## Reconstruction ciblée · Targeted rebuild

**FR** — Sorties neuves privées sous `OS-build/NovaOS` exclusivement. Le fichier d’environnement commun demande les quatre variables ci-dessous. Les chemins LAB et LIM désignent des références préexistantes, inutilisées pour exécuter un firmware. Conserver au moins 30 Gio libres, la fonction `espace` impose une marge de construction. Relever les empreintes des produits avant tout retrait contrôlé. Aucune commande de VM ou d’image. Ne pas publier les sorties de relecture privée.

**EN** — Use fresh private outputs under `OS-build/NovaOS` exclusively. The shared environment requires the four variables below. LAB and LIM name existing references. No firmware is run. Reserve 30 GiB free with the additional build margin enforced by `espace`. Record product hashes before controlled cleanup. No VM or image command. Keep replay output private.

```zsh
set -eu
set -o pipefail
umask 077
t="$(cd ../../.. && pwd -P)"
export LOT="titres-nvme-relecture-$$" ARCHIVE="$t/OS-build/NovaOS/titres-nvme-relecture-$$/preuves"
export LAB="$t/OS-worktrees/tmp/ovmf-net-outils-20261125/venv12/bin/python"
export LIM="$t/OS-archives/historique-worktrees-20261207/preuves-lancement-generique-elf/selection-privee-v_5rasw6/limine-10.8.5.tar.xz"
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
espace
[[ ! -e "$b" && ! -L "$b" ]]
mkdir -p "$a" "$b/tmp" "$CARGO_TARGET_DIR"
assemble 167197f5939bb5747178172b6b13dc9d818074f4 "$S"
(cd "$S" && "$py" -B components/novacoreutils.py check)
export DYLD_FALLBACK_LIBRARY_PATH="$("$RUSTC" --print sysroot)/lib"
run "$py" -B "$V/remise_fermee.py" "$b/OS-build/emprunt" --emprunt-nvme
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
(cd "$b" && shasum -a 256 OS-build/{froid,emprunt,continuite,reservation}/{aarch64,x86_64} OS-build/host/{aarch64,x86_64}/validation OS-build/5u-{aarch64,x86_64})
espace
```

## Contre-exemple et historique · Counterexample and historical replay

**FR** — Dans le même environnement neuf, assembler la base puis ajouter uniquement la sonde sur une copie de travail. L’échec attendu du test ARM64 arrête ce premier script avant Rosetta. Le candidat est vérifié sur les deux ISA. Le lecteur de la base doit relire les quatre traces de l’ancien invité `a02fa8fdade9280b304061cf3fc8fd2bea294661` sans exécuter QEMU. La préparation intermédiaire `pre1` remplace dans une autre copie de la base les six sources désignées par `raccords.sha256` et `noyau.sha256` puis lance le même test. La réception utilise l’assemblage verrouillé du candidat.

**EN** — In the same fresh environment, assemble the baseline and add only the probe to a working copy. The expected ARM64 failure stops that first script before Rosetta. The candidate runs on both architectures. The baseline reader must replay the four traces from the earlier guest `a02fa8fd` without executing QEMU. The preliminary run `pre1` overlays the six sources listed in `raccords.sha256` and `noyau.sha256` on a separate baseline copy and runs the same test. Acceptance uses the locked candidate assembly.

```zsh
espace
assemble 6b938cf6a6ec2e390bcf92b182fd14b79304c66f "$b/base"
(cd "$b/base" && "$py" -B components/novacoreutils.py check)
precedent="$t/OS-archives/v025-titulaire-nvme-1312"
(cd "$precedent"
 echo '1021af3beb3f0e07b30dbebfebd34e36b2bf2fb763185aa749784fb5f753ae10  MANIFESTE' | shasum -a 256 -c -
 shasum -a 256 -c MANIFESTE >/dev/null)
for isa in arm64 x86_64; do
  /usr/bin/arch "-$isa" /usr/bin/python3 -B "$b/base/novaOS/docs/validation/v025-titulaire-nvme/relire.py" "$precedent" | cmp - "$precedent/bilan-$isa"
done
d="$b/OS-build/avant"
[[ ! -e "$d" ]]
cp -cR "$b/base" "$d"
cp "$S/$V/avant_titres.rs" "$d/$V/avant_titres.rs"
printf '\ninclude!("avant_titres.rs");\n' >> "$d/$V/emprunt_nvme.rs"
if (cd "$d" && "$py" -B "$V/remise_fermee.py" "$b/OS-build/test-avant" --emprunt-nvme) > "$a/avant.log" 2>&1; then
  exit 1
fi
grep -F 'titres avec route references=[true, true, true, true, true, true]' "$a/avant.log"
grep -F 'test result: FAILED. 32 passed; 1 failed;' "$a/avant.log"
espace
```

## Mesures · Measurements

| Contrôle / Check | ARM64 | x86_64 Rosetta |
|---|---:|---:|
| Emprunt / borrow | 36 | 36 |
| Sélection froide historique, incluse / cold subset, included | 20 | 20 |
| Continuité réservée / reserved continuity | 1 | 1 |
| Réservation / reservation | 62 | 62 |
| Coopération / cooperation | 70 | 70 |
| 5U ciblé / targeted 5U | 25 | 25 |
| Périmètre Dynabook, décodeurs, tables DMAR / separate archived inputs | 1 + 1 + 1 | 1 + 1 + 1 |
| Refus Rust attendus, emprunt puis froid puis continuité / expected Rust rejections | 10 + 7 + 2 | 10 + 7 + 2 |
| Refus sur dossiers TGP et ALX / dossier rejections | 40 + 30 | 40 + 30 |
| Altérations hors ligne rejetées / rejected offline mutations | 12 | 12 |

**FR** — Par ISA, les 14 cas sous emprunt avec géométrie Q35 représentée donnent une source absente, 10 listes invalides puis 3 couvertures conformes bloquées par la route absente. Chacun appelle une seule fois le superviseur. Les quatre compteurs de passage restent nuls. Sur l’autre témoin, les 8 et 128 découpes de 16 et 32 Kio donnent 136 références avec route, 136 refus sans route et 136 refus par omission de la dernière page. Les bornes inclusives sont exercées sur 32, 48 et 64 bits. Les 22 cas relais, 26 cas de voisin et 19 emprunts incomplets sont inclus dans la sélection, sans addition aux totaux. Les trois tests à entrées privées sont exécutés séparément. Le contrôle de périmètre emploie la sélection froide, commune aux deux suites. Les 40 + 30 verdicts sont identiques à la tranche précédente, veto GM107 conservé. Les profils `ethernet-oem-froid-ram`, `nvme-lab`, `vtd-lab`, `net-q35-lab` sont contrôlés par typage x86_64 avec avertissements. Treize exclusions de construction et les 48 sélecteurs sont vérifiés.

**EN** — Per architecture, the 14 cases with represented Q35 geometry yield one missing source, ten invalid lists and three full covers blocked by the missing route. Each invokes the supervisor once. All four handoff counters stay at zero. In the separate fixture, eight and 128 partitions of 16 and 32 KiB yield 136 references with a route, 136 route failures and 136 rejections for a missing final page. Inclusive ends were exercised at 32, 48 and 64 bits. The 22 handoff cases, 26 neighbor cases and 19 incomplete borrows overlap the selections. Three private-input tests ran separately. The scope test ran on the cold selection shared by both suites. The 40 + 30 outcomes are unchanged and the GM107 veto remains. The four x86_64 profiles above were type-checked with warnings. Thirteen build exclusions and 48 ABI selectors were verified.

**FR** — Aucune nouvelle VM, exécution EFI, commande au stockage ou collecte. Les points 384 Mio, 4, 16, 32, 64 et 128 Gio sont hors mandat. Seule la relecture des mesures Q35 antérieures à 256 Mio confirme sept lectures avec complétion dont six livrées, trois retraits et une quarantaine. Le contrôle Ethernet ajouté ici ne s’exécutait pas dans cet invité.

**EN** — No new VM, EFI execution, storage command or collection. The 384 MiB and 4, 16, 32, 64 and 128 GiB points are outside scope. Only the replay of the earlier 256 MiB Q35 logs confirms seven reads with completions, six delivered, three retirements and one quarantine. That guest did not execute the Ethernet check added here.

## Conservation · Retention

**FR** — 40 pièces dans `OS-archives/v025-titres-nvme-1312`, 1 464 Kio ajoutés. Les deux reçus, les neuf verrous, les douze empreintes de produits dans `produits`, la sonde initiale `avant.log`, `emprunt.log`, les autres journaux et les bilans sont vérifiés. Les originaux privés et les assemblages protégés restent intacts. Contrôle de 34 espaces avant retrait des seuls intermédiaires de cette tranche, 3 708 760 Kio recensés. Espace libre à l’entrée 180,82 Gio, minimum mesuré 178,61, après scellement 180,54. La variation de l’espace du volume partagé ne mesure pas à elle seule les allocations de cette tâche. Verrou absent et aucun processus QEMU aux contrôles. Un seul chantier, trois espaces réutilisés. NovaOS, Kernel, Drivers et Net comptent respectivement 55/32/8/5 branches locales et 17/6/7/4 espaces, conservés pour filiation, suspensions et publication non autorisée. Références distantes en cache 1/1/1/0. Aucun décompte GitHub actualisé hors ligne. Réexaminer ces références lors d’une intégration autorisée.

**EN** — The private archive holds 40 verified records, adding 1,464 KiB. It includes both receipts, all lock hashes, twelve executable hashes in `produits`, the initial failure, acceptance logs and replay summaries. Earlier evidence and protected assemblies were preserved. Checks covered 34 worktrees before removing only this task’s 3,708,760 KiB of intermediates. Free space was 180.82 GiB at entry, 178.61 minimum and 180.54 after sealing. Other activity can affect the shared volume. QEMU and its lock were absent at checks. Three existing worktrees served one workstream. In NovaOS, Kernel, Drivers and Net order, 55/32/8/5 local branches and 17/6/7/4 worktrees remain for lineage, suspended work and pending publication decisions. Cached remote references are 1/1/1/0. Live GitHub counts were not queried. Review at the next authorized integration.
