# Recette et preuves · Reproduction and evidence

13 décembre 2026 · [Décision](README.md) · [Decision](README.en.md)

## Révisions locales · Local revisions

| Composant / Component | Référence / Revision |
|---|---|
| NovaOS départ / baseline | `6fa71f6a5c3eaca579144365e969e273b4bb9528` |
| NovaOS mesuré / tested | `0f22ec779cd371ac3f8e479524227aa17774285c` |
| NovaKernel départ / baseline | `4589d816df5a367c1bf0b11b37342c5058dc6261` |
| NovaKernel agent contrat / contract agent | `3a318c57ca2ecc54f5e78950b67238a812cb0851` |
| NovaKernel agent raccord / integration agent | `da79fb698af68795f752c03db9a5fb0ba92a11af` |
| NovaOS agent réception / acceptance agent | `9eeb71c8e9ead0b7bc11da7d6fcbd07c87989efe` |
| NovaKernel intégré / integrated | `d4efd1dc4a90b3fe6a98ae231a30e9e24cde44c3` |
| NovaDrivers | `7929b2b5ab7454f6ccdde8e34993b20811839247` |
| NovaNet | `bf3f5920e43b8e17a1a4924e844ef6739a362742` |

**FR.** Branche `codex/ethernet-pcie-v025`. Trois agents en parallèle dans trois espaces réutilisés. Deux apports de même parent dans deux fichiers NovaKernel. Reprise contrôlée sans fusion, raccord du superviseur au relais dans NovaOS. Seul le verrou NovaKernel change parmi les neuf, pour 2 sources sur 252. Les assemblages d'entrée et du candidat comptent 9 319 et 9 321 fichiers vérifiés, hors reçus. La remise documentaire suit le produit mesuré.

**EN.** Three parallel agents reused three isolated checkouts. Both kernel patches start from the same parent and affect separate files. The coordinator applied the changes locally on the branch above and wired the supervisor into the NovaOS handoff. No merge. Only the NovaKernel lock changed among nine, updating two of 252 sources. The baseline and candidate assemblies contain 9,319 and 9,321 verified files excluding receipts. The documentation commit follows the tested product.

## Relecture des pièces locales · Offline evidence replay

**FR.** À partir du dépôt NovaOS Foundation de remise, sur le banc Darwin déjà équipé. Les pièces ne quittent pas l’archive privée. Les sommes des originaux privés ne sont pas publiées. La commande vérifie le manifeste avant de relire les résultats. Les relevés optiques existants restent en place.

**EN.** Start in the Foundation NovaOS delivery checkout on the provisioned Darwin host. Evidence stays in the private archive. Private input hashes remain local. Verify the manifest before replay. Existing optical records stay in place.

```zsh
set -eu
set -o pipefail
export PYTHONDONTWRITEBYTECODE=1 GIT_ALLOW_PROTOCOL=file CARGO_NET_OFFLINE=true
archive="$(cd ../../.. && pwd -P)/OS-archives/v025-voisin-froid-1312"
dossier=novaOS/docs/validation/v025-voisin-froid
(cd "$archive"
 echo '4b38cc9606518668bc916182ca5b529069cd68b7649f8027e8a6076c81b8833c  MANIFESTE' | shasum -a 256 -c -
 shasum -a 256 -c MANIFESTE >/dev/null)
shasum -a 256 -c "$archive/verrous-final"
shasum -a 256 -c "$archive/raccords.sha256"
(cd ../NovaKernel && shasum -a 256 -c "$archive/noyau.sha256")
for isa in arm64 x86_64; do
  /usr/bin/arch "-$isa" /usr/bin/python3 -B "$dossier/relire.py" "$archive" | cmp - "$archive/bilan-$isa"
done
git -C ../NovaKernel merge-base --is-ancestor 4589d816df5a367c1bf0b11b37342c5058dc6261 d4efd1dc4a90b3fe6a98ae231a30e9e24cde44c3
git merge-base --is-ancestor 6fa71f6a5c3eaca579144365e969e273b4bb9528 0f22ec779cd371ac3f8e479524227aa17774285c
```

## Reconstruction ciblée · Targeted rebuild

**FR.** Sorties neuves privées sous `OS-build/NovaOS` exclusivement. Le fichier d’environnement commun demande les quatre variables ci-dessous. Les chemins LAB et LIM désignent des références préexistantes, inutilisées pour exécuter un firmware. Conserver au moins 30 Gio libres, la fonction `espace` impose une marge de construction. Relever les empreintes des produits avant tout retrait contrôlé. Aucune commande de VM ou d’image. Ne pas publier les sorties de relecture privée.

