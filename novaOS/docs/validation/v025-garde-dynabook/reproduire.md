# Recette et preuves · Reproduction and evidence

13 décembre 2026 · [Décision](README.md) · [Decision](README.en.md)

## Révisions locales · Local revisions

| Composant / Component | Référence / Revision |
|---|---|
| NovaOS départ / baseline | `5e2dd1527c606ce4efca72c601deebbd3e63f5f6` |
| NovaOS mesuré / tested | `fa239c96c0861d05b6402a5fcb83fbb7499d432b` |
| NovaKernel départ / baseline | `4dec9206961e1ce57b4f006e70539a66006f75be` |
| NovaKernel agent périmètre / scope agent | `37c32c4db089d05a38f07ffccf5fa19a6c22a83f` |
| NovaKernel intégré / integrated | `90435b0556ae388681c90ea957f8511f334472bc` |
| NovaDrivers | `7929b2b5ab7454f6ccdde8e34993b20811839247` |
| NovaNet | `bf3f5920e43b8e17a1a4924e844ef6739a362742` |

**FR.** Branche `codex/ethernet-pcie-v025`. Contrats et plateforme ont travaillé en lecture seule sur les bases. Périmètre a réutilisé un espace isolé, branche `codex/v025-perimetre-dynabook-1312`. Même parent et même arbre entre son commit et la reprise locale. Seul `physical_dma.rs` change côté fournisseur. Seul verrou modifié sur neuf, NovaKernel. Assemblages contrôlés de 9 307 puis 9 309 fichiers, sans compter les deux fichiers du reçu de construction. La remise suivante documente les résultats, elle ne désigne pas un nouveau binaire.

**EN.** Development branch `codex/ethernet-pcie-v025`. Contract and platform reviewers used read-only baselines. The scope agent reused an isolated checkout on `codex/v025-perimetre-dynabook-1312`. Its commit and the local integration share a parent and identical trees. Only `physical_dma.rs` changed in the supplier. Only the NovaKernel lock changed among nine. Checked assemblies contain 9,307 and 9,309 files excluding the two receipt files. Subsequent documentation does not designate a new binary.

## Relecture des pièces locales · Offline evidence replay

**FR.** À partir du dépôt NovaOS Foundation de remise, sur le banc Darwin déjà équipé. Les pièces ne quittent pas l’archive privée. Les sommes des originaux privés ne sont pas publiées. La commande vérifie le manifeste avant de relire les résultats. Les relevés optiques existants restent en place.

**EN.** Start in the Foundation NovaOS delivery checkout on the provisioned Darwin host. Evidence stays in the private archive. Private input hashes remain local. Verify the manifest before replay. Existing optical records stay in place.

```zsh
set -eu
set -o pipefail
export PYTHONDONTWRITEBYTECODE=1 GIT_ALLOW_PROTOCOL=file CARGO_NET_OFFLINE=true
archive="$(cd ../../.. && pwd -P)/OS-archives/v025-garde-dynabook-1312"
dossier=novaOS/docs/validation/v025-garde-dynabook
(cd "$archive"
 echo '5b6d2c7d750d87027d5f4d9227014e5964d19726967fdfb18a70feabb47d385c  MANIFESTE' | shasum -a 256 -c -
 shasum -a 256 -c MANIFESTE >/dev/null)
shasum -a 256 -c "$archive/raccords.sha256"
(cd ../NovaKernel && shasum -a 256 -c "$archive/noyau.sha256")
for isa in arm64 x86_64; do
  /usr/bin/arch "-$isa" /usr/bin/python3 -B "$dossier/relire.py" "$archive" | cmp - "$archive/bilan-$isa"
done
git -C ../NovaKernel diff --exit-code 37c32c4db089d05a38f07ffccf5fa19a6c22a83f 90435b0556ae388681c90ea957f8511f334472bc
```

## Reconstruction ciblée · Targeted rebuild

