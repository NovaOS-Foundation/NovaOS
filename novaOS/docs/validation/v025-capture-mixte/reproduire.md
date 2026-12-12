# Capture OEM · Recette FR/EN · Acceptance recipe

[FR](README.md) · [EN](README.en.md) · [JSON](resultats.json) · [Lecteur hors ligne / Offline reader](verifier.py)

## Références · Revisions

| Dépôt / Repository | Entrée / Base | Produit mesuré / Measured source |
|---|---|---|
| NovaOS | `7142f14cf67b8870d4ff6975169bf48bfa0c8d80` | `24d2d218aac8a0e9d3471670b4702a1b6c1eba36` |
| NovaKernel | `4efb8463ea67d2aa363840ee2202a8664c144d96` | `be51c64025ca9e56079e624824bd52813a0d8a81` |
| NovaDrivers | `3ccb5f0c3de6202dc599861cb7264b2215062b93` | `7929b2b5ab7454f6ccdde8e34993b20811839247` |
| NovaNet | `f821372f76c44f89a065c9a6647e17bbfa3eb38b` | `bf3f5920e43b8e17a1a4924e844ef6739a362742` |

- NovaKernel · Port `5045bf8ed2fb1977bd746579954e07ce5a4ade8c`, journal `4a8c68114e961d085270189b6cca2a467ae8ae52`. Branches sœurs depuis le même parent, fichiers identiques à leur reprise. Sibling branches, both files integrated byte for byte.
- NovaOS · lecteur / reader `8987741833f435ab7b6bfe10d7d2e85972e13d45`. Le raccord vérifie aussi la trace intercalée ALX et les mutations associées. Integration additionally checks the interleaved ALX trace and its mutations.
- Témoin antérieur / previous control · NovaOS `90b8f80d58a33a2002a2bd8284529ade61f3e712`, lecteurs / readers `4d82684b895bec63b0a6954f18f4a0b3d98c3a51`. Les anciens résultats restent à leurs révisions. Historical results retain those revisions.

## Relecture · Offline checks

Depuis le dépôt intégrateur à la remise documentaire, avec les archives privées du projet montées en lecture seule. La commande vérifie les empreintes, les cinq produits, les deux témoins hybrides, les séries et les mutations. Elle ne démarre aucune VM et ne charge aucun script des archives.

Run from the integrator’s documentation revision with the private project archives available read-only. This checks hashes, five products, two hybrid witnesses, traces and mutations. It launches no VM and executes no archived scripts.

```zsh
set -eu
set -o pipefail
export PYTHONDONTWRITEBYTECODE=1
t=$(cd ../../.. && pwd -P)
d=novaOS/docs/validation/v025-capture-mixte
a=$t/OS-archives/v025-mixte-1212
py=/opt/homebrew/bin/python3
(cd "$a"
 echo '540d2832887545dcbc3927ead3026298c5ef26dd55e326da3aa56eda10e3b406  MANIFESTE' | shasum -a 256 -c -
 shasum -a 256 -c MANIFESTE >/dev/null)
"$py" -B "$d/verifier.py" "$a" | cmp - "$d/resultats.json"
"$py" -B novaOS/tests/vtd_natif/test_mixte_oem.py
```

Dépendances antérieures vérifiées / verified prior inputs
* `v025-observateur-suite-1212` · manifeste `e4b5398421c1743c343c8916a3f72ce3c110c4eb96265dc0d0b3f75ff1b231da`. Séries `obs-court` et `obs-asym` et modèle Limine `f70857989e7c5154dc9e299073b33da4c998f1752475c47f460a66e0fdbb1d5a`. Historical controls and loader.
* `v025-quatre-blocs-1212/elf-2/acteur.elf` · `61d9b51555fac122e7e10fb2aa28a8b1b19d7fad855b652d09da347f19929497`, NovaOS `364129b5caa23b1486e0134730fc8281530667b9`. Acteur du seul banc hybride, réutilisé sans copie supplémentaire. Reused only in the hybrid tests.
* `resultats.json` · `d4414adcc07f9cc816d631ca218bd715f00b1403d4c716d6073a5f6940052d5f`. Empreintes complètes par ELF, image, chargeur et série, comptes et identités par essai mixte. Full ELF, image, loader and trace hashes, identities and counts per mixed run.

## Reconstruction et réception · Rebuild and acceptance

