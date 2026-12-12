# Recette de réception · Acceptance recipe

[FR](README.md) · [EN](README.en.md) · [Résultats et empreintes / Results and hashes](resultats.json)

| Dépôt / Repository | Base | Agent | Intégration mesurée / Measured integration |
|---|---|---|---|
| NovaOS | `d885ee9ecd15f957873bd82b554257f323953234` | `ed83421fc3d4717b9aaecc04689522151d388b00` → `7e814178198be4d92b640ee844a947c5e2937483` | `36352a87a443c42ccd7ffb5b1fbd01f65f30ad07` |
| NovaKernel | `e102bfa0831d94ccbe1266e60394ac49b32ebff0` | CodexDev | `70274da658523e82e1bc1bd2e4d3d20782985655` |
| NovaDrivers | `284fee3846a2845de65911256a4d9ba4e844a11f` | `cbb7a8ef6b012205ee306f9e2845dd2d8855b30a` | `da31bbafbe14391ada6b1535e6b58ec424b2bd8f` |
| NovaNet | `89478d0fb7b2bf7552d6a9f129e5cadb15dc3167` | `425f9403156f4f0105eb644b39018b6b1bf723f2` | `ebe41e8d218c8ae55eb164e582340d5e70cf8ad3` |

FR · Intégration locale sur `codex/ethernet-pcie-v025`. Trois agents en parallèle sur `codex/v025-rx-libre-filtre-1212`, `codex/v025-rx-libre-service-1212` et `codex/v025-rx-libre-pair-1212`. Leurs durées approximatives de 11, 16 et 16 minutes se chevauchent. Reprise contrôlée sans fusion. Fichiers du port et du service identiques aux contributions. Le coordinateur a raccordé le courtier, l’acteur, le réveil et les lanceurs, puis ajusté le lecteur du pair avant exécution. Le refus RX après perte passe par le contrôle du lien et PORTAL. L’ancien motif d’absence de réponse TX n’est plus applicable. Seuls les verrous Kernel, Drivers et Net ont changé. Le commit de ce dossier ajoute documentation et relecture hors ligne.

EN · Local integration on the branch above. The three parallel agents worked on the driver, service and peer branches for approximately 11, 16 and 16 overlapping minutes. Their changes were replayed without merging branches. Port and service files match their contributions. The coordinator connected the broker, actor, wake path and launchers, then adapted the peer reader before execution. RX rejection after loss now checks the link and PORTAL because RX can proceed independently of a TX reply. Only the Kernel, Drivers and Net locks changed. This directory was delivered later with documentation and offline readers.

## Relecture hors ligne / Offline verification

FR · Depuis NovaOS à la remise documentaire, définir `A` comme chemin absolu de la copie privée `OS-archives/v025-rx-libre-1212`. Les lecteurs du dépôt n’importent aucun code depuis l’archive. La commande Git distingue la révision de remise des ELF réellement exécutés. Employer Python avec les assertions activées.

EN · At the NovaOS documentation delivery, set `A` to the absolute path of the private archive above. The repository readers import no archived code. The Git command distinguishes the delivery revision from the measured ELF inputs. Use Python with assertions enabled.

~~~zsh
set -eu
set -o pipefail
D=novaOS/docs/validation/v025-rx-libre
V=novaOS/tests/vtd_natif
git log -1 --format=%H -- "$D"
: ${A:?}
(cd "$A" && echo '653a194b9f68d637d457645e76c4d41245b836229373ed1355a7bd832797131e  MANIFESTE' | shasum -a 256 -c - && shasum -a 256 -c MANIFESTE >/dev/null)
python3 -B "$D/test_verifier.py" "$A"
python3 -B "$V/test_autonome_oem.py"
python3 -B "$D/verifier.py" "$A" | cmp - "$D/resultats.json"
python3 -B "$V/test_autonome_oem.py" "$A/autonome-1" | cmp - "$A/contre-1.json"
python3 -B "$V/test_novanet_oem.py" "$A/novanet-2" | cmp - "$A/contre-2.json"
~~~

| Pièce / Evidence | SHA-256 |
|---|---|
| MANIFESTE · 434 fichiers / files | `653a194b9f68d637d457645e76c4d41245b836229373ed1355a7bd832797131e` |
| resultats.json | `bc161833a07e3716959b6b4b83b885eff1d5e570cbc6bcf08720fb3db9d8ea8c` |
| elf-1/acteur.elf | `39c70c30927892f9871c712205d933fcdf2ececf8157e7ca4a39a3f4e442882d` |
| elf-1/novaos | `9f2c16d42551ed3d53160986774929e7bdc1501b70b5917caf2ad0adc6bfd163` |
| autonome-1/NOVAOS.ELF | `18a752e0e1a955912921598237243e3b92ca5eafd0e57a4f7b84ac0da9b01b25` |