**FR.** Sorties neuves privées sous `OS-build/NovaOS` exclusivement. Le fichier d’environnement commun demande les quatre variables ci-dessous. Les chemins LAB et LIM désignent des références préexistantes, inutilisées pour exécuter un firmware. Conserver au moins 30 Gio libres, la fonction `espace` impose une marge de construction. Relever les empreintes des produits avant tout retrait contrôlé. Aucune commande de VM ou d’image. Ne pas publier les sorties de relecture privée.

**EN.** Use fresh private outputs under `OS-build/NovaOS` exclusively. The shared environment requires the four variables below. LAB and LIM name existing references. No firmware is run. Reserve 30 GiB free with the additional build margin enforced by `espace`. Record product hashes before controlled cleanup. No VM or image command. Keep replay output private.

```zsh
set -eu
set -o pipefail
umask 077
t="$(cd ../../.. && pwd -P)"
export LOT="garde-dynabook-relecture-$$" ARCHIVE="$t/OS-build/NovaOS/garde-dynabook-relecture-$$/preuves"
export LAB="$t/OS-worktrees/tmp/ovmf-net-outils-20261125/venv12/bin/python"
export LIM="$t/OS-archives/historique-worktrees-20261207/preuves-lancement-generique-elf/selection-privee-v_5rasw6/limine-10.8.5.tar.xz"
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
espace
[[ ! -e "$b" && ! -L "$b" ]]
mkdir -p "$a" "$b/tmp" "$CARGO_TARGET_DIR"
assemble fa239c96c0861d05b6402a5fcb83fbb7499d432b "$S"
(cd "$S" && "$py" -B components/novacoreutils.py check)
run "$py" -B "$V/remise_fermee.py" "$b/OS-build/froid" --prise-froide
run "$py" -B "$V/perimetre_dynabook.py" "$t/OS-archives" "$b/OS-build/froid" >"$a/perimetre.log"
run "$py" -B "$V/remise_fermee.py" "$b/OS-build/continuite"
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
 export DYLD_FALLBACK_LIBRARY_PATH="$("$RUSTC" --print sysroot)/lib"
 run cargo check --release --locked --offline --target x86_64-unknown-none --manifest-path novaOS/Cargo.toml -p novaos --features ethernet-oem-froid-ram
 run "$py" -B "$V/test_exclusions_remise.py" --froid
)
espace
```

## Mesures · Measurements

| Contrôle / Check | Darwin ARM64 | Darwin x86_64 Rosetta |
|---|---:|---:|
| Projection froide intégrée / integrated cold projection | 14 | 14 |
| Relecture Dynabook isolée / separate Dynabook replay | 1 | 1 |
| Refus Rust attendus / expected compiler rejections | 7 | 7 |
| Continuité réservée / reserved continuity | 1 | 1 |
| Coopération / cooperation | 70 | 70 |
| DMAR privée et trajets / private DMAR and paths | 2 | 2 |
| Tests du lecteur des plateformes / platform reader tests | 9 | 9 |
| Refus TGP, ALX et veto GM107 / TGP, ALX refusals and GM107 veto | 40 + 30, oui | 40 + 30, yes |

**FR.** Les trois épreuves marquées ignorées dans les passes génériques nécessitent des entrées privées. Elles sont exécutées séparément. Les deux ISA relisent les mêmes pièces. Typage du consommateur x86_64 sans système invité et 13 exclusions de construction, dont AArch64. Registre ABI, 9 + 5 tests et 48 sélecteurs. Aucun changement de chemin de réservation, de Live ou d’activation. Les démarrages de [l’édition antérieure](../v025-froid-invite/README.md) restent à leur révision. Aucune nouvelle VM ni variation mémoire, aucun menu, appel EFI, accès PC ou USB, aucune image ou qualification de trafic. Le nouveau contrôle est privé, appelé sur hôte, non alimenté dans le profil invité historique.