**FR.** Partir de la révision mesurée propre avec les neuf fournisseurs locaux verrouillés. Dans un nouvel espace autorisé, vérifier les scripts figés avec le manifeste avant toute utilisation. Les scripts ne sont pas un droit d’accès matériel. Utiliser uniquement le banc Q35 inactif autorisé, séquentiel, avec verrou partagé. Prévoir 22 Gio au-delà de la réserve de 30 Gio. Garder les sorties dans OS-build. Conserver les premières traces de tout écart, contrôler les dépendances avant nettoyage. Ne pas réécrire les preuves.

**EN.** Start from the clean measured revision and nine pinned local components. Check the frozen recipes against the manifest before use in a fresh authorized workspace. They confer no hardware rights. Use only the authorized inactive Q35 laboratory, one boot at a time under the shared lock. Allow 22 GiB above the 30 GiB reserve and use OS-build. Preserve the first failure and check dependencies before cleanup. Never overwrite the evidence.

| Lot | Profil de construction / Build profile | Sélections explicites zsh / Explicit zsh selections | Q35 |
|---|---|---|---|
| 1 | `oem-mixte` | `mix-{tt,rr,tr,rt,tour,separe,rx,due,ferme,sans}-{tgp,alx} mix-intercale-alx` | 21 |
| 2 | `oem-observe` | `obs-{rx,court,mini,asym,long,due,absent,discordant,etranger,curseur}-{tgp,alx}` | 20 |
| 3 | `oem` | `{trames,tx-tardif}-{tgp,alx}` | 4 |
| 3 | hybride / hybrid | `nvme n`, `ahci n` | 2 |
| 4 | `oem-novanet` | `nova-{mille,cent,dix,reprise,due}-{tgp,alx}` | 10 |
| 5 | `oem-autonome` | `rx-{long,coupe-tx,coupe-rx,due}-{tgp,alx}` | 8 |

**FR.** Voir [environnement](../v025-anneaux-invites/env.zsh) et [outils figés](../v025-pcie-autonome/outils.sha256). `ARCHIVE` désigne la nouvelle sortie privée contenant les recettes vérifiées. `LOT` est un nom inédit par ligne de construction sous OS-build/NovaOS. `LAB` et `LIM` désignent l’interpréteur de laboratoire et l’archive Limine épinglés. Créer le répertoire du lot avec ses deux sous-répertoires vides `tmp` et `OS-build`. Affecter `i`, `profil`, `cas` (tableau développé) et `nom` respectivement au numéro, au profil de construction, aux sélections et au nom de série. Les noms de série sont `mixte-1`, `observe-2`, `fixe-3`, `novanet-4`, `autonome-5`. Les chemins de construction influent potentiellement sur les binaires. Une reconstruction est un nouveau produit.

**EN.** Use the [environment](../v025-anneaux-invites/env.zsh) and [pinned tools](../v025-pcie-autonome/outils.sha256). Set `ARCHIVE` to a new private output containing verified recipes, `LOT` to a fresh OS-build/NovaOS name per build, `LAB` and `LIM` to the pinned interpreter and Limine archive. Create empty `tmp` and `OS-build` subdirectories there. Set `i`, `profil`, `cas` (expanded array) and `nom` to the number, build profile, selections and series name listed above. A rebuild at a different path is a new product.

```zsh
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
controle
espace
zsh "$a/construire.zsh" 24d2d218aac8a0e9d3471670b4702a1b6c1eba36 "$i" "$profil"
if [[ $i = 1 ]]; then
  "$py" -B "$V/test_separation_oem.py" "$S"
  zsh "$a/filiations.zsh" 1
  zsh "$a/isolement.zsh" 1
  zsh "$a/hotes.zsh" 1
fi
zsh "$a/campagne.zsh" "$i" "$nom" "${cas[@]}"
zsh "$a/verifier-serie.zsh" "$i" "$nom" "${cas[@]}"
llvm-objcopy --strip-all "$a/elf-$i/novaos" "$b/noyau-$i.elf"
cmp "$b/noyau-$i.elf" "$a/$nom/NOVAOS.ELF"
if [[ $i = 3 ]]; then zsh "$a/hybride.zsh" 3; fi
controle
espace
```

Relire les mutations des lots 1, 2, 4 et 5 avec les tests suivants. Run the corresponding negative checks after each series. The variables below use the same environment.