FR · Contrôler dans `autonome-1/<cas>/serie.log` les événements `NOVA source`, `NOVA pression`, `NOVA attente`, `NOVA signal`, `OEM IPC envoi`, `NOVA reveil`, `NOVA perime`, `NOVA fragments` et `OEM bilan`. Les commandes PORTAL, les octets au pair et au destinataire, les descripteurs et les transitions sont rapprochés par [le lecteur du profil](../../../tests/vtd_natif/lire_autonome_oem.py). Les [mutations](../../../tests/vtd_natif/test_autonome_oem.py) et [contre-épreuves du bilan](test_verifier.py) utilisent les journaux sans les modifier. Le [contrôle consolidé](verifier.py) reprend les vérifications de provenance du [lot précédent](../v025-novanet-oem/verifier.py).

EN · Follow those events in each serial log. The profile reader correlates PORTAL operations, peer and recipient bytes, descriptors and transitions. Mutation tests and aggregate checks leave the original logs untouched. The consolidated reader reuses the earlier provenance checks.

## Reproduction du candidat / Reproducing the candidate

FR · Banc privé autorisé uniquement. Partir d’un dépôt propre à la révision mesurée avec les neuf fournisseurs locaux et les outils figés par [env.zsh](../v025-anneaux-invites/env.zsh). Garder `A` en lecture seule. Définir `ARCHIVE` comme nouveau chemin absolu sous OS-archives, `PREFIXE` comme préfixe inédit sous OS-build/NovaOS, `LAB` comme Python EFI qualifié et `LIM` comme archive Limine 10.8.5 qualifiée. Cette recette refait les scénarios. Consigner séparément les empreintes des reconstructions. Le lecteur de la remise vérifie les produits d’origine.

EN · Authorized private lab only. Begin from a clean measured revision with all nine local providers and the pinned tools. Keep `A` read-only. Set `ARCHIVE` to a new absolute path under OS-archives, `PREFIXE` to a new name under OS-build/NovaOS, `LAB` to the qualified EFI Python and `LIM` to the approved Limine 10.8.5 archive. This reproduces the scenarios. Record separate hashes for rebuilt products. The delivery reader verifies the original products.