**EN.** Three tests skipped in generic runs require private inputs. Each ran separately. Both ISAs replay the same records. The bare-metal x86_64 consumer was type-checked with 13 rejected build compositions including AArch64. ABI checks passed 9 + 5 tests and retained 48 selectors. Reservation, Live and activation paths are unchanged. [Earlier boots](../v025-froid-invite/README.en.md) stay at their own revision. No VM, memory sweep, boot menu, EFI call, physical or USB access, image or traffic test. The private control ran on hosts and has no provider in the historical guest profile.

SHA-256 · projection froide / cold projection

| Pièce / Item | Empreinte / Digest |
|---|---|
| ARM64 | `1bc31c66d2eacfa1ee6d181c9fe5d393f9511fbaee17f74599279e9d35c49c54` |
| x86_64 | `cd9e00fe820731b337425fa6ef79d259f8ac06a4858a9f02b504d3f79359ce8c` |
| Bloc / block `remise_froide` | `0c7dd66596bab0262a97bcb542ef4eac18380066bfa7c09ae6e285e711358335` |
| Source NovaKernel `physical_dma.rs` | `deed2ccbc4c08b3d277472e0947d199b57c16a451733fa28252bf7498af14536` |

## Incidents et portée · Incidents and scope

**FR.** `pre1.log` conserve E0659 dans le test ajouté, le nom Fonction importé par deux jokers désignait aussi un cas de refus. Imports explicites. `pre2.log` et `agent/direct1.log` reproduisent deux erreurs de la première proposition locale. L’accord des listes acceptait le NVMe sous un autre maître. La comparaison ne vérifiait pas le chevauchement de sa plage avec la dernière page du BAR réseau. Les deux cas sont refusés, la plage adjacente est admise. `pre1.diff` et `pre2.diff` permettent de retrouver les versions antérieures dans une copie isolée du candidat. `agent/direct2.log`, `pre3.log`, `froid.log` et `perimetre.log` attestent les contrôles corrigés. Aucun commit antérieur identifié comme fautif. Le premier typage a réussi avec un avertissement historique de réduction des symboles du script de construction hôte. `rust-objcopy` ne trouvait pas libLLVM.dylib. La reprise sur cible neuve avec la bibliothèque du même compilateur limitée au processus a réussi sans cet avertissement. Aucun réglage persistant.

**EN.** `pre1.log` records E0659 in the new test. Wildcard imports exposed both a type and a refusal case called Fonction. Explicit imports fixed it. `pre2.log` and `agent/direct1.log` reproduce two errors in the first local draft. Matching lists allowed a different master for NVMe, and the neighbour range could overlap the last NIC BAR page. Both fail now and the adjacent range passes. `pre1.diff` and `pre2.diff` recover the draft versions in an isolated candidate copy. `agent/direct2.log`, `pre3.log`, `froid.log` and `perimetre.log` verify the fixes. No earlier faulty commit identified. Initial typing succeeded with a historical host build-script stripping warning. `rust-objcopy` could not locate libLLVM.dylib. A fresh check using the compiler's own library for that process succeeded without this warning. No persistent setting changed.

## Bornes et clôture · Limits and closeout

**FR.** Les effectifs 4, 21, 18 et 10 décrivent R05. Le noyau découvre les ensembles et les compare sous emprunt, sans tableau dimensionné sur le Dynabook. Le contrôle réutilise le budget du décodeur VT-d et de la chronique. Erreur, épuisement ou lacune bloquent la comparaison. L’index IRQ inférieur à 256 est la géométrie du profil partagé (5U `remise_plateforme.rs` L689, 1293–1295), sans généralisation. La limite de 16 384 octets est celle de la relecture DMAR existante, avec refus au-delà. Aucune mesure de pile invitée.