```zsh
"$py" -B "$V/test_mixte_oem.py" "$a/mixte-1" --temoins "$t/OS-archives/v025-observateur-suite-1212/observe-1"
"$py" -B "$V/test_independant_oem.py" "$a/observe-2"
"$py" -B "$V/test_novanet_oem.py" "$a/novanet-4"
"$py" -B "$V/test_autonome_oem.py" "$a/autonome-5"
```

## Portée et incidents · Scope and incidents

| Vérification / Check | Résultat / Result |
|---|---|
| Q35 TCG x86_64, 384 Mio / MiB, 1 vCPU, sans carte externe / no external NIC | 65 démarrages relus / boots replayed offline. 63 VirtIO-blk, 2 hybrides distincts / separate hybrid boots |
| Port, journal, pair / peer | Par ISA / per ISA · 2 × 27, 61, 4 + 3. Volets isolés, jeux partiellement communs / separate suites with overlapping tests |
| Assemblage intégré / integrated build | 152 par ISA / per ISA, Darwin ARM64 et x86_64 Rosetta. Six transitions de lien, six constructions incompatibles refusées / six link transitions and six incompatible builds rejected |
| Filiation, ABI / ancestry, ABI | 3, 9 + 5. Neuf verrous, 48 sélecteurs / nine locks, 48 selectors |
| Mutations des séries / trace mutations | 2 502 mixtes, 4 672 observées, 5 190 NovaNet, 1 910 autonomes. Total 14 274. Neuf autres refus structurels / nine additional structural rejections |
| Voisin / neighbor | Deux lectures de référence au total, puis une lecture pendant chaque bail et une après sa borne de retrait. Trois lectures de 512 octets par contrôleur émulé / three 512-byte reads per emulated controller. NVMe 5, AHCI 3 remappages après K / remaps after K |

**FR.** L’agent journal a conservé deux erreurs de préparation dans `journal/c1` et `journal/c2`. La projection omettait `lecture_bornee.rs`, puis le test réutilisait un `Sens` déplacé. La projection complète et la correction de propriété dans le test passent en C3. Ces erreurs précèdent le premier commit du volet. Le premier candidat invité intégré a réussi, sans défaut fonctionnel relevé sur les séries. Les refus intentionnels de la filiation utilisent notamment un objet Git absent. Les messages `fetch_update` et `pkg_resources` n’interrompent pas les contrôles.

Les cinq constructions ont signalé SIGABRT de `rust-objcopy` pendant la suppression d’informations de débogage, avec `libLLVM.dylib` introuvable. Chaque compilation s’est achevée. La passe explicite `llvm-objcopy --strip-all` a reproduit chaque ELF chargé. Chaque brut et son dérivé ont les mêmes PT_LOAD et la même entrée. Chaque noyau porte une copie du bon acteur dans un segment en lecture seule. Les cinq couples noyau/acteur diffèrent des références antérieures en code et données. Voir `comparaisons.json` et `ecarts` dans l’archive. Les modifications de code et les chemins de construction diffèrent. Aucune attribution globale à l’outil et aucune équivalence inter-révisions supposée.

Les témoins OEM fixe, observé, NovaNet et RX autonome couvrent les changements dans la fin TX, la progression, les copies, les avis et les soldes. Les hybrides nominaux vérifient le chemin de retrait partagé, avec leur propre acteur historique, deux baux distincts et stockage émulé. Les autres injections hybrides, le 82574L, NET4 et NET4SVC1 Q35/ArmVirt conservent leurs [preuves antérieures](../v025-observateur-oem/reproduire.md). Ils n’exécutent pas cette variante privée et leurs traitements spécifiques n’ont pas changé. Pas de nouvel ELF qualifié pour eux. Pas de rejeu du menu complet ou de 4/16/32/64/128 Gio, la géométrie des anneaux, les allocations de pages par lot et le quota d’un encours par sens restent identiques. Les deux preuves et les compteurs supplémentaires du profil occupent une place bornée en mémoire. Aucune qualification SMP, de performance, de signal physique ou d'épuisement général.

**EN.** The journal agent retained two setup failures under `journal/c1` and `journal/c2`. The projection omitted `lecture_bornee.rs`, then the test reused a moved `Sens`. The complete projection and corrected ownership passed C3. Both predate the first commit for that workstream. The first integrated guest candidate passed the selected series with no observed functional defect. An intentionally missing Git object exercised rejection in the ancestry test. The `fetch_update` and `pkg_resources` warnings did not stop the tests.

