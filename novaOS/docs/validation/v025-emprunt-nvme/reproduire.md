# Recette et preuves · Reproduction and evidence

13 décembre 2026 · [Décision](README.md) · [Decision](README.en.md)

## Révisions locales · Local revisions

| Composant / Component | Référence / Revision |
|---|---|
| NovaOS départ / baseline | `597140a3be3e0a951fcd6351bc9febca4872c904` |
| NovaOS mesuré / tested | `cee1643f668ffc11ab0541c51016a69fb5a3259e` |
| NovaKernel départ / baseline | `d4efd1dc4a90b3fe6a98ae231a30e9e24cde44c3` |
| NovaKernel agent source NVMe / source agent | `f7e28a56ad4e0199277272803e5fb41401bbb97d` |
| NovaKernel agent bail / lease agent | `7293983ca7c7add27bf69511837d6a9bef0c8ad8` |
| NovaOS agent réception / acceptance agent | `5ea120bf47aa1bdc7b481a43a2434cd87bb652d8` |
| NovaKernel intégré / integrated | `ef70e4e4ce7614cf43fd6e49e8433cf14bc1a556` |
| NovaDrivers | `7929b2b5ab7454f6ccdde8e34993b20811839247` |
| NovaNet | `bf3f5920e43b8e17a1a4924e844ef6739a362742` |

**FR** — Branche `codex/ethernet-pcie-v025`. Trois agents en parallèle dans trois espaces existants. Reprise locale des trois contributions de parents vérifiés, sans fusion. L'intégrateur a raccordé le domaine à `Superviseur::observer` et aux tests du relais. Sur neuf verrous, seul NovaKernel change, dont trois sources sur 252. Les assemblages d'entrée et du candidat comptent 9 325 et 9 329 fichiers vérifiés hors reçus. La remise documentaire suit le produit mesuré.

**EN** — Three agents worked in parallel in existing checkouts. The coordinator verified their parent commits, applied the changes locally without merging branches and connected the domain to `Superviseur::observer` and the handoff tests. Only the NovaKernel lock changed among nine, with three of 252 sources updated. The baseline and candidate assemblies contain 9,325 and 9,329 verified files excluding receipts. The documentation commit follows the tested product.

## Relecture des pièces locales · Offline evidence replay

**FR** — À partir du dépôt NovaOS Foundation de remise, sur le banc Darwin déjà équipé. Les pièces ne quittent pas l’archive privée. Les sommes des originaux privés ne sont pas publiées. La commande vérifie le manifeste avant de relire les résultats. Les relevés optiques existants restent en place.

**EN** — Start in the Foundation NovaOS delivery checkout on the provisioned Darwin host. Evidence stays in the private archive. Private input hashes remain local. Verify the manifest before replay. Existing optical records stay in place.

```zsh
set -eu
set -o pipefail
export PYTHONDONTWRITEBYTECODE=1 GIT_ALLOW_PROTOCOL=file CARGO_NET_OFFLINE=true
archive="$(cd ../../.. && pwd -P)/OS-archives/v025-emprunt-nvme-1312"
dossier=novaOS/docs/validation/v025-emprunt-nvme
(cd "$archive"
 echo '8d2c5089400f64e9a42d69e4bd0107634316a84abdd6ded92e7c75288b2781c9  MANIFESTE' | shasum -a 256 -c -
 shasum -a 256 -c MANIFESTE >/dev/null)
shasum -a 256 -c "$archive/verrous-final"
shasum -a 256 -c "$archive/raccords.sha256"
(cd ../NovaKernel && shasum -a 256 -c "$archive/noyau.sha256")
for isa in arm64 x86_64; do
  /usr/bin/arch "-$isa" /usr/bin/python3 -B "$dossier/relire.py" "$archive" | cmp - "$archive/bilan-$isa"
done
git -C ../NovaKernel merge-base --is-ancestor d4efd1dc4a90b3fe6a98ae231a30e9e24cde44c3 ef70e4e4ce7614cf43fd6e49e8433cf14bc1a556
git merge-base --is-ancestor 597140a3be3e0a951fcd6351bc9febca4872c904 cee1643f668ffc11ab0541c51016a69fb5a3259e
```

## Reconstruction ciblée · Targeted rebuild

**FR** — Sorties neuves privées sous `OS-build/NovaOS` exclusivement. Le fichier d’environnement commun demande les quatre variables ci-dessous. Les chemins LAB et LIM désignent des références préexistantes, inutilisées pour exécuter un firmware. Conserver au moins 30 Gio libres, la fonction `espace` impose une marge de construction. Relever les empreintes des produits avant tout retrait contrôlé. Aucune commande de VM ou d’image. Ne pas publier les sorties de relecture privée.