**EN.** Use fresh private outputs under `OS-build/NovaOS` exclusively. The shared environment requires the four variables below. LAB and LIM name existing references. No firmware is run. Reserve 30 GiB free with the additional build margin enforced by `espace`. Record product hashes before controlled cleanup. No VM or image command. Keep replay output private.

```zsh
set -eu
set -o pipefail
umask 077
t="$(cd ../../.. && pwd -P)"
export LOT="voisin-froid-relecture-$$" ARCHIVE="$t/OS-build/NovaOS/voisin-froid-relecture-$$/preuves"
export LAB="$t/OS-worktrees/tmp/ovmf-net-outils-20261125/venv12/bin/python"
export LIM="$t/OS-archives/historique-worktrees-20261207/preuves-lancement-generique-elf/selection-privee-v_5rasw6/limine-10.8.5.tar.xz"
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
espace
[[ ! -e "$b" && ! -L "$b" ]]
mkdir -p "$a" "$b/tmp" "$CARGO_TARGET_DIR"
assemble 0f22ec779cd371ac3f8e479524227aa17774285c "$S"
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
 run /usr/bin/arch "-$isa" "$exe" --test-threads=1 garde:: reprise_native:: perimetre_commun racine_partagee journal_efi_reprises unite_conservee_groupe remise_froide_isole rtps_sans_tes aucune_ecriture_sur_heritage remise_plateforme:: refus_si_sata_change politique_ne_peut_preter domaine_partage_alias deux_sens_alias_et_limites_decodeur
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
(
out="$b/OS-build/ressources"
[[ ! -e "$out" ]]
mkdir "$out"
for module in pci_inventory; do
 printf '#[path = "%s/novaOS/kernel/src/hardware/%s.rs"] pub mod %s;\n' "$S" "$module" "$module" > "$out/$module.rs"
 for cpu in aarch64 x86_64;do
   isa=$cpu; [[ "$cpu" != aarch64 ]]||isa=arm64
   exe="$out/$module-$cpu"
   run "$RUSTC" --edition=2024 --target "$cpu-apple-darwin" -Coverflow-checks=yes --test "$out/$module.rs" -o "$exe"
   lipo -verify_arch "$isa" "$exe"
   run /usr/bin/arch "-$isa" "$exe" --test-threads=1
 done
done
sysroot="$("$RUSTC" --print sysroot)"
export CARGO_TARGET_DIR="$out/types" DYLD_FALLBACK_LIBRARY_PATH="$sysroot/lib"
run cargo check --release --locked --offline --target x86_64-unknown-none --manifest-path novaOS/Cargo.toml -p novaos --features nvme-lab
)
(cd "$b" && shasum -a 256 OS-build/{froid,continuite,reservation}/{aarch64,x86_64} OS-build/5u-{aarch64,x86_64} OS-build/host/{aarch64,x86_64}/validation OS-build/ressources/pci_inventory-{aarch64,x86_64})
espace
```

## Mesures · Measurements

| Contrôle / Check | Darwin ARM64 | Darwin x86_64 Rosetta |
|---|---:|---:|
| Projection froide intégrée / integrated cold projection | 20 | 20 |
| Relais historique, cas inclus / historic handoff cases | 22 | 22 |
| Voisin NVMe, cas inclus / NVMe neighbour cases | 26 | 26 |
| Inventaire PCI / PCI inventory | 19 | 19 |
| Réservation / reservation | 62 | 62 |
| Sélection 5U / 5U selection | 25 | 25 |
| Relecture Dynabook isolée / separate Dynabook replay | 1 | 1 |
| Refus Rust attendus / expected compiler rejections | 7 | 7 |
| Continuité réservée / reserved continuity | 1 | 1 |
| Coopération / cooperation | 70 | 70 |
| DMAR privée et trajets / private DMAR and paths | 2 | 2 |
| Tests du lecteur des plateformes / platform reader tests | 9 | 9 |
| Refus TGP, ALX et veto GM107 / TGP, ALX refusals and GM107 veto | 40 + 30, oui | 40 + 30, yes |

**FR.** Les 22 et 26 scénarios sont inclus dans deux des 20 tests à froid. Les contrôles privés ignorés par défaut ont leur relecture séparée. Le lecteur rejette neuf altérations de scénario, borne ou motif. La deuxième prévalidation a révélé E0659 dans le nouveau test `hors_bar`. Deux imports globaux exposaient la structure `Unite` et une variante du même nom. Le chemin qualifié vers `natif::Unite` lève l'ambiguïté. Premier échec avant commit, conservé dans `pre2.log` et `pre2.diff`. La troisième prévalidation et le candidat intégré passent, y compris les deux tests directs de limites et de traductions. Les six sources de la troisième prévalidation correspondent au candidat. Les différences des deux premiers essais sont réapplicables sur cette base.