All five builds reported a `rust-objcopy` SIGABRT during debug stripping due to an unavailable `libLLVM.dylib`. Compilation completed in each case. Explicit `llvm-objcopy --strip-all` reproduced every loaded ELF. Each raw kernel and its stripped counterpart have identical PT_LOAD segments and entry point. Each kernel holds exactly one matching actor in a read-only segment. All five kernel/actor pairs differ in code and data from earlier references. See `comparaisons.json` and `ecarts` in the archive. Sources and build paths differ. No blanket toolchain attribution or equivalence across revisions is claimed.

The fixed, observed, NovaNet and autonomous RX OEM controls exercise changed TX completion, progress, copy, notification and settlement paths. The two nominal hybrids exercise shared retirement with their own historical actor, separate leases and emulated storage. Other hybrid faults, 82574L, NET4 and NET4SVC1 Q35/ArmVirt retain [historical evidence](../v025-observateur-oem/reproduire.md). They do not run the new private variant and their specific handlers are unchanged. No new ELF qualification for those paths. The full boot menu and 4/16/32/64/128 GiB runs were omitted because ring geometry, page allocations and the one-outstanding-per-direction quota are unchanged. The profile keeps bounded in-memory evidence for both directions. No general SMP, performance, physical signal or resource exhaustion qualification.

## Ressources · Resources

**FR.** Une seule campagne à la fois, copie OVMF inactive par série, PK/KEK/db/dbx contrôlés avant et après chaque démarrage, originaux inchangés. Magasin d’origine `8c09b326b45951f539619b4d0f33e5e8fdbafa1cca9b173468f9df7e4a7725e0`. Aucun processus QEMU restant, copies retirées et verrou libéré. Après vérification des dépendances et des empreintes, retrait de 39 sorties comprenant 69 images. Le premier retrait des projections a été interrompu par la lecture de PNG par `mediaanal`. Une fois les accès terminés spontanément, les deux contrôles de fichiers ouverts ont été refaits avec la même recette et les contenus recomparés à Git. Seules les cinq projections du candidat et leur référence créées pour ce mandat ont été retirées. Les assemblages protégés restent intacts.

**EN.** One serial campaign at a time, inactive OVMF copy per series, PK/KEK/db/dbx checked before and after each boot, originals unchanged. The original store hash is given above. QEMU stopped, copies removed, lock released. Dependency and digest checks preceded removal of 39 outputs containing 69 images. An open PNG held by `mediaanal` stopped the first projection cleanup. Once access ended on its own, both open-file checks and Git content comparisons ran again unchanged. Only the five candidate projections and the reference created for this mandate were removed. All protected assemblies remain intact.

| Indicateur / Metric | Mesure / Measurement |
|---|---|
| Fenêtre commune / shared elapsed time | ≈ 47 / 180 min. Agents en parallèle / concurrent agents ≈ 9, 14, 14 min |
| Libre, début / minimum relevé / fin technique · Free, initial / sampled low / technical close | 248.46 / 240.26 / 246.72 GiB |
| OS-build avant et après / before and after | 10 470 932 KiB |
| Archives | 135.09 → 135.21 GiB. Lot / new evidence 125 140 KiB, 707 pièces / files verified |
| NovaOS, NovaKernel, NovaDrivers, NovaNet | Branches locales 19/9/8/5, worktrees 17/6/7/4, suivi local distant 1/1/1/0. GitHub non consulté / not queried |

**FR.** Un seul chantier coordonné. Les trois espaces réutilisés sont propres et restent conservés avec les filiations distinctes en attente de revue. Les autres travaux et suspensions n’ont pas été modifiés. Le budget indicatif de 100 Gio d’archives est dépassé. À la prochaine revue, inventorier les ELF et preuves répétées et leurs consommateurs avant toute décision de déduplication. Aucune archive supprimée.

**EN.** One coordinated effort. Three reused clean worktrees retain their distinct lineages pending review. Other work and suspensions are untouched. The indicative 100 GiB archive budget is exceeded. At the next review, inventory repeated ELF files and evidence along with their consumers before any deduplication decision. No archive was deleted.