**EN** — Use fresh private outputs under `OS-build/NovaOS` exclusively. The shared environment requires the four variables below. LAB and LIM name existing references. No firmware is run. Reserve 30 GiB free with the additional build margin enforced by `espace`. Record product hashes before controlled cleanup. No VM or image command. Keep replay output private.

```zsh
set -eu
set -o pipefail
umask 077
t="$(cd ../../.. && pwd -P)"
export LOT="emprunt-nvme-relecture-$$" ARCHIVE="$t/OS-build/NovaOS/emprunt-nvme-relecture-$$/preuves"
export LAB="$t/OS-worktrees/tmp/ovmf-net-outils-20261125/venv12/bin/python"
export LIM="$t/OS-archives/historique-worktrees-20261207/preuves-lancement-generique-elf/selection-privee-v_5rasw6/limine-10.8.5.tar.xz"
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
espace
[[ ! -e "$b" && ! -L "$b" ]]
mkdir -p "$a" "$b/tmp" "$CARGO_TARGET_DIR"
assemble cee1643f668ffc11ab0541c51016a69fb5a3259e "$S"
(cd "$S" && "$py" -B components/novacoreutils.py check)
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
 for profil in nvme-lab vtd-lab net-q35-lab; do
   espace
   run cargo check --release --locked --offline --target x86_64-unknown-none --manifest-path novaOS/Cargo.toml -p novaos --features "$profil"
 done
)
(cd "$b" && shasum -a 256 OS-build/{froid,emprunt,continuite,reservation}/{aarch64,x86_64} OS-build/host/{aarch64,x86_64}/validation)
espace
```

## Mesures · Measurements

| Contrôle / Check | Darwin ARM64 | Darwin x86_64 Rosetta |
|---|---:|---:|
| Emprunt, projection hôte / borrowed view, host projection | 29 | 29 |
| Cas du nouveau raccord inclus / included new cases | 19 | 19 |
| Sélection froide historique / historical cold selection | 20 | 20 |
| Scénarios inclus dans les deux sélections / cases in both selections | 22 + 26 | 22 + 26 |
| Refus Rust attendus, emprunt puis historique / expected compiler rejections | 9 / 7 | 9 / 7 |
| Continuité réservée / reserved continuity | 1 | 1 |
| Réservation / reservation | 62 | 62 |
| Coopération / cooperation | 70 | 70 |
| Décodage des trajets isolé / separate paths replay | 1 | 1 |
| Refus TGP, ALX et veto GM107 / TGP, ALX refusals and GM107 veto | 40 + 30, oui | 40 + 30, yes |

**FR** — Les 29 tests incluent les 20 historiques, trois tests d'emprunt dont un à 19 cas, les deux témoins d'inventaire PCI et de table DMAR fictive et quatre contrôles du format VT-d. Les deux refus de compilation supplémentaires E0506 concernent la modification de l'état du domaine et celle du bail pendant un emprunt encore utilisé. Les trois prévalidations donnent 23, 29 et 29 succès par ISA. Les dix sources de la troisième sont identiques au candidat. Les deux premières différences se réappliquent sur cette base. Les lecteurs historiques sont réutilisés tels quels. Le [lecteur](relire.py) exige la correspondance des champs, du motif et des compteurs et rejette onze mutations hors ligne.

**EN** — The 29 tests include the 20 historical checks, three borrow tests including one with 19 cases, two existing PCI and mock DMAR checks and four VT-d format checks. Two additional compile failures E0506 prevent domain state and lease replacement while the view is still in use. Preflight results were 23, 29 and 29 passes per ISA. All ten sources in the third run match the candidate. Both earlier diffs can be reapplied. The [reader](relire.py) reuses the historical readers unchanged, checks fields, refusal reason and counters and rejects eleven offline mutations.

**FR** — `cargo check` sur x86_64 nu pour `ethernet-oem-froid-ram`, `nvme-lab`, `vtd-lab` et `net-q35-lab`, respectivement 19, 5, 5 et 6 avertissements. Treize compositions froides rejetées. ABI inchangée, 48 sélecteurs et 9 + 5 contrôles réussis. Les deux sélections froides laissent de côté la relecture privée des acquisitions Dynabook. Le test de coopération omet deux entrées privées par défaut. Seule celle des trajets est réexécutée via `trajets.py`. Les contrôles privés antérieurs de périmètre et DMAR restent à [leur révision](../v025-voisin-froid/reproduire.md). Aucun nouvel inventaire P25. Le mandat hôte exclut toute VM, matrice mémoire invitée, exécution EFI, image et commande physique. Les résultats passifs de e61efb0e conservent leur portée initiale.

