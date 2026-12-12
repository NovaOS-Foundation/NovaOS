# Recette de réception · Acceptance recipe

[FR](README.md) · [EN](README.en.md) · [Résultats et empreintes / Results and hashes](resultats.json)

| Dépôt / Repository | Base | Agent | Intégration mesurée / Measured integration |
|---|---|---|---|
| NovaOS | `1b29a74f29dd4c852496b9d6ccc3ffd1535ced5b` | `afe6f39339ddd4535e54f147851aae5e24cb53aa` → `8dd426e9ea31a58e6cc02433c69d4d67a445f8c5` | `7f489631038c7d8ffaa294267a8e16f1623f281e` → `6a279ac0de6f534c7087308cf06e9f4fba3b643b` |
| NovaKernel | `538b59e2d5f925ea639db92b02c34201b05f60a9` | CodexDev | `29b78f60816c1b3c97ade8154d01f66b495bec3b` → `e102bfa0831d94ccbe1266e60394ac49b32ebff0` |
| NovaDrivers | `737aa6dd804f31622ef28ba944988be757d8fe10` | `036b22eceb039a4b90ab704b24a88849979ab16e` | `284fee3846a2845de65911256a4d9ba4e844a11f` |
| NovaNet | `49ce100194e023f55b8c1f25c69ec48801125ae6` | `e99cb9257fda2d963007e0e12754e560713b7a95` | `89478d0fb7b2bf7552d6a9f129e5cadb15dc3167` |

FR · Branche d’intégration locale `codex/ethernet-pcie-v025`. Les trois agents ont travaillé en parallèle, sans VM, respectivement dans `codex/v025-novanet-filtre-1212`, `codex/v025-novanet-service-1212` et `codex/v025-novanet-pair-1212`. Reprise contrôlée des changements sans fusion. Fichiers du filtre et du service identiques aux contributions. Le coordinateur a raccordé l’acteur, le noyau et les lanceurs, rendu `Octets` visible dans la caisse pour tracer la remise et mis à jour les seuls verrous Kernel, Drivers et Net. La remise contenant ce dossier est documentaire. Pour retrouver sa révision, utiliser la commande ci-dessous depuis la remise. Conserver la distinction entre remise et produits exécutés.

EN · Local integration branch `codex/ethernet-pcie-v025`. Three parallel agents with no VM access worked on the filter, service and peer branches listed above. Controlled replay of changes without merging branches. Filter and service files match their contributions. The coordinator connected the actor, kernel and launchers, made `Octets` crate-visible for delivery traces and updated only the Kernel, Drivers and Net locks. The delivery commit containing this directory is documentary. Use the command below at delivery to distinguish it from the measured revision.

## Relecture hors ligne / Offline verification

FR · À la remise documentaire dans NovaOS. `A` désigne la copie privée vérifiée de `OS-archives/v025-novanet-oem-1212`. Les deux commandes de test ne lancent aucune VM. Le vérificateur utilise les lecteurs du dépôt et ne charge aucun code depuis l’archive. Vérifier le manifeste avant toute utilisation des recettes privées.

EN · Run from the NovaOS documentation delivery. Set `A` to the verified private archive named above. Neither test launches a VM. The verifier uses repository readers and imports no archive code. Verify the manifest before using any private recipes.

~~~zsh
set -eu
set -o pipefail
D=novaOS/docs/validation/v025-novanet-oem
V=novaOS/tests/vtd_natif
git log -1 --format=%H -- "$D"
: ${A:?}
(cd "$A" && echo '8911d7763b8d7553432273de34fc0c5d73a8088181e13d01c511c35aaeab7017  MANIFESTE' | shasum -a 256 -c - && shasum -a 256 -c MANIFESTE >/dev/null)
python3 -B "$D/test_verifier.py"
python3 -B "$V/test_novanet_oem.py"
python3 -B "$D/verifier.py" "$A" | cmp - "$D/resultats.json"
python3 -B "$V/test_novanet_oem.py" "$A/novanet-2" | cmp - "$A/contre-2.json"
~~~

