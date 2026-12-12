# Contrôle de remise invité · Recette FR/EN · 12–13 décembre 2026

[FR](README.md) · [EN](README.en.md) · [Lecteur / Reader](verifier.py) · [Contre-épreuves / Negative tests](test_verifier.py) · [SHA-256 et résultats / Results](resultats.json)

## Sources

| Dépôt / Repository | Entrée / Baseline | Mesure / Measured |
|---|---|---|
| NovaOS | `881077aae5f783efd0d9928d94e94e206f5726d6` | `33b6b7b2a45c56d9b34e90ccf650cd8eeb445802` |
| NovaKernel | `81ab163514c0cc9d7f76d396b14c67d90a837c41` | `9622ecf3dacbfde7d407eaedeae0f97c745b769e` |
| NovaDrivers | `7929b2b5ab7454f6ccdde8e34993b20811839247` | idem / unchanged |
| NovaNet | `bf3f5920e43b8e17a1a4924e844ef6739a362742` | idem / unchanged |

| Apport / Contribution | Révision locale / Local revision |
|---|---|
| depot_invite · NovaKernel | `9a307b268bd45157bf146c3d30bae4882dd5d24c` |
| projection_invitee · NovaOS | `0bd1a00b24299c46c7ac32724b2221cf255068cc` |
| preuves_invitees · NovaOS | acteur / actor `c06c35a78a9151bc099f11611d462e28173b1d9a`, lecteur / reader `944bc253fff468e723e143fb9d3977604e8a4e6d` |
| NovaOS · correction du test d’exclusion / exclusion test fix | `e30dc78c4cb7c8a21769ca169a13e0d3da3d4ef1` |

**FR.** Branche `codex/ethernet-pcie-v025`. Reprise contrôlée sans fusion. Fichiers des deux agents NovaOS identiques. Une exclusion de compilation supplémentaire pour `installer_oem` dans le fichier de dépôt du premier agent. Seul le verrou NovaKernel change. Le correctif du test après mesure et la remise documentaire ne changent aucun produit. Identifier le commit documentaire par `git log -1 --format=%H -- novaOS/docs/validation/v025-remise-invite/README.md` à la remise.

**EN.** The integration branch above carries the reviewed work without a merge. Both NovaOS agent contributions match exactly. The slot module adds a compile-time exclusion for `installer_oem`. Only the kernel lock changed. Neither the post-measurement exclusion test fix nor the documentation commit changes either guest product. The command above identifies the documentation commit at delivery.

## Relecture hors ligne / Offline verification

**FR.** À la racine NovaOS de remise, zsh sur le Mac du laboratoire. Le lecteur n’exécute aucun fichier d’archive. Il vérifie les reçus, fichiers, profils, segments chargeables, unique acteur incorporé dans un segment en lecture seule, site de sortie, chargeur, traces et mesures de fermeture. Les dépendances privées sont dans le même parent d’archives. Les deux binaires de test d’unité identiques restent dans `v025-remise-fermee-1212/produits.zip` avec leurs SHA-256. Le lecteur utilise aussi le JSON de plateformes de ce lot, le chargeur modèle de `v025-observateur-suite-1212`, les séries `v025-mixte-1212/observe-2` et les relevés passifs de `v025-courtier-passif/physique/rapports`.

**EN.** From the delivered NovaOS root in zsh on the lab Mac, verify the manifest first. The reader runs no archived executable. It checks receipts, profiles, loadable segments, one embedded actor in a read-only segment, exit site, loader, serial traces and shutdown controls. Keep the private sibling directories named above. Two identical test binaries are referenced in the previous ZIP by archive and content digest. Missing inputs invalidate replay.

~~~zsh
set -eu
set -o pipefail
export PYTHONDONTWRITEBYTECODE=1
d=novaOS/docs/validation/v025-remise-invite
t=$(cd ../../.. && pwd -P)
a=$t/OS-archives/v025-remise-invite-1212
(cd "$a"
 echo 'ff1c0d358e1247d24cc87b9c6811ac3ed0080f05d6ee40fdee1846cb7a193230  MANIFESTE' | shasum -a 256 -c -
 test "$(wc -l <MANIFESTE)" -eq 331
 shasum -a 256 -c MANIFESTE >/dev/null)
shasum -a 256 -c "$a/locks-1"
for cpu in arm64 x86_64;do
 /usr/bin/arch "-$cpu" /usr/bin/python3 -B "$d/test_verifier.py" "$a"
 /usr/bin/arch "-$cpu" /usr/bin/python3 -B "$d/verifier.py" "$a" | cmp - "$d/resultats.json"
done
~~~

## Construction et exécution / Build and run