~~~zsh
set -eu
set -o pipefail
umask 077
: ${A:?} ${ARCHIVE:?} ${PREFIXE:?} ${LAB:?} ${LIM:?}
export ARCHIVE LAB LIM
revue=36352a87a443c42ccd7ffb5b1fbd01f65f30ad07
[[ "$(git rev-parse HEAD)" = "$revue" && -z "$(git status --porcelain)" ]]
[[ "$ARCHIVE" = /*/OS-archives/* && ! -e "$ARCHIVE" && ! -L "$ARCHIVE" ]]
(cd "$A" && echo '653a194b9f68d637d457645e76c4d41245b836229373ed1355a7bd832797131e  MANIFESTE' | shasum -a 256 -c - && shasum -a 256 -c MANIFESTE >/dev/null)
mkdir "$ARCHIVE"
for f in construire.zsh hotes.zsh isolement.zsh filiations.zsh campagne.zsh verifier-serie.zsh verifier-serie.py invites.zsh verifier-vm.py; do
  cp "$A/$f" "$ARCHIVE/$f"
  cmp "$A/$f" "$ARCHIVE/$f"
done
for id in 1 2 3 4; do
  (
    export LOT="$PREFIXE-r$id"
    source novaOS/docs/validation/v025-anneaux-invites/env.zsh
    controle
    espace
    [[ ! -e "$b" && ! -L "$b" ]]
    mkdir "$b" "$b/tmp" "$b/OS-build"
    case "$id" in
      1) profil=oem-autonome; nom=autonome-1
         cas=(rx-{long,coupe-tx,coupe-rx,due}-{tgp,alx}) ;;
      2) profil=oem-novanet; nom=novanet-2
         cas=(nova-{mille,cent,dix,reprise,due}-{tgp,alx}) ;;
      3) profil=net4 ;;
      4) profil=renegociation ;;
    esac
    zsh "$a/construire.zsh" "$revue" "$id" "$profil"
    [[ -d "$S" && ! -L "$S" ]]
    if [[ "$id" = 1 ]]; then
      zsh "$a/hotes.zsh" 1
      zsh "$a/isolement.zsh" 1
      zsh "$a/filiations.zsh" 1
    fi
    if (( id <= 2 )); then
      zsh "$a/campagne.zsh" "$id" "$nom" "${cas[@]}"
      zsh "$a/verifier-serie.zsh" "$id" "$nom" "${cas[@]}"
      if [[ "$id" = 1 ]]; then
        "$py" -B "$V/test_autonome_oem.py" "$a/$nom" > "$a/contre-1.json"
      else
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

FR · Estimer le pic avant exécution et maintenir la réserve de 30 Gio. Le garde du lanceur exige 50 Gio disponibles à ses points de contrôle. Interrompre la suite sur échec. Contrôler les magasins inactifs, les originaux et PK/KEK/db/dbx par démarrage, sous verrou partagé et en série. Seules les initialisations Q35 `certdb=04000000` et `VendorKeysNv=01` sont admises en plus des variables ordinaires prévues. Avant nettoyage, conserver les premiers journaux, les images exécutables des acteurs et noyaux, les commandes, les reçus de provenance, le modèle Limine et les empreintes. Vérifier l’absence de consommateur et de dépendance des images, les copies et le verrou. Les scripts de nettoyage spécifiques au 12 décembre restent exclus de la recette.

EN · Estimate peak use and keep at least 30 GiB free. The launcher checks for 50 GiB at its checkpoints. Stop on failure. Serialize boots under the shared lock. Check the inactive copies, originals and PK/KEK/db/dbx on every boot. Only the two Q35 initializations above are accepted in addition to the approved ordinary variables. Before cleanup preserve the first logs, actor and kernel executables, commands, provenance receipts, Limine template and checksums. Check dependencies, consumers, store removal and lock release. The path-specific cleanup scripts are outside this recipe.

## Réception / Acceptance

| Série / Series | Q35 x86_64 | ArmVirt/GICv2 | Portée / Scope |
|---|---:|---:|---|
| autonome-1 | 8/8 | — | Deux familles, quatre cas / Two families, four cases |
| novanet-2 | 10/10 | — | 10, 100, 1 000 Mbit/s, retour et dette / return and debt |
| net4-3 | 1/1 | 1/1 | 10 scénarios NET4 par ISA / per ISA |
| renegociation-4 | 1/1 | 1/1 | NET4SVC1, 10 cas vitesse et 2 renégociations par ISA / 10 speed cases and 2 renegotiations per ISA |

FR · Les 22 démarrages à 384 Mio ont réussi. L’ancien NovaNet OEM conserve 12 baux, dix rendus et deux conservations sur dette. Les ports logiques multidébits restent distincts des familles OEM. Le profil OEM est limité à Q35. L’essai à petite mémoire couvre le surcoût fixe et l’épuisement de la place du pair. Aucune modification du dimensionnement selon la RAM. Les points 4, 16, 32, 64 et 128 Gio, les autres menus, la série fixe historique de 513 paires et la composition hybride n’ont pas été rejoués. Aucun résultat de performance, de concurrence générale ou d’admission physique.

EN · All 22 boots passed at 384 MiB. The previous NovaNet OEM profile retained its twelve leases, ten returns and two holds on debt. Logical multi-rate ports have separate evidence. OEM runs on Q35 only. The small memory case exercises the fixed overhead and peer capacity limit. No RAM-dependent sizing changed. Other menu entries, 4, 16, 32, 64 and 128 GiB, the historical fixed 513-pair run and the hybrid composition were omitted. No performance, general concurrency or physical admission claim.

FR · Darwin ARM64 et x86_64 sous Rosetta, 80 essais intégrés par ISA, dont 16 pilote RX OEM, huit service autonome et trois de bord. Registre ABI 9 + 5, 48 sélecteurs, filiation 3. Six exclusions de construction attendues pour Arm, admission, collecte, VT-d natif, voisin hybride et NET4. Les essais séparés des agents ne sont pas cumulés avec ces résultats. Les lecteurs ont refusé 1 910 mutations des huit séries nouvelles (722 ordre, 412 champs, 348 octets, 264 comptes de fragments, 164 soldes) et 5 190 des dix témoins. Les coupures et les doublons de fragments sont aussi contrôlés au niveau du canal sur hôte. Quatre tests de bilan et trois du lecteur du pair complètent ces rejets.

EN · Darwin ARM64 and x86_64 under Rosetta passed 80 integrated tests each, including 16 OEM RX driver, eight autonomous service and three boundary checks. ABI checks passed 9 + 5 tests with 48 selectors, and ancestry passed three. Six expected build exclusions covered Arm, admission, collection, native VT-d, hybrid neighbour and NET4. Agent suites are reported separately from the integrated counts. Readers rejected 1,910 mutations of the new traces (722 ordering, 412 fields, 348 bytes, 264 fragment counts, 164 settlements) and 5,190 of the older controls. Hosts also checked cut and duplicate fragments at the channel. Four aggregate and three peer reader tests complement these rejections.

## Produits et incidents / Products and incidents

FR · Les dix comparaisons de témoins avec `6a279ac0de6f534c7087308cf06e9f4fba3b643b` ont la même entrée et au moins un segment chargé différent. Dans les quatre noyaux NET4 et service, seul le segment en lecture seule change. Le code et les données de lecture des acteurs diffèrent. Pour le noyau OEM témoin, les segments exécutable, en lecture seule et dernier inscriptible diffèrent. Les binaires exacts ont donc été rejoués par scénario. Le nouveau profil autonome n’avait pas d’équivalent antérieur. Les différences détaillées sont conservées dans `comparaisons.json`. Aucune explication unique attribuée au compilateur.

EN · All ten control products compared with the revision above retained their entry points and differed in at least one load segment. Only the read-only segment changed in the four NET4 and service kernels. Actor code and read-only data changed. The previous OEM profile's new kernel differed in executable, read-only and final writable segments. The exact products were therefore exercised by scenario. The autonomous profile had no earlier equivalent. The archive retains the segment comparisons without attributing all differences to one compiler effect.

FR · Pendant la suppression des informations de débogage, `rust-objcopy` a reçu SIGABRT faute de chargement de `libLLVM.dylib`. La compilation a abouti. La passe Q35 explicite `llvm-objcopy --strip-all` a réussi et les produits chargés ont été vérifiés. Aucun changement de configuration. Le contrôle initial du nombre de verrous a été corrigé pour comparer numériquement la sortie de `wc`. L’examen des nouveaux lecteurs a tenu compte de leur absence de l’index avant ajout. Aucun échec fonctionnel du candidat pendant cette campagne.

EN · During removal of debug information, `rust-objcopy` received SIGABRT because `libLLVM.dylib` could not load. Compilation completed. The separate Q35 `llvm-objcopy --strip-all` step succeeded and the loaded products were checked. No configuration change. Lock counting was corrected to compare the numeric output of `wc`. Review accounted for new readers still outside the index before staging. No functional failure occurred on this candidate.

## Conservation et clôture / Retention and closeout

FR · 428 pièces vérifiées avant retrait puis 434 au manifeste final. Le contrôle a parcouru 933 liens, 337 QCOW et les configurations proches, sans dépendance détectée. Les 22 images temporaires et les intermédiaires de cette campagne ont été retirés. Les quatre projections de 9 117 fichiers et leur référence de 9 115 fichiers ont été rapprochées des objets Git et des reçus, puis retirées après contrôle des processus. Les six assemblages et la référence protégés du mandat précédent sont intacts. Aucun magasin temporaire restant. Banc libre.

EN · 428 files checked before cleanup and 434 in the final manifest. The scan covered 933 links, 337 QCOW files and nearby configurations with no detected dependency. All 22 temporary images and the campaign intermediates were removed. The four 9,117-file projections and 9,115-file reference matched Git objects and receipts and were removed after process checks. Six protected assemblies and the earlier reference remain intact. No temporary variable store remains. The lab was released.

| Mesure / Measurement | Valeur / Value |
|---|---|
| Espace libre initial, minimum relevé, sortie après nettoyage / Initial, minimum sampled, after cleanup | 249,32 / 242,91 / 248,59 Gio |
| Pic supplémentaire prévu / Estimated additional peak | 20 Gio |
| OS-build avant et après / Before and after | 10 470 932 Kio |
| Archive du lot après manifeste / Campaign archive including manifest | 118 524 Kio |
| Archives OS cumulées / Total OS archives | environ 134,8 Gio |

| Dépôt / Repository | Branches locales, worktrees, références distantes en cache / Local branches, worktrees, cached remote refs |
|---|---|
| NovaOS | 16 / 15 / 1 |
| NovaKernel | 6 / 5 / 1 |
| NovaDrivers | 8 / 7 / 1 |
| NovaNet | 5 / 4 / 0 |

FR · Environ 45 minutes actives sur 180 à la clôture, coordination et vérifications comprises. Un chantier d’intégration actif. Les trois arbres parallèles propres gardent les contributions non publiées et leur filiation. Les chantiers antérieurs et suspensions restent en place. Aucun relevé GitHub en direct. Les archives dépassent le budget initial de 100 Gio. Revoir les dépendances avant toute décision de retrait historique.

EN · Approximately 45 of 180 active minutes at closeout including coordination and checks. One active integration effort. The three clean parallel worktrees preserve unpublished work and ancestry. Earlier and suspended work was left intact. No live GitHub count was taken. Archives exceed the initial 100 GiB budget. Review dependencies before deciding on historical removal.
