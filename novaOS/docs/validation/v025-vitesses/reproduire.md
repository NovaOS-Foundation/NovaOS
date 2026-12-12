# Recette contrôlée / Controlled reproduction

## Références / Revisions

| Périmètre / Scope | Départ / Base | Mesure / Measured |
|---|---|---|
| NovaOS | `d1e43bfe49c4fbf6a63970b1f1a69130dbd587e2` | `0e125748ed41dea2ab3fdb944c408461e4000a2b` |
| NovaKernel | `75946b6702743d6f2804eb9428b7336be63591d0` | `664fb8ee108b780905a99d8bcbb3c2f364945758` |
| NovaDrivers | `4feabb25744863fe227baf87d0b1dba310f74f05` | `e032981af92942db9e5025da02def6293ef44282` |
| NovaNet | `2ec802c3eac30bafda509eaa32a383b2714567de` | `2ec802c3eac30bafda509eaa32a383b2714567de` |
| NovaOS · lecteurs / readers | `0e125748ed41dea2ab3fdb944c408461e4000a2b` | `c471076e36b4ccb375890ba189140386e8a3ff81` |

| Agent | Dépôt / Repository | Commit |
|---|---|---|
| vitesse | NovaDrivers | `fa9ab55b122024cc346ad7d5cbe2c8176c2e7e32` |
| negociation | NovaDrivers | `0e7c3e1914a1ee92b8562ef7823480cf082c1e61` |
| vitesse | NovaOS | `852cb576e4b358fcfe012b94f70c1ee97115fdaf` |
| transitions | NovaOS | `b898e4de534059794bcdf55b876b1628e50da40d` |

La branche d’intégration est `codex/ethernet-pcie-v025` dans les trois dépôts modifiés. Les contributions ont été reprises par comparaison des patches, sans fusion. NovaNet reste inchangé. Les deux seuls verrous modifiés concernent NovaDrivers et NovaKernel. La pointe de remise s’obtient par `git log -1 --format=%H -- novaOS/docs/validation/v025-vitesses`. La recette distingue toujours les produits mesurés et les lecteurs.

Integration used reviewed patches on `codex/ethernet-pcie-v025` in the three changed repositories, without merging. NovaNet was unchanged. Only the NovaDrivers and NovaKernel locks changed. Get the report revision with the Git command above. Executables and readers have distinct provenance.

| Étape / Stage | NovaOS | NovaKernel | NovaDrivers |
|---|---|---|---|
| BAIL, arrêt / stop | `fe92b4e23fc53a8841dff8049897796503962c80` | `997a041c83ffd5201418be23099918b42ec2eeb3` | `d3addfcd2abfdb1e48971620ac479407a029e628` |
| Rang / rank 4, sortie / exit 255 | `4ac49e736d4c6365b89a424ba98936fec74dd980` | `664fb8ee108b780905a99d8bcbb3c2f364945758` | `e032981af92942db9e5025da02def6293ef44282` |
| Candidat / Candidate | `0e125748ed41dea2ab3fdb944c408461e4000a2b` | `664fb8ee108b780905a99d8bcbb3c2f364945758` | `e032981af92942db9e5025da02def6293ef44282` |

| ELF | SHA-256 |
|---|---|
| `elf-3/novaos` | `4a67a507c5abe0704a9f67cf275cf72abf0e047be0f03c77dc365e22b385d2cf` |
| `elf-3-arm/novaos` | `2c3972633efec30e6b11283b653eea042dcd4839ae36e4668ebbf904ac29a5b0` |
| `elf-4/novaos` | `eb29ec9570012e113bf1d8a190502ceeed8959cf5cb58e4c46a8cd8d5d696592` |
| `elf-4-arm/novaos` | `026c055b046dfb59ad5535513cf21b016299285c9091777a3c46ff78bd37c3e2` |
| `elf-5/novaos` | `cd482c147b0e57f1fcf9e8de14617f1db254f5b7ea85438ad648e0d19d612db2` |
| `produits/q35` | `f28a96b0ed5c5bec352d7e2417cc52caa26c026c724ce0a14553aa4abb7df586` |
| `82574-candidat.elf` | `5fe2e8c47ecf7ded60cc36d9eac6a18d45175044b399bb6dabac298134934a18` |

Les numéros 3, 4 et 5 correspondent aux profils automatique, fixe et OEM. Les trois proviennent de la même révision. Les dérivés chargés, chargeurs, acteurs, tests hôtes et séries sont identifiés dans [resultats.json](resultats.json). L’archive privée `OS-archives/v025-vitesses-1212` conserve les exécutables exacts, lanceurs et reçus. Les images de campagne et les copies de magasins ont été retirées. Les rapports et scripts personnels restent dans l’archive locale.