**FR.** Recette de nouvelle campagne autorisée uniquement, sur une arborescence Foundation propre aux révisions mesurées. Ne pas déplacer la branche de remise. Les commandes suivantes supposent le même environnement local déjà installé, les neuf fournisseurs du reçu, les entrées privées vérifiées et un nouveau nom de lot. Les scripts de suppression de l’archive sont spécifiques à l’exécution initiale et ne doivent pas être rejoués. Les contrôles d’exclusion utilisent le correctif postérieur comme outil externe à l’assemblage inchangé. Les sondes intermédiaires des agents ont leurs recettes privées séparées dans `depot/recette.txt` et `projection/recette.txt`. Elles substituent des façades hôtes ou modifient les gardes de compilation dans des copies temporaires, jamais dans l’image invitée.

**EN.** Only for a newly authorized run on a separate clean Foundation checkout at the measured revisions, with the same installed local tools and verified private inputs. Leave the delivery branch untouched. Use a fresh lot name. Never replay the original deletion scripts. The corrected exclusion check runs externally against the unchanged assembly. The agent probes have their own recipes in the two files above. Host-only projections changed compilation guards or used process facades in temporary copies. Guest execution uses the actual target guards and process objects.

~~~zsh
set -eu
set -o pipefail
umask 077
t=$(cd ../../.. && pwd -P)
ref=$t/OS-archives/v025-remise-invite-1212
mesure=33b6b7b2a45c56d9b34e90ccf650cd8eeb445802
outil=e30dc78c4cb7c8a21769ca169a13e0d3da3d4ef1
[[ "$(git rev-parse HEAD)" = "$mesure" && -z "$(git status --porcelain)" ]]
[[ "$(git -C ../NovaKernel rev-parse HEAD)" = 9622ecf3dacbfde7d407eaedeae0f97c745b769e ]]
[[ "$(git -C ../NovaDrivers rev-parse HEAD)" = 7929b2b5ab7454f6ccdde8e34993b20811839247 ]]
[[ "$(git -C ../NovaNet rev-parse HEAD)" = bf3f5920e43b8e17a1a4924e844ef6739a362742 ]]
(cd "$ref"
 echo 'ff1c0d358e1247d24cc87b9c6811ac3ed0080f05d6ee40fdee1846cb7a193230  MANIFESTE' | shasum -a 256 -c -
 shasum -a 256 -c MANIFESTE >/dev/null)
shasum -a 256 -c "$ref/locks-1"
export LOT=remise-invite-reproduction-01
export ARCHIVE=$t/OS-archives/$LOT
export LAB=$t/OS-worktrees/tmp/ovmf-net-outils-20261125/venv12/bin/python
export LIM=$t/OS-archives/historique-worktrees-20261207/preuves-lancement-generique-elf/selection-privee-v_5rasw6/limine-10.8.5.tar.xz
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
espace
[[ ! -e "$b" && ! -L "$b" && ! -e "$a" && ! -L "$a" ]]
mkdir "$b" "$a"
mkdir "$b/tmp" "$b/OS-build"
controle
for f in construire.zsh hotes.zsh filiations.zsh cold.zsh campagne.zsh verifier-serie.zsh verifier-serie.py temoin.zsh mut.zsh zip.zsh produits.py;do
 cp "$ref/$f" "$a/"
 cmp "$ref/$f" "$a/$f"
done
(source "$ref/epoch/recette.zsh")
zsh "$a/construire.zsh" "$mesure" 1 oem-ferme
git show "$outil:$V/test_exclusions_remise.py" >"$a/test_exclusions_remise.py"
sed 's|"$O/$V/test_exclusions_remise.py"|"$a/test_exclusions_remise.py"|' "$ref/exclusions.zsh" >"$a/exclusions.zsh"
zsh "$a/exclusions.zsh" 1
zsh "$a/hotes.zsh" 1
zsh "$a/filiations.zsh" 1
zsh "$a/cold.zsh"
controle
espace
~~~

**FR.** Même shell. Contrôler les ELF, les exclusions et la provenance avant chaque série. N’utiliser que le banc libre et le verrou commun. Les lanceurs créent une seule copie inactive par campagne, contrôlent les quatre bases à chaque démarrage, vérifient les originaux et retirent la copie. Interrompre en cas d’écart. Conserver les premières traces. Ne pas confondre un changement de chemin de construction et une preuve d’équivalence.

**EN.** Continue in the same shell after reviewing the binaries, exclusions and build receipt. Check bench availability and use the shared lock. One inactive copy per campaign, with all four variables checked on every boot, original checks and copy removal. Stop on discrepancies and retain the first trace. New build paths do not imply binary equivalence.