| Pièce / Evidence | SHA-256 |
|---|---|
| MANIFESTE · 588 fichiers / files | `8911d7763b8d7553432273de34fc0c5d73a8088181e13d01c511c35aaeab7017` |
| resultats.json | `5937256aaff50a8b1ac6e26c1e626e53b89e2ff29a691575790b8bb2470ba90d` |
| elf-2/novaos | `b18aec26f7ea76906fc5fd430b6e15ffaa5f94a5efc2f9a088eb4b7f7bd56ef3` |
| novanet-2/NOVAOS.ELF | `3dbf7454193efcf7b8f85f48774c5935128b7029edfe6662d570c8abd595881d` |
| elf-2/acteur.elf | `f15917fe3cac474a5848ee55282a46f93eb1587bdbeb5733c45a0302a7a1b706` |
| novanet-1/nova-mille-tgp/serie.log | `29641cf67895a905abf9e2acfb6a7fdc03639eb9f8830aceb23e36edd3d2628d` |
| contre-2.json | `8249f8d5ee12a0e01c9c60d533bd848e0b53cafd56473fb0f938cd8854faa9f6` |

## Reproduction du candidat / Reproducing the candidate

FR · Recette réservée au banc privé autorisé. À partir du dépôt intégrateur propre déjà positionné sur la révision mesurée, avec les neuf fournisseurs locaux et les outils figés par [env.zsh](../v025-anneaux-invites/env.zsh). `A` reste en lecture seule. Définir `ARCHIVE` comme chemin absolu inédit sous OS-archives, `PREFIXE` comme nom inédit de compilation sous OS-build/NovaOS, `LAB` comme Python EFI qualifié et `LIM` comme archive Limine 10.8.5 qualifiée. Les recettes privées copient les preuves hors des assemblages. Utiliser uniquement les scripts listés ici. `phase.zsh` et `nettoyage-controle.py` sont des pièces d’incident exclues de la recette. Ne pas déplacer les assemblages. Une nouvelle compilation produit ses propres empreintes.

EN · Authorized private lab only. Start from the clean integration repository already on the measured revision, with nine local suppliers and the tools pinned by env.zsh. Keep `A` read-only. Set `ARCHIVE` to a new absolute path under OS-archives, `PREFIXE` to a new build name under OS-build/NovaOS, `LAB` to the qualified EFI Python and `LIM` to the qualified Limine 10.8.5 archive. Use only the private scripts listed below. The two incident scripts named above are excluded. Preserve assemblies in place. Record separate hashes for a new build.