Numbers 3, 4 and 5 refer to automatic, fixed and OEM profiles built from the same commit. The JSON file lists loaded images, boot loaders, actors, host tests and serial digests. The private archive retains the exact binaries, scripts and receipts. Temporary VM disks and firmware copies were removed.

## Relecture hors ligne / Offline verification

Depuis la racine NovaOS de remise, sous zsh, fournir le répertoire privé vérifié dans `PREUVES` et le Python du banc 3.12.16 dans `LAB`. Aucun lancement QEMU. Le lecteur consolidé nécessite les neuf verrous du candidat. Les contrôles négatifs sont plus longs que la lecture d’une série.

From the delivered NovaOS root under zsh, set `PREUVES` to the verified original archive and `LAB` to the pinned lab Python 3.12.16. This step uses no VM. The combined reader needs the candidate locks. Negative tests take longer than a single log replay.

```zsh
set -eu
set -o pipefail
: ${PREUVES:?} ${LAB:?}
D=novaOS/docs/validation/v025-vitesses
V=novaOS/tests/vtd_natif
(cd "$D" && shasum -a 256 -c SHA256SUMS)
(cd "$PREUVES" && shasum -a 256 -c MANIFESTE >/dev/null)
shasum -a 256 -c "$PREUVES/locks-3"
"$LAB" -B "$D/verifier.py" "$PREUVES" | cmp - "$D/resultats.json"
"$LAB" -B "$PREUVES/lire-82574-4.py" "$PREUVES" | cmp - "$PREUVES/temoin82574/resultats.json"
for cible in q35 arm; do
  niveau=Ring3
  if [[ $cible = arm ]]; then niveau=EL0; fi
  r="$PREUVES/vitesses-3/$cible"
  "$LAB" -B "$V/tester_vitesses.py" "$r/serie.log" "$niveau" | cmp - "$r/examen/refus-vitesses.json"
  r="$PREUVES/net4-4/$cible"
  "$LAB" -B "$V/tester_vitesses.py" "$r/serie.log" "$niveau" --historique | cmp - "$r/historique.json"
done
```

L’entrée `refus_chronologie` est un nombre, `refus_série` une liste. Les clés des vitesses sont des chaînes en JSON. Le lecteur compare le JSON des séries aux octets originaux. `retard` sélectionne le profil `multi-piloteperdu` de `bail_q35.profil`. Le profil d’observation est `irq82574-vitesses`. Les contrôles d’adresse figurent dans `verifier-points.zsh`, `comparer-points.py`, `points-irq`, `implantations-irq` et `suivi-irq`. Deux tests d’implantation, dix tests de retrait et l’ancienne synthèse binaire relue à l’identique. Le contrôle initial de l’ancienne implantation a refusé avant la première VM de ce groupe.

The chronology count is numeric, series mutations are a list, and speed keys are JSON strings. The exact serialized results are compared. The delayed case uses the driver-loss launch profile and the new read-only observation profile. Two layout checks, ten retirement tests and the prior replay passed. Initial rejection of the old layout happened before this group started a VM.

## Reproduction du candidat / Rebuilding the candidate

Utiliser des espaces isolés neufs avec les références ci-dessus, sous la racine Foundation. Le dépôt de construction doit être propre à la révision mesurée, hors de la branche documentaire. Les deux fournisseurs y sont également à leurs révisions mesurées. Ne pas déplacer une branche utilisée. Les outils de [l’environnement](../v025-anneaux-invites/env.zsh) sont vérifiés par [empreintes](../v025-pcie-autonome/outils.sha256). `LIM` désigne la source Limine qualifiée. Chaîne observée avec rustc 1.99.1 et sorties sous OS-build. Conserver 30 Gio libres au minimum, le lanceur demande 50 Gio disponibles avant chaque phase.

Use fresh isolated checkouts of the measured revisions in the Foundation layout, without moving a branch in use. The environment checks pinned tools including the qualified Limine source in `LIM`. The observed toolchain used rustc 1.99.1. All builds go under OS-build. Maintain 30 GiB free, with a stricter 50 GiB preflight threshold.

```zsh
set -eu
set -o pipefail
umask 077
: ${LOT:?} ${PREUVES:?} ${ARCHIVE:?} ${LAB:?} ${LIM:?}
export LOT PREUVES ARCHIVE LAB LIM
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
mesure=0e125748ed41dea2ab3fdb944c408461e4000a2b
lecture=c471076e36b4ccb375890ba189140386e8a3ff81
[[ $(git rev-parse HEAD) = "$mesure" && -z $(git status --porcelain) ]]
[[ ! -e "$a" && ! -L "$a" && ! -e "$b" && ! -L "$b" ]]
espace
(cd "$PREUVES" && shasum -a 256 -c MANIFESTE >/dev/null)
mkdir "$a" "$b"
mkdir "$b/tmp" "$b/OS-build"
cp "$PREUVES"/*.zsh "$PREUVES"/*.py "$PREUVES/lanceurs-4.sha256" "$a/"
(cd "$a" && shasum -a 256 -c lanceurs-4.sha256)
zsh "$a/construire.zsh" "$mesure" 3 vitesses
zsh "$a/hotes-2.zsh" 3
zsh "$a/isolement.zsh" 3
zsh "$a/communs.zsh" 3
controle
zsh "$a/invites.zsh" 3 vitesses
controle
```