**EN.** Two of the 20 cold tests include the 22 historical and 26 NVMe cases. Private checks skipped by default ran separately. The reader rejects nine mutations of cases, boundaries or reasons. The second preflight exposed E0659 in the new `hors_bar` test. Two wildcard imports brought both the `Unite` struct and a variant with the same name into scope. A qualified reference to `natif::Unite` fixed it before commit. The first failure and source delta are retained in `pre2.log` and `pre2.diff`. The third preflight and integrated candidate passed, including both direct boundary and translation tests. All six preflight sources match the candidate. The two earlier deltas can be applied to that baseline.

**FR.** Contrôle de types seulement pour `ethernet-oem-froid-ram` et `nvme-lab` sur x86_64 nu, respectivement 19 et 5 avertissements. Treize compositions froides rejetées. Registre ABI de 48 sélecteurs, 9 + 5 tests réussis. Aucun invité, aucune matrice mémoire ni essai EFI, conformément au périmètre hôte. Les résultats de l'image passive e61efb0e restent attachés à sa révision. Aucune modification du Live, de NovaFS, des pilotes ou de l'installateur.

**EN.** Bare x86_64 type checks only for `ethernet-oem-froid-ram` and `nvme-lab`, with 19 and 5 warnings respectively. Thirteen incompatible cold combinations rejected. ABI registry unchanged at 48 selectors, 9 + 5 checks passed. The host-only scope excludes guest runs, guest memory sizes and EFI execution. Passive image e61efb0e retains its original results. Live, NovaFS, drivers and installer unchanged.

## Empreintes et clôture · Hashes and closure

| SHA-256 | Pièce / Item |
|---|---|
| `13d13e63551412c28db125c74b2997d3ddd21aaa31bce08677db5fecae5e51dc` | froid ARM64 |
| `15f688ea9c0a06611ce3136ebe32e38c839d8de3b42bfe96cfa3c868ace3d579` | froid x86_64 |
| `76e72fd07ede99f15fc924ead643e1e26ad01f74041a122089cdcd513a439b07` | remise_plateforme.rs |
| `4e415bbe9e7ecb80d38bca442c129af31b41a25da4f99744d68d8ce11054d567` | physical_dma.rs |
| `626deb36e52984496ee26444a206987072c0acbfbd25c6d7d5199ae905a945b9` | novakernel.lock.json |
| `4b38cc9606518668bc916182ca5b529069cd68b7649f8027e8a6076c81b8833c` | MANIFESTE, 48 pièces / items |

**FR.** Archive privée `OS-archives/v025-voisin-froid-1312`, 1 424 Kio ajoutés. Les 12 empreintes d'exécution figurent dans `produits`. Voir `froid.log`, `perimetre.log`, `pci_inventory-*.log`, `5u-*.log`, `cooperation.log`, `trajets.log`, `abi`, `inventaire-local` et `retrait`. Contrôle des dépendances sur 34 espaces puis retrait vérifié de 4 459 164 Kio d'intermédiaires du seul lot. Espace libre à l'entrée 190,01 Gio, minimum journalisé 187,62, après scellement 189,47. L'espace du volume partagé varie indépendamment de la taille des fichiers retirés. Archives totales 135,83 Gio, supérieures à l'objectif de 100 Gio. Conserver les preuves protégées jusqu'à la revue de leurs dépendances. Aucun processus ni verrou QEMU constaté à la clôture du banc.

**EN.** Private evidence added 1,424 KiB at the path above. The `produits` file records all 12 executable hashes. Dependencies were checked across 34 checkouts before verified removal of 4,459,164 KiB of this run's intermediates. Available space at entry was 190.01 GiB, recorded minimum 187.62, after sealing 189.47. Shared volume changes can differ from removed file sizes. Total archives are 135.83 GiB, above the 100 GiB target. Preserve protected evidence pending dependency review. No QEMU process or lock observed at closure.

| Dépôt / Repository | Branches locales / local | Suivis GitHub locaux / cached refs | Espaces / checkouts |
|---|---:|---:|---:|
| NovaOS | 52 | 1 | 17 |
| NovaKernel | 26 | 1 | 6 |
| NovaDrivers | 8 | 1 | 7 |
| NovaNet | 5 | 0 | 4 |

**FR.** Un seul chantier pour cette tranche. Les trois branches agents `codex/v025-{ensembles,continuite,reception}-nvme-1312` sont conservées pour filiation. Aucun nouvel espace. Les autres travaux et suspensions restent en place, sans démonstration de publication ni de retrait autorisé. Nombre de branches distantes actuel inconnu hors ligne. Aucune fusion, aucun envoi distant.

**EN.** One workstream for this tranche. The three agent branches above retain their lineage. No new checkout. Other work and suspensions remain in place pending publication and removal checks. Current remote branch counts are unknown offline. No merge or remote operation.