~~~zsh
set -eu
set -o pipefail
umask 077
: ${A:?} ${ARCHIVE:?} ${PREFIXE:?} ${LAB:?} ${LIM:?}
export ARCHIVE LAB LIM
revue=6a279ac0de6f534c7087308cf06e9f4fba3b643b
[[ "$(git rev-parse HEAD)" = "$revue" && -z "$(git status --porcelain)" ]]
[[ "$ARCHIVE" = /*/OS-archives/* && ! -e "$ARCHIVE" && ! -L "$ARCHIVE" ]]
mkdir "$ARCHIVE"
for f in construire.zsh hotes.zsh isolement.zsh filiations.zsh campagne.zsh verifier-serie.zsh verifier-serie.py invites.zsh verifier-vm.py; do
  cp "$A/$f" "$ARCHIVE/$f"
  cmp "$A/$f" "$ARCHIVE/$f"
done
for id in 2 3 4 5 6; do
  (
    export LOT="$PREFIXE-r$id"
    source novaOS/docs/validation/v025-anneaux-invites/env.zsh
    controle
    espace
    [[ ! -e "$b" && ! -L "$b" ]]
    mkdir "$b" "$b/tmp" "$b/OS-build"
    case "$id" in
      2) profil=oem-novanet; nom=novanet-2
         cas=(nova-{mille,cent,dix,reprise,due}-{tgp,alx}) ;;
      3) profil=oem; nom=oem-3; cas=(trames-{tgp,alx}) ;;
      4) profil=oem-auto; nom=oem-auto-4; cas=(auto-{mille,descente}-{tgp,alx}) ;;
      5) profil=net4 ;;
      6) profil=renegociation ;;
    esac
    zsh "$a/construire.zsh" "$revue" "$id" "$profil"
    [[ -d "$S" && ! -L "$S" ]]
    if [[ "$id" = 2 ]]; then
      zsh "$a/hotes.zsh" 2
      zsh "$a/isolement.zsh" 2
      zsh "$a/filiations.zsh" 2
      for cpu in aarch64 x86_64; do
        run "$RUSTC" --edition=2024 --target "$cpu-apple-darwin" --test "$V/bords_novanet.rs" -O -o "$b/OS-build/assemble-$cpu"
        isa=$cpu
        [[ "$cpu" != aarch64 ]] || isa=arm64
        /usr/bin/arch "-$isa" "$b/OS-build/assemble-$cpu"
      done
    fi
    if (( id <= 4 )); then
      zsh "$a/campagne.zsh" "$id" "$nom" "${cas[@]}"
      zsh "$a/verifier-serie.zsh" "$id" "$nom" "${cas[@]}"
      if [[ "$id" = 2 ]]; then
        "$py" -B "$V/test_novanet_oem.py" "$a/$nom" > "$a/contre-2.json"
      fi
    else
      zsh "$a/invites.zsh" "$id" "$profil"
      "$py" -B "$a/verifier-vm.py" "$a" "$id" "$profil"
    fi
    controle
  )
done
~~~

FR · Garantir au moins 30 Gio libres, estimer le pic avant toute campagne, arrêter si un contrôle échoue. Chaque lanceur prend le verrou partagé, utilise sa copie inactive, vérifie les originaux et PK/KEK/db/dbx avant et après chaque démarrage, retire la copie puis libère le verrou. Les seules initialisations Q35 admises restent `certdb=04000000` et `VendorKeysNv=01`. Contrôler à la sortie le retrait, les processus, les dépendances des images et les preuves archivées, y compris après un échec. Supprimer uniquement les dérivés vérifiés du nouveau lot. Les scripts de retrait propres aux chemins du lot du 12 décembre ne sont pas réutilisables.

EN · Estimate peak use first, keep 30 GiB free and stop on failed checks. Launchers use the shared lock and inactive copies, check originals and PK/KEK/db/dbx around each boot, remove the copy and release the lock. Only the two Q35 initializations above are allowed. Check removal, processes, image dependencies and archived evidence even on failure. Remove only verified derivatives of the new run. Do not reuse the path-specific removal scripts.

## Réception et incidents / Acceptance and incidents

- FR · Darwin ARM64 et x86_64 sous Rosetta, par ISA, 3 statut, 3 service multidébit, 5 service OEM, 4/6/10 NET4 fixe/automatique/renégociation, 3/7/12 OEM fixe/automatique/NovaNet et 2 tests de bord. Dialogues de lien fixe et automatique. Pair testé séparément sur les deux ISA. Registre 9 + 5, 48 sélecteurs, 3 filiations, neuf verrous et 6 exclusions de construction (Arm, admission, diagnostic, VT-d natif, hybride et NET4). 70 refus PCIe et veto GM107 conservés, sans nouvelle campagne physique.
- EN · Per Darwin ARM64 and Rosetta x86_64 run, 3 status, 3 service renegotiation, 5 OEM service, 4/6/10 fixed/automatic/renegotiating NET4, 3/7/12 fixed/automatic/NovaNet OEM and 2 boundary tests. Fixed and automatic link checks. Separate dual-ISA peer tests. Registry 9 + 5, 48 selectors, 3 ancestry checks, nine locks and 6 build exclusions (Arm, admission, diagnostic, native VT-d, hybrid and NET4). All 70 PCIe refusals and the GM107 veto remain in force.
- FR · Dix nouveaux Q35 et six témoins Q35 (trames fixes sur les deux familles, automatique à 1 000 et descente sur chacune). Deux témoins supplémentaires par ISA invitée, NET4 et NET4SVC1, sur Q35 et ArmVirt/GICv2. Au total, 18 Q35 et 2 ArmVirt réussis après correction. Le disque de démarrage Q35 est VirtIO-blk. Les profils OEM n’existent pas sur Arm. Les 12 ELF bruts des témoins, noyaux et acteurs, diffèrent dans au moins un segment chargé des références `e7285990` ou `66edfe22`, avec mêmes entrées respectives. Détail dans `comparaisons.json`. Aucune équivalence binaire générale ni attribution de cause au compilateur. Les 4/16/32/64/128 Gio, le menu ordinaire, 82574L, hybride et séries 513 restent non rejoués. Le changement porte sur l’enveloppe, le filtre et les acteurs privés, sans changement du dimensionnement générique ni des mécanismes de tour, de démarrage ordinaire ou de stockage.
- EN · Ten new Q35 boots and six OEM controls (fixed frames, automatic gigabit and downshift per family). Two more controls per guest ISA, NET4 and NET4SVC1 on Q35 and ArmVirt/GICv2. Total after correction, 18 Q35 and 2 ArmVirt passes. Q35 boot uses VirtIO-blk. OEM is x86-only. All 12 raw control kernel and actor ELFs differ in at least one loaded segment from `e7285990` or `66edfe22` with unchanged respective entry points. See `comparaisons.json`. No general binary equivalence or compiler attribution. The 4/16/32/64/128 GiB runs, ordinary boot menu, 82574L, hybrid and 513-round tests were omitted because generic sizing, ring wrapping, ordinary boot and storage mechanisms were unchanged. Previous evidence stays at its original revision.
- FR · E0463 avec le compilateur Homebrew sans la cible requise. Reprise avec la chaîne stable préinstallée. Import FRAME inutilisé dans une variante, condition corrigée et compilation sous refus des avertissements. Alerte SIGABRT de `rust-objcopy` au retrait des symboles, libLLVM absente. Construction release réussie et passe distincte `llvm-objcopy` contrôlée. Le premier lecteur d’archive a confondu source et copie enrôlée. Une seconde faute de chemin (`bords/bords-x86_64.sha256`) a été corrigée en utilisant `bords/x86_64.sha256`. Les deux relectures concordent. Les incidents initiaux sont conservés.
- EN · Homebrew lacked the required target (E0463). The preinstalled stable toolchain worked. The unused FRAME import was made conditional and checked with warnings denied. A `rust-objcopy` SIGABRT during symbol stripping reported missing libLLVM. Release compilation succeeded and the separate `llvm-objcopy` pass was checked. The verifier now distinguishes the enrolled copy from the original and uses the actual host manifest filename. Independent rereads agree. Initial incidents are retained.

## Conservation / Retention

FR · Refus du contrôle automatique de `phase.zsh 1 novanet-1 candidat` qui aurait déplacé l’assemblage contrôlé. Aucune relance de ce script. Les six `system` et `reference` restent sur place (5,61 Gio) jusqu’à décision de retrait et vérification de leurs consommateurs. 584 pièces contrôlées avant retrait ciblé. 10 images de la première préparation, puis 20 images et les intermédiaires vérifiés retirés. Aucun magasin temporaire restant. Le relevé recense 337 QCOW et 933 liens sans dépendance détectée. Espace libre à l’entrée 257,94 Gio, minimum relevé 248,18 Gio, après retrait 249,99 Gio. OS-build 9,99 Gio. Archive du lot 145 672 Kio. Les archives OS cumulées représentent 134,69 Gio. La revue du budget initial de 100 Gio reste ouverte, aucune archive historique supprimée.

EN · Automatic review denied the first phase script because it would have moved the controlled assembly. It was never retried. Six system assemblies and the reference remain in place (5.61 GiB) pending a removal decision and dependency checks. 584 items checked before targeted removal. Ten initial images followed by 20 later images and verified temporary outputs removed. No temporary variable store retained. The scan found no dependency among 337 QCOW files and 933 links. Free space was 257.94 GiB at entry, 248.18 GiB minimum observed, 249.99 GiB after removal. OS-build 9.99 GiB. This archive uses 145,672 KiB. Total OS archives use 134.69 GiB. Review against the initial 100 GiB budget remains open. Historical archives are intact.

| Dépôt / Repository | Branches locales / Local branches | Worktrees | Références distantes en cache / Cached remote refs |
|---|---:|---:|---:|
| NovaOS | 15 | 14 | 1 |
| NovaKernel | 6 | 5 | 1 |
| NovaDrivers | 7 | 6 | 1 |
| NovaNet | 4 | 3 | 0 |

FR · Un chantier d’intégration. Les trois nouveaux arbres propres conservent les contributions non publiées et leur filiation. Les autres chantiers et suspensions n’ont pas été modifiés. Le nombre réel de branches GitHub n’a pas été vérifié, aucun accès distant autorisé. Le temps des agents est inclus dans la fenêtre commune. Du démarrage à 15 h 41 UTC au contrôle documentaire à 16 h 34 UTC, environ 53 minutes sur 180. Les volets filtre, service et pair ont respectivement utilisé environ 18 min 30, 15 et 31 minutes en parallèle. Le compte rendu final inclut le commit et la remise.

EN · One integration effort. Three clean new worktrees keep unpublished contributions and ancestry recoverable. Other work and suspensions were preserved. Live GitHub branch counts were not checked because remote access was excluded. Agent time is included in the common window. About 53 of the 180 minutes elapsed from 15:41 UTC through documentation checks at 16:34 UTC. Filter, service and peer work overlapped for about 18 min 30 s, 15 min and 31 min respectively. The final report includes commit and delivery time.