**EN** — Bare x86_64 type checks covered the four profiles above with 19, 5, 5 and 6 warnings respectively. Thirteen incompatible cold combinations rejected. ABI unchanged with 48 selectors and 9 + 5 successful checks. Both cold selections skip the private Dynabook acquisitions. Cooperation skips two private inputs by default. Only the path check was run separately with `trajets.py`. Earlier private scope and DMAR checks remain tied to [their original revision](../v025-voisin-froid/reproduire.md). No new P25 inventory. The host-only scope excludes VMs, guest RAM configurations, EFI execution, images and physical commands. The passive e61efb0e results retain their original scope.

## Empreintes et clôture · Hashes and closure

| SHA-256 | Pièce / Item |
|---|---|
| `39d05329a8df6014956a1c845226b0f6e9d63d35ca706127f258106ed0591bab` | emprunt ARM64 |
| `22f940b5521c2b98deb26e785f32045c80c5d5d452a6d138d2366807df3b0bb1` | emprunt x86_64 |
| `6badb9a279ab772c3f6369707f8108ed596c327dde11725f724e50e57884fd16` | froid ARM64 |
| `7b7293a56d0793841f75078a31baf5eb7df098cd5dfc45d3ffa8fd4052d474fc` | froid x86_64 |
| `83f6a900b4a2e89c9aa6b461cc4a0378aea381e1c24d9839fcfe94d82f1dce22` | nvme_domain.rs |
| `9e38d0afcd22c703d37fa2446e56abf1b91b5cb49e3bad625df6c8aa8b431b1f` | vtd_lab.rs |
| `10af2d0130ba8491683b6d02c5577dc90c97df7ddfa7a13e2f7fe94c1dcab6f0` | physical_dma.rs |
| `a793c79d534693e5fc770c2995682e68e0f9c120fdc3409728eeeb8a6f591cd2` | novakernel.lock.json |
| `8d2c5089400f64e9a42d69e4bd0107634316a84abdd6ded92e7c75288b2781c9` | MANIFESTE, 37 pièces / items |

**FR** — Archive privée `OS-archives/v025-emprunt-nvme-1312`, 1 540 Kio ajoutés. Les dix empreintes d'exécution figurent dans `produits`. Voir `emprunt.log`, `froid.log`, `cooperation.log`, `trajets.log`, `abi`, `types-*.log`, `inventaire-local` et `retrait`. Deux contrôles des dépendances sur 34 espaces avant retrait vérifié de 4 572 504 Kio d'intermédiaires du seul lot. Disponibilité initiale journalisée 189,38 Gio, minimum 186,95, après scellement 188,89. La variation de l'espace libre sur le volume partagé diffère de la taille des fichiers retirés. Archives totales 135,83 Gio, au-dessus du budget initial de 100 Gio. Conserver les preuves protégées jusqu'à la revue de leurs dépendances. Aucun processus ni verrou QEMU constaté à la clôture du banc.

**EN** — Private evidence added 1,540 KiB in the directory above. The `produits` file records ten executable hashes. Dependencies were checked twice across 34 checkouts before verified removal of 4,572,504 KiB of this run's intermediates. Recorded free space was initially 189.38 GiB, at least 186.95 throughout sampling and 188.89 after sealing. Shared volume changes can differ from removed file sizes. Total archives are 135.83 GiB, above the 100 GiB initial budget. Preserve protected evidence pending dependency review. No QEMU process or lock observed at closure.

| Dépôt / Repository | Branches locales / local | Suivis GitHub locaux / cached refs | Espaces / checkouts |
|---|---:|---:|---:|
| NovaOS | 53 | 1 | 17 |
| NovaKernel | 28 | 1 | 6 |
| NovaDrivers | 8 | 1 | 7 |
| NovaNet | 5 | 0 | 4 |

**FR** — Un chantier dans cette tranche. Les trois branches agents `codex/v025-source-nvme-1312`, `codex/v025-bail-nvme-1312` et `codex/v025-controle-emprunt-1312` conservent leur filiation. Aucun nouvel espace. Les autres travaux et suspensions restent en place, dans l'attente des contrôles de publication et de retrait. Nombre actuel de branches GitHub inconnu hors ligne. Aucune fusion ni opération distante.

**EN** — One workstream for this tranche. The three agent branches above retain their lineage. No new checkout. Other work and suspensions remain in place pending publication and removal checks. Current remote branch counts are unknown offline. No merge or remote operation.