Les journaux `espace` et `retrait` des deux lots précédents ont été relus après contrôle de leurs manifestes. Le relevé `variations` reproduit les bornes, en UTC. Les points 229,78 et 182,68 Gio communiqués représentent une baisse globale de 47,10 Gio. Les séries archivées ne sont pas strictement synchrones avec les CR. De 05:27:22 à 05:52:43 le volume passe de 229,78 à 206,00 Gio, puis à 200,04 à 05:59:53 et 182,75 à 06:30:03. Il perd donc déjà 5,96 Gio entre les deux séries. Les deux temporaires retirés occupaient 3 963 864 et 7 184 084 Kio et leurs chemins sont absents. Les deux archives représentent 2 564 et 28 096 Kio, soit 29,94 Mio en tout. Les données disponibles n’attribuent pas la baisse au projet. Les différences globales de `df` ne mesurent pas l’espace exclusif des copies et ne permettent pas d’en désigner la cause.

Environ 26 minutes communes sur 180, trois agents simultanés (environ 3, 4 et 13 minutes incluses). Un chantier. NovaOS, NovaKernel, NovaDrivers et NovaNet ont respectivement 50/22/8/5 branches locales, 17/6/7/4 espaces et 1/1/1/0 références distantes locales. Nombre GitHub actuel inconnu hors ligne. Espaces historiques et suspendus conservés en attente de vérification des filiations publiées et de leurs dépendances. Aucun nouvel espace. Aucune VM ni verrou détenu. 182,67 Gio libres à l’entrée du journal, minimum coordinateur 181,58 et agent 181,20, 191,29 avant retrait et 192,26 au scellement. Le premier examen a arrêté le nettoyage sur un avertissement SMB de `lsof`. Contrôle du volume local distinct pour chaque fichier, recoupement des chemins ouverts par le compte, des liens et scripts de 34 espaces, puis retrait du seul temporaire du lot de 4 488 156 Kio. Aucun geste sur Time Machine. Nouvelle archive de 1 224 Kio, 47 pièces vérifiées. Total local 135,83 Gio au-delà du repère de 100 Gio. Conserver les preuves historiques et réexaminer leurs dépendances avec leurs responsables avant tout retrait.

**EN.** Counts 4, 21, 18 and 10 describe R05. The kernel discovers and compares borrowed sets without Dynabook-sized arrays. It keeps existing VT-d parser and history budgets. An error, exhaustion or a gap prevents agreement. IRQ indices below 256 reflect the shared profile geometry (5U `remise_plateforme.rs` L689, 1293–1295). The existing DMAR replay rejects input above 16,384 bytes. No guest stack measurement.

The previous two `espace` and `retrait` logs were checked against their manifests. See `variations` for UTC samples. The reported drop from 229.78 to 182.68 GiB is 47.10 GiB across the volume. Archived samples and reports have slightly different timestamps. Free space fell from 229.78 to 206.00 GiB between 05:27:22 and 05:52:43, then 200.04 at 05:59:53 and 182.75 at 06:30:03. This includes 5.96 GiB between runs. Both removed temporary directories (3,963,864 and 7,184,084 KiB) remain absent. The archives occupy 2,564 and 28,096 KiB, 29.94 MiB combined. Local evidence cannot attribute the decrease to the project. Global `df` differences cannot isolate the space exclusively owned by copies or establish a cause.

About 26 shared minutes out of 180, three parallel agents (approximately 3, 4 and 13 minutes included). One workstream. In NovaOS, NovaKernel, NovaDrivers and NovaNet order, 50/22/8/5 local branches, 17/6/7/4 checkouts and 1/1/1/0 cached remote references. Current GitHub counts unknown offline. Historical and suspended work awaits publication ancestry and dependency review. No new checkout. No VM or lock held. Free space 182.67 GiB at log entry, coordinator minimum 181.58 and agent minimum 181.20, 191.29 before removal and 192.26 at sealing. A `lsof` SMB warning stopped the initial cleanup check. Verified every file on the separate local volume, cross-checked open paths for the account, links and scripts across 34 checkouts, then removed only this run’s 4,488,156 KiB scratch tree. No Time Machine intervention. Added 1,224 KiB, 47 verified evidence files. Local archives total 135.83 GiB, above the 100 GiB guideline. Preserve historical evidence pending dependency review with its owners.