~~~zsh
serie_remise_invitee() {
 local id=$1 nom=$2
 shift 2
 controle
 espace
 print -l -- "$@" >"$a/cas-$nom"
 cmp "$a/cas-$nom" "$ref/cas-$nom"
 zsh "$a/campagne.zsh" "$id" "$nom" "$@"
 zsh "$a/verifier-serie.zsh" "$id" "$nom" "$@" >"$a/verification-$nom"
 llvm-objcopy --strip-all "$a/elf-$id/novaos" "$b/noyau-$nom.elf"
 cmp "$b/noyau-$nom.elf" "$a/$nom/NOVAOS.ELF"
 controle
}
serie_remise_invitee 1 ferme ferme-{ok,prefixe,sans,enfant,epoque,titre,garde,emission,incomplete,sortie-avant,retrait-avant,sortie-retour,retrait-retour}-{tgp,alx}
zsh "$a/mut.zsh"
zsh "$a/temoin.zsh"
serie_remise_invitee 2 oem mix-{tt,rr,due,sans}-{tgp,alx}
zsh "$a/zip.zsh"
controle
espace
~~~

## Incidents, portée et ressources / Incidents, scope and resources

- **FR.** Les premiers essais hôtes de projection ont échoué sur un chemin d’inclusion puis une visibilité Rust. Voir `projection/t1.log`, `t2.log`, puis `t3.log`. Le premier test d’exclusion de `33b6b7b2` omettait le choix NVMe/AHCI, déclenchant trop tôt « un seul voisin Q35 ». `e30dc78c` vérifie ce diagnostic et les deux compositions complètes, refusées par la barrière fermée. Le lanceur appelait aussi le test unitaire avec `-v`, sélectionnant l’analyse de série. Appel corrigé sans argument. Voir `exclusions-1`, `exclusions-1-suite`, `lecteur-arm64-1` et les sorties `-suite`. Aucune erreur invitée corrigée après mesure.
- **EN.** Early host probes hit an include path and Rust visibility issue. The first hybrid exclusion test omitted the neighbor choice and stopped at the earlier guard. The corrected test keeps that case and adds both complete profiles. Removing `-v` from the unit invocation avoided selecting serial analysis. First failures and corrected outputs are preserved under the names above. No guest fix followed measurement.
- **FR.** L’avertissement connu `rust-objcopy` du script de construction hôte mentionne `libLLVM.dylib`. Les deux ELF chargés ont été dérivés à nouveau par `llvm-objcopy --strip-all` et comparés intégralement. L’acteur OEM mixte est inchangé. Pour le noyau actif comparé à `1e9ebc0f`, les écarts par segment sont de 0, 366 596, 1 654 050 et 58 octets. L’entrée diffère. Aucune attribution globale à LLVM. Les verdicts reposent sur les produits rejoués. Les trois tests de filiation provoquent volontairement un échec `git cat-file` sur objet absent.
- **EN.** The host build script warned that `rust-objcopy` could not load `libLLVM.dylib`. Independent stripping of each kernel with `llvm-objcopy` reproduced both loaded files byte for byte. The mixed actor remained identical. The entry point and three load segments of the active kernel changed relative to the previous run. The figures above are byte differences, with no global attribution to LLVM. Each ancestry test deliberately probes an absent Git object.
- **FR/EN.** Q35, 384 Mio/MiB, un CPU / one CPU, `-nic none`. 34/34 contrôles PK, KEK, db, dbx avant et après / before and after. Deux retraits de copies et verrou libre / two inactive copies removed and lock released. 34 images temporaires et deux assemblages vérifiés puis retirés / temporary images and two assemblies checked and removed. `OS-build` 10 470 932 Kio/KiB avant et après / before and after. Prévision / estimate 18 Gio/GiB, lot observé / observed lot 2,89 Gio/GiB, minimum libre relevé / sampled free minimum 235,92 Gio/GiB. Archives +61 164 Kio/KiB, total 135,31 Gio/GiB. Réexaminer la déduplication des preuves à la prochaine revue de conservation / review further deduplication at the next retention review. Aucun historique supprimé / no historic evidence deleted.
- **FR/EN.** NovaOS, NovaKernel, NovaDrivers, NovaNet dans cet ordre / in order. Branches locales / local branches 23, 12, 8, 5. Worktrees 17, 6, 7, 4. Références distantes locales / local remote-tracking refs 1, 1, 1, 0. GitHub non consulté / not contacted. Un chantier coordonné / one coordinated workstream. Les trois worktrees des agents ont été réutilisés et conservés avec leurs branches dédiées faute de publication et de preuve d’ascendance complète / three agent worktrees reused and kept pending publication and ancestry checks. Aucun changement de synchronisation / no sync change.