Les lecteurs de `0e125748` précèdent la correction de ciblage du champ port. Pour lire les nouvelles séries, utiliser ceux de `c471076e` avec le même nom de profil, en écrivant dans une sortie neuve. Pour les deux témoins fixes, répéter dans deux couples `LOT` et `ARCHIVE` distincts la préparation jusqu’à la copie et au contrôle des scripts inclus. Conserver le même commit mesuré. Les lanceurs archivés `temoins.zsh` et `prevol-lecture.zsh` vérifient l’état précis des entrées au moment de la campagne initiale. La recette neuve évite de récréer les modifications locales transitoires.

Use the corrected readers from `c471076e` in a fresh output directory for new series. In two separate fresh build and evidence directories, repeat the preamble through copying and verifying the scripts for the two fixed controls. Use the same measured revision. The original follow-up scripts check the initial campaign’s exact local state. A clean rebuild needs no transient local changes.

```zsh
# Espace fixe / fixed workspace
zsh "$a/construire.zsh" "$mesure" 4 net4
zsh "$a/invites.zsh" 4 net4
# Espace OEM distinct / separate OEM workspace
zsh "$a/construire.zsh" "$mesure" 5 oem
cas=()
for profil in trames incomplet cent proposition relecture retour fermeture perte-active perte-due; do
  cas+=("$profil-tgp" "$profil-alx")
done
zsh novaOS/docs/validation/v025-avis-oem-invite/campagne.zsh 5 q35-5 "${cas[@]}"
```

Pour le témoin 82574L, utiliser le premier espace après dégagement contrôlé des sorties QEMU précédentes. L’assemblage du lecteur utilise `assemble "$lecture" "$S"` dans un emplacement libre. Conserver séparément le précédent assemblage et le reçu du candidat. Vérifier les cinq seules différences Python et l’identité des entrées compilables. Le script `rejeu-82574-4.zsh` exige les produits de `communs.zsh` et le reçu du lecteur sous `$a/provenance-lecture.json`. Vérifier auparavant le pilote par `test_implantation_retrait.py --vitesses` avec les couples noyau/pilote précédent puis candidat. Un binaire reconstruit différent doit repasser la vérification d’implantation avant lancement. Conserver les anciens points.

For the 82574L witness use the first workspace after controlled release of the previous QEMU outputs. Preserve the previous assembly and its receipt separately, create the reader assembly in an available location, compare all five Python changes and check unchanged compiled inputs. The replay uses the common products and the reader receipt. Verify the previous and candidate kernel/driver pairs first. Stop for layout review on a hash mismatch.

```zsh
: ${PRECEDENT:?}
export PRECEDENT
# PRECEDENT = archive v025-prise-1212, S et Q libres / S and Q free
controle
[[ ! -e "$S" && ! -L "$S" && ! -e "$Q" && ! -e "$b/auxiliaires" ]]
assemble "$lecture" "$S"
cp "$S/components/.novacoreutils.json" "$a/provenance-lecture.json"
"$LAB" -B "$S/$V/test_implantation_retrait.py" --vitesses \
  "$PRECEDENT/produits/q35" "$PRECEDENT/82574-candidat.elf" \
  "$a/produits/q35" "$a/82574-candidat.elf"
zsh "$a/rejeu-82574-4.zsh"
controle
```

Chaque lancement reste séquentiel sous verrou partagé. Magasins inactifs uniquement, originaux protégés, contrôle de PK, KEK, db et dbx avant et après chaque démarrage, initialisations OVMF admises `certdb=04000000` et `VendorKeysNv=01` uniquement. Arrêt sur divergence. Après vérification des empreintes et des dépendances, retirer les copies et intermédiaires propres à la campagne. Les scripts de nettoyage archivés ciblent uniquement le répertoire de la campagne originale. Ne pas les appliquer à une autre cible.

Each launch runs sequentially under the shared lock. Only inactive copies are allowed. Keep originals protected and check PK, KEK, db and dbx on both sides of each boot. Only the two listed OVMF initializations are admitted. Stop on mismatch. After checking digests and dependencies, remove only the campaign’s own temporary files. Archived cleanup scripts are bound to the original path.
